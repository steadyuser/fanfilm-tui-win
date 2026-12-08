import sys
import os
import urllib.parse
import time
from textual import work
from textual.app import ComposeResult
from textual.containers import Vertical
from textual.screen import Screen
from textual.widgets import Label, ProgressBar, Footer

from tui.helpers import append_app_log, play_in_mpv, run_mpv_logged
from tui.i18n import LocalizedBindingsMixin, tr
from lib.ff.settings import settings

class StreamScreen(LocalizedBindingsMixin, Screen):
    BINDINGS = [
        ("escape", "cancel_streaming", "Cancel")
    ]
    BINDING_DESC_KEYS = {"cancel_streaming": "btn_cancel"}

    def __init__(self, source):
        super().__init__()
        self.source = source
        self.progress_timer = None
        self.cancelled = False

    def compose(self) -> ComposeResult:
        with Vertical(id="scraping-pane"):
            yield Label(tr("stream_resolving_init"), id="stream-status")
            yield ProgressBar(total=100, id="stream-bar")
        yield Footer(show_command_palette=False)

    def on_mount(self) -> None:
        self.refresh_bindings()
        self.query_one(ProgressBar).progress = 5
        self.progress_timer = self.set_interval(0.2, self.tick_progress)
        self.start_streaming()

    def tick_progress(self):
        bar = self.query_one(ProgressBar)
        if bar.progress < 95:
            bar.progress += 1

    def action_cancel_streaming(self):
        self.cancelled = True
        self.notify("Anulowano strumieniowanie torrenta", severity="warning")
        self.app.pop_screen()

    def update_progress(self, percent):
        try:
            bar = self.query_one("#stream-bar", ProgressBar)
            bar.progress = percent
        except:
            pass

    @work(thread=True)
    def start_streaming(self):
        try:
            from tui.external_tools import find_tool
            if not find_tool("mpv"):
                self.app.call_from_thread(self.notify, tr("stream_no_mpv"), severity="error")
                self.app.call_from_thread(self.app.pop_screen)
                return

            from lib.ff.sources import sources
            append_app_log(f"[Stream] Resolving source: provider={self.source.provider} hosting={self.source.hosting}")
            self.app.call_from_thread(self.update_status, tr("stream_resolving"))
            sf = sources()
            sf.getConstants(ffitem=self.source.ffitem)
            resolved = sf.resolve_source(self.source)
            if not resolved:
                err_reason = getattr(sf, "last_resolve_error", "") or "empty URL"
                append_app_log(f"[Stream ERROR] Resolve failed ({self.source.provider}/{self.source.hosting}): {err_reason}")
            
            if self.cancelled:
                return

            info_hash = None
            client = None

            if resolved and resolved.startswith("magnet:"):
                # Intercept magnet link for P2P streaming
                parsed = urllib.parse.urlparse(resolved)
                params = urllib.parse.parse_qs(parsed.query)
                file_idx = int(params.get('file_idx', [0])[0])
                
                engine = settings.getString("torrent.engine") or "qbittorrent"
                if engine == "webtorrent":
                    # WebTorrent fallback
                    if self.progress_timer:
                        self.progress_timer.stop()
                    self.app.call_from_thread(self.update_status, tr("stream_webtorrent"))
                    cmd = ["npx", "-y", "webtorrent-cli", resolved, "-s", str(file_idx), "--mpv"]
                    
                    def run_webtorrent():
                        import subprocess
                        try:
                            with self.app.suspend():
                                subprocess.run(cmd)
                        except Exception as e:
                            self.app.call_from_thread(self.notify, tr("stream_webtorrent_err", error=e), severity="error")
                        finally:
                            self.app.call_from_thread(self.app.pop_screen)
                    
                    self.app.call_from_thread(run_webtorrent)
                    return
                else:
                    # qBittorrent engine (auto-starts headless no-GUI instance if needed)
                    self.app.call_from_thread(self.update_status, tr("stream_qb_connecting"))
                    from tui.qbittorrent import ensure_qbittorrent_client
                    url = settings.getString("qbittorrent.url") or "http://localhost:8080"
                    username = settings.getString("qbittorrent.username")
                    password = settings.getString("qbittorrent.password")
                    download_dir = settings.getString("movie.download.path")

                    client = ensure_qbittorrent_client(url, username, password, download_dir=download_dir)
                    if not client.login():
                        if getattr(client, "last_error", None) == "IP_BANNED":
                            msg = tr("stream_qb_banned")
                        elif getattr(client, "last_error", None) == "WRONG_CREDENTIALS":
                            msg = tr("stream_qb_auth")
                        else:
                            msg = tr("stream_qb_conn_err")
                        self.app.call_from_thread(self.notify, msg, severity="error")
                        self.app.call_from_thread(self.app.pop_screen)
                        return
                        
                    if self.cancelled:
                        return
                    
                    self.app.call_from_thread(self.update_status, tr("stream_qb_adding"))
                    info_hash = client.add_torrent(resolved)
                    if not info_hash:
                        self.app.call_from_thread(self.notify, tr("stream_qb_add_err"), severity="error")
                        self.app.call_from_thread(self.app.pop_screen)
                        return
                        
                    if self.progress_timer:
                        self.progress_timer.stop()
                        
                    # 1. Wait for metadata resolution (downloading files list)
                    metadata_resolved = False
                    for _ in range(45): # wait up to 45s for metadata
                        if self.cancelled:
                            client.delete_torrent(info_hash, delete_files=True)
                            return
                        info = client.get_torrent_info(info_hash)
                        if info and info.get('size', 0) > 0:
                            files = client.get_torrent_files(info_hash)
                            if files:
                                metadata_resolved = True
                                break
                        seeds = info.get('num_seeds', 0) if info else 0
                        self.app.call_from_thread(self.update_status, tr("stream_qb_meta", seeds=seeds))
                        time.sleep(1)
                        
                    if not metadata_resolved:
                        self.app.call_from_thread(self.notify, tr("stream_qb_meta_err"), severity="error")
                        client.delete_torrent(info_hash, delete_files=True)
                        self.app.call_from_thread(self.app.pop_screen)
                        return
                        
                    if self.cancelled:
                        client.delete_torrent(info_hash, delete_files=True)
                        return
                        
                    # Apply seeding limits natively on qBittorrent
                    client.apply_seeding_limits(info_hash)
                    
                    # 2. Set file priorities (only download the requested file)
                    client.set_file_priorities(info_hash, file_idx)
                    
                    # 3. Buffer target file until we have enough data (1% or 5MB)
                    files = client.get_torrent_files(info_hash)
                    target_file = files[file_idx]
                    file_name = target_file['name']
                    file_size = target_file['size']
                    
                    try:
                        threshold_val = float(settings.getString("torrent.buffering_threshold") or "5.0")
                        if threshold_val < 0.0:
                            threshold_val = 5.0
                    except ValueError:
                        threshold_val = 5.0
                    threshold_ratio = threshold_val / 100.0

                    buffered = False
                    while not buffered:
                        if self.cancelled:
                            client.delete_torrent(info_hash, delete_files=True)
                            return
                        info = client.get_torrent_info(info_hash)
                        files = client.get_torrent_files(info_hash)
                        if not info or not files or file_idx >= len(files):
                            time.sleep(1)
                            continue
                            
                        target_file = files[file_idx]
                        progress = target_file.get('progress', 0.0)
                        downloaded = int(progress * file_size)
                        
                        seeds = info.get('num_seeds', 0)
                        speed = info.get('dlspeed', 0) / (1024 * 1024) # MB/s
                        progress_pct = int(progress * 100)
                        
                        status = tr("stream_qb_buffering", pct=progress_pct, seeds=seeds, speed=speed)
                        self.app.call_from_thread(self.update_status, status)
                        self.app.call_from_thread(self.update_progress, progress_pct)
                        
                        # Buffering complete when target progress or 5MB is downloaded
                        if progress >= threshold_ratio or downloaded >= 5 * 1024 * 1024:
                            buffered = True
                            break
                            
                        time.sleep(1)
                        
                    # Update resolved to the local path of the downloaded file
                    resolved = os.path.join(info['save_path'], file_name)

            if self.progress_timer:
                self.progress_timer.stop()
                
            if resolved:
                self.app.call_from_thread(self.update_status, tr("stream_starting_mpv"))
                ffitem = self.source.ffitem
                if ffitem.ref.is_episode:
                    title = f"{ffitem.vtag.getTvShowTitle() or ffitem.title} - S{ffitem.season:02d}E{ffitem.episode:02d}"
                else:
                    title = f"{ffitem.title} ({ffitem.year})"
                
                from tui.helpers import load_local_progress, save_local_progress
                progress_data = load_local_progress()
                ref_str = str(ffitem.ref)
                start_time = 0
                if ref_str in progress_data:
                    start_time = progress_data[ref_str].get("seconds", 0)
                
                cmd = play_in_mpv(resolved, title, start_time=start_time)
                if cmd:
                    def run_mpv():
                        import subprocess
                        import tempfile
                        import socket
                        import json
                        import os
                        from threading import Thread

                        is_windows = os.name == "nt"
                        socket_path = (
                            rf"\\.\pipe\fanfilm_mpv_{os.getpid()}"
                            if is_windows
                            else os.path.join(tempfile.gettempdir(), f"fanfilm_mpv_{os.getpid()}")
                        )
                        if not is_windows and os.path.exists(socket_path):
                            try: os.unlink(socket_path)
                            except: pass

                        run_cmd = list(cmd)
                        run_cmd.append(f"--input-ipc-server={socket_path}")

                        playback_state = {"percent": 0.0, "time": 0.0, "duration": 0.0}

                        def _read_mpv_property(prop_name):
                            payload = json.dumps({"command": ["get_property", prop_name]}).encode("utf-8") + b"\n"
                            if is_windows:
                                with open(socket_path, "r+b", buffering=0) as pipe:
                                    pipe.write(payload)
                                    res = pipe.readline()
                            else:
                                with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
                                    s.settimeout(1.0)
                                    s.connect(socket_path)
                                    s.sendall(payload)
                                    res = s.recv(4096)
                            for line in res.decode("utf-8", errors="ignore").split("\n"):
                                if line.strip():
                                    try:
                                        data = json.loads(line)
                                        if "data" in data and isinstance(data["data"], (int, float)):
                                            return float(data["data"])
                                    except Exception:
                                        pass
                            return None

                        def monitor():
                            time.sleep(2)
                            while not getattr(monitor_thread, "stop", False):
                                if not is_windows and not os.path.exists(socket_path):
                                    time.sleep(1)
                                    continue
                                try:
                                    pos = _read_mpv_property("time-pos")
                                    if pos is not None:
                                        playback_state["time"] = pos
                                    dur = _read_mpv_property("duration")
                                    if dur is not None:
                                        playback_state["duration"] = dur

                                    # Calculate percent
                                    if playback_state["time"] > 0 and playback_state["duration"] > 0:
                                        playback_state["percent"] = (playback_state["time"] / playback_state["duration"]) * 100.0

                                        # Update Discord RPC live progress
                                        if hasattr(self.app, "discord_rpc") and self.app.discord_rpc:
                                            now = time.time()
                                            start_timestamp = now - playback_state["time"]
                                            end_timestamp = start_timestamp + playback_state["duration"]

                                            if ffitem.ref.is_episode:
                                                show_title = ffitem.vtag.getTvShowTitle() or ffitem.title
                                                ep_text = f"{ffitem.title} - S{ffitem.season:02d}E{ffitem.episode:02d}"
                                                state_val = ep_text
                                                details_val = show_title
                                            else:
                                                state_val = tr("rpc_watching")
                                                details_val = ffitem.title

                                            poster_url = None
                                            if hasattr(ffitem, 'getArt'):
                                                poster_url = ffitem.getArt("poster") or ffitem.getArt("tvshow.poster") or ffitem.getArt("thumb") or ffitem.getArt("landscape")
                                            self.app.discord_rpc.set_status(
                                                state=state_val,
                                                details=details_val,
                                                is_watching=True,
                                                start_time=start_timestamp,
                                                end_time=end_timestamp,
                                                poster_url=poster_url
                                            )
                                except Exception:
                                    pass
                                time.sleep(2)

                        if hasattr(self.app, "discord_rpc") and self.app.discord_rpc:
                            if ffitem.ref.is_episode:
                                show_title = ffitem.vtag.getTvShowTitle() or ffitem.title
                                ep_text = f"{ffitem.title} - S{ffitem.season:02d}E{ffitem.episode:02d}"
                                state_val = ep_text
                                details_val = show_title
                            else:
                                state_val = tr("rpc_watching")
                                details_val = ffitem.title
                            poster_url = None
                            if hasattr(ffitem, 'getArt'):
                                poster_url = ffitem.getArt("poster") or ffitem.getArt("tvshow.poster") or ffitem.getArt("thumb") or ffitem.getArt("landscape")
                            self.app.discord_rpc.set_status(state_val, details_val, is_watching=True, poster_url=poster_url)

                        monitor_thread = Thread(target=monitor, daemon=True)
                        monitor_thread.start()

                        rc = 0
                        mpv_tail = []
                        try:
                            with self.app.suspend():
                                rc, mpv_tail = run_mpv_logged(run_cmd, source_label=f"{self.source.provider}/{self.source.hosting}")
                        finally:
                            monitor_thread.stop = True
                            if not is_windows and os.path.exists(socket_path):
                                try: os.unlink(socket_path)
                                except: pass
                            if hasattr(self.app, "discord_rpc") and self.app.discord_rpc:
                                self.app.discord_rpc.set_status(tr("rpc_browsing"), tr("rpc_home"))

                        percent_watched = playback_state["percent"]
                        seconds_watched = playback_state["time"]
                        self.app.log(f"MPV finished playback. Last watched percent: {percent_watched}%, seconds: {seconds_watched}")
                        if rc != 0 and seconds_watched <= 1.0:
                            err_lines = [ln for ln in mpv_tail if any(w in ln.lower() for w in ("error", "fail", "403", "404", "forbidden", "unable", "cannot"))]
                            detail = (err_lines[-1] if err_lines else (mpv_tail[-1] if mpv_tail else "unknown"))[:140]
                            self.notify(tr("stream_mpv_failed", code=rc, detail=detail), severity="error")

                        # Save local progress
                        if seconds_watched > 10:
                            ref_str = str(ffitem.ref)
                            itype = "movie" if ffitem.ref.is_movie else ("episode" if ffitem.ref.is_episode else "show")
                            save_local_progress(
                                ref_str=ref_str,
                                seconds=seconds_watched,
                                percent=percent_watched,
                                title=ffitem.title,
                                year=ffitem.year,
                                itype=itype
                            )

                        # Up Next logic
                        if ffitem.ref.is_episode and percent_watched >= 75.0:
                            from lib.defs import MediaRef
                            from lib.ff.info import ffinfo
                            next_ep = ffitem.episode + 1
                            next_ref = MediaRef.tvshow(ffitem.ref.ffid, ffitem.season, next_ep)
                            next_item = ffinfo.get_item(next_ref)
                            if next_item:
                                def handle_yesno(result):
                                    if result:
                                        from tui.screens.scraping import ScrapingScreen
                                        self.app.switch_screen(ScrapingScreen(next_item))
                                    else:
                                        self.app.pop_screen()
                                        
                                from tui.screens.yesno import YesNoScreen
                                title = next_item.vtag.getTvShowTitle() or next_item.title
                                self.app.push_screen(
                                    YesNoScreen(tr("stream_next_episode", title=title, season=next_item.season, episode=next_item.episode)),
                                    handle_yesno,
                                )
                            else:
                                self.app.pop_screen()
                        else:
                            self.app.pop_screen()

                    self.app.call_from_thread(run_mpv)
            else:
                self.app.call_from_thread(self.notify, tr("stream_resolve_failed"), severity="error")
                self.app.call_from_thread(self.app.pop_screen)
        except Exception as e:
            import traceback
            traceback.print_exc(file=sys.stderr)
            self.app.call_from_thread(self.notify, tr("stream_error", error=e), severity="error")
            self.app.call_from_thread(self.app.pop_screen)

    def update_status(self, text):
        self.query_one("#stream-status", Label).update(text)
