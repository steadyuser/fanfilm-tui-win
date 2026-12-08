from collections import deque
import subprocess
import sys
import textwrap
from threading import Lock
import urllib.request
from PIL import Image
import os
import json
import time

from lib.ff.settings import settings

_LOG_LOCK = Lock()


def append_app_log(msg: str) -> None:
    """Write a timestamped line to the app log file (and stderr if separate)."""
    line = f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {msg.rstrip()}\n"
    log_path = os.environ.get("FF_LOG_PATH", "").strip()
    if not log_path:
        try:
            from tui.environment import log_path as env_log_path

            log_path = str(env_log_path)
        except Exception:
            log_path = ""
    with _LOG_LOCK:
        wrote_file = False
        if log_path:
            try:
                os.makedirs(os.path.dirname(log_path) or ".", exist_ok=True)
                with open(log_path, "a", encoding="utf-8") as fh:
                    fh.write(line)
                    fh.flush()
                wrote_file = True
            except Exception:
                pass
        stderr_name = getattr(sys.stderr, "name", "")
        same_target = (
            wrote_file
            and log_path
            and stderr_name
            and os.path.abspath(stderr_name) == os.path.abspath(log_path)
        )
        if not same_target:
            try:
                sys.stderr.write(line)
                sys.stderr.flush()
            except Exception:
                pass


def run_mpv_logged(run_cmd: list[str], source_label: str = "") -> tuple[int, list[str]]:
    """Run ``mpv`` capturing output into the app log; return ``(returncode, recent_lines)``."""
    recent: deque[str] = deque(maxlen=15)
    try:
        proc = subprocess.Popen(
            run_cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
        )
    except Exception as exc:
        append_app_log(f"[MPV ERROR] Failed to start mpv ({source_label}): {exc}")
        return -1, [str(exc)]

    if proc.stdout is not None:
        for raw in proc.stdout:
            text = raw.replace("\r", "\n").strip()
            if not text:
                continue
            for part in text.splitlines():
                clean = part.strip()
                if not clean or clean.startswith(("AV:", "V:", "A:", "(Paused)")):
                    continue
                recent.append(clean)
                append_app_log(f"[MPV] {clean}")
        proc.stdout.close()

    rc = proc.wait()
    if rc != 0:
        append_app_log(f"[MPV ERROR] mpv exited with code {rc} ({source_label})")
    else:
        append_app_log(f"[MPV] exited cleanly (0) ({source_label})")
    return rc, list(recent)

def get_truncated_plot(plot: str, width: int = 40, max_lines: int = 15) -> str:
    from tui.i18n import tr
    lines = textwrap.wrap(plot, width=width)
    if not lines: return tr("no_description")
    if len(lines) > max_lines:
        return "\n".join(lines[:max_lines-1]) + "\n" + lines[max_lines-1][:width-4] + "..."
    return "\n".join(lines)

class PosterRenderable:
    def __init__(self, url_or_img, width=28):
        self.width = width
        self.ansi_string = ""
        if isinstance(url_or_img, str):
            self.url = url_or_img
            self._load()
        else:
            self.url = None
            self._load_from_image(url_or_img)
        
    def _load(self):
        try:
            import ssl
            context = ssl._create_unverified_context()
            req = urllib.request.Request(self.url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, context=context) as response:
                img = Image.open(response).convert("RGB")
            self._load_from_image(img)
        except Exception:
            from tui.i18n import tr
            self.ansi_string = tr("no_image")

    def _load_from_image(self, img):
        try:
            w = self.width
            h = int((img.height / img.width) * w * 0.5) * 2
            img = img.resize((w, h), Image.Resampling.LANCZOS)
            
            lines = []
            for y in range(0, h, 2):
                line = []
                for x in range(w):
                    r1, g1, b1 = img.getpixel((x, y))
                    r2, g2, b2 = img.getpixel((x, y+1))
                    line.append(f"\033[48;2;{r1};{g1};{b1}m\033[38;2;{r2};{g2};{b2}m▄")
                lines.append("".join(line) + "\033[0m")
            self.ansi_string = "\n".join(lines)
        except Exception:
            from tui.i18n import tr
            self.ansi_string = tr("no_image")
            
    def __rich_console__(self, console, options):
        from rich.ansi import AnsiDecoder
        if self.ansi_string:
            decoder = AnsiDecoder()
            yield from decoder.decode(self.ansi_string)
        else:
            yield ""

def is_torrent_source(source) -> bool:
    """Return True if *source* is a P2P torrent / magnet / Torrentio / SeaDex entry."""
    meta = getattr(source, "meta", None)
    if hasattr(meta, "get"):
        local = meta.get("local")
        url_val = getattr(source, "url", "") or ""
        provider_val = getattr(source, "provider", "") or ""
        hosting_val = getattr(source, "hosting", "") or ""
    elif hasattr(source, "get"):
        local = source.get("local")
        url_val = source.get("url", "") or ""
        provider_val = source.get("provider", "") or ""
        hosting_val = source.get("hosting", "") or ""
    else:
        return False
    url_l = str(url_val).lower()
    prov_l = str(provider_val).lower()
    host_l = str(hosting_val).lower()
    return bool(
        local
        or "magnet:" in url_l
        or "torrentio" in prov_l
        or "seadex" in prov_l
        or host_l in ("torrent", "p2p")
    )


def prepare_scraping_query(item):
    """Resolve full metadata (including show IMDb/TVDB & anime keywords) and build ``sources.get_sources`` args."""
    from cdefs import const
    from lib.defs import MediaRef
    from lib.ff.info import ffinfo

    ffitem = item
    if getattr(ffitem, "is_anilist", False):
        from lib.api.anilist import resolve_anilist_to_tmdb

        if ffitem.ref.is_movie:
            from lib.api.anilist import _fetch_anizip_mappings, get_reverse_fribb_index

            anizip = _fetch_anizip_mappings(ffitem.anilist_id)
            tmdb_id = (anizip.get("mappings") or {}).get("themoviedb_id") if anizip else None
            if not tmdb_id:
                mapped = get_reverse_fribb_index().get(ffitem.anilist_id)
                if mapped:
                    tmdb_id = mapped["tmdb_id"]
            if tmdb_id:
                real_ffitem = ffinfo.find_item(
                    MediaRef.from_tmdb("movie", int(tmdb_id)),
                    details=const.sources.info_details,
                )
                if real_ffitem:
                    ffitem = real_ffitem
        else:
            resolved = resolve_anilist_to_tmdb(ffitem.anilist_id, ffitem.episode)
            if resolved:
                tid, ts, te, _ = resolved
                real_ffitem = ffinfo.find_item(
                    MediaRef.from_tmdb("show", int(tid), season=ts, episode=te),
                    details=const.sources.info_details,
                )
                if real_ffitem:
                    ffitem = real_ffitem

        anime_tags = [const.sources.check_anime, "210024"]
        for target in (ffitem, getattr(ffitem, "show_item", None)):
            if target is not None:
                kw = list(getattr(target, "keywords", None) or [])
                for tag in anime_tags:
                    if tag not in kw:
                        kw.append(tag)
                target.keywords = kw
    else:
        ffitem = (
            ffinfo.find_item(item.ref, details=const.sources.info_details)
            or ffinfo.get_item(item.ref, details=const.sources.info_details)
            or ffinfo.get_item(item.ref)
            or item
        )

    if ffitem.ref.is_episode and not getattr(ffitem, "show_item", None) and ffitem.ref.ffid:
        ffitem.show_item = ffinfo.find_item(
            MediaRef.tvshow(ffitem.ref.ffid),
            details=const.sources.info_details,
        )
    if getattr(ffitem, "season_item", None) or getattr(ffitem, "show_item", None):
        ffitem.copy_from(getattr(ffitem, "season_item", None), getattr(ffitem, "show_item", None))

    itype = "show" if (ffitem.ref.is_episode or ffitem.ref.is_show) else "movie"
    sh_item = ffitem.show_item if itype == "show" and getattr(ffitem, "show_item", None) else ffitem
    sh_vtag = sh_item.getVideoInfoTag()
    ep_vtag = ffitem.getVideoInfoTag()
    en_title = sh_vtag.getEnglishTitle() or sh_vtag.getOriginalTitle() or sh_item.title
    local_title = sh_vtag.getTitle() or sh_item.title

    query = {
        "title": en_title,
        "localtitle": local_title,
        "originalname": sh_vtag.getOriginalTitle() or ep_vtag.getOriginalTitle(),
        "year": sh_vtag.getYear() or ep_vtag.getYear(),
        "imdb": sh_vtag.getUniqueID("imdb") or ep_vtag.getUniqueID("imdb"),
        "tmdb": sh_vtag.getUniqueID("tmdb") or ep_vtag.getUniqueID("tmdb"),
        "season": ffitem.season,
        "episode": ffitem.episode,
        "tvshowtitle": (sh_vtag.getEnglishTvShowTitle() or en_title) if itype == "show" else "",
        "premiered": str(ffitem.date or sh_item.date or ""),
        "ffitem": ffitem,
    }
    return ffitem, query


def rate_source(source) -> int:
    lang = source.get('language', '').lower()
    info = source.get('info', '').lower()
    score = 0
    
    # Prioritize SeaDex curated releases
    provider = source.get('provider', '').lower()
    if 'seadex' in provider or source.get('source', '').lower() == 'seadex':
        score += 50000
    
    # Read providers language setting
    lang_pref = settings.getString("providers.lang")
    if not lang_pref:
        lang_pref = "Polish+English"
        
    if lang_pref == "Polish":
        # Only Polish is selected. Ensure we prioritize Polish audio tracks (Lektor/Dubbing)
        # and penalize English-only tracks heavily.
        is_pl_audio = ('lektor' in info or 'dubbing' in info or ('pl' in lang and 'napisy' not in info))
        is_pl_sub = ('napisy' in info)
        
        if is_pl_audio:
            score += 10000
        elif is_pl_sub:
            score += 100
        else:
            score -= 10000 # English only / non-Polish
            
    # Base language scoring
    if 'pl' in lang: score += 50
    if 'lektor' in info or 'dubbing' in info: score += 50
    if 'napisy' in info: score += 30
    
    # Quality scoring
    qual = source.get('quality', '').upper()
    if '4K' in qual: score += 40
    elif '1080' in qual: score += 30
    elif '720' in qual: score += 20
    
    # Seed scoring for torrents
    if is_torrent_source(source):
        seeds = None
        # Try getting seeds directly from meta
        meta = getattr(source, 'meta', None)
        if meta and hasattr(meta, 'get'):
            seeds = meta.get('seeds')
        if seeds is None:
            seeds = source.get('seeds')
        if seeds is None and info:
            import re
            match = re.search(r'👤\s*(\d+)', info)
            if match:
                seeds = int(match.group(1))
        
        if seeds is not None:
            # Add up to 200 points based on seeds count to prioritize healthy torrents
            score += min(seeds, 200)
            
    return score

def play_in_mpv(resolved_url, title="", start_time=0):
    try:
        from urllib.parse import parse_qsl
        if not isinstance(resolved_url, str):
            resolved_url = resolved_url[0]
            
        try:
            headers = dict(parse_qsl(resolved_url.rsplit("|", 1)[1]))
        except Exception:
            headers = {}
            
        url = resolved_url.split("|")[0]
        if url.startswith("isa+"):
            url = url[4:]
        
        from tui.external_tools import find_tool
        mpv = find_tool("mpv")
        if not mpv:
            append_app_log("[MPV ERROR] 'mpv' executable not found")
            return None
        cmd = [mpv]
        if start_time > 10:
            cmd.append(f"--start={int(start_time)}")

        subtitles = []
        for k, v in headers.items():
            if k.lower() == 'user-agent':
                cmd.append(f"--user-agent={v}")
            elif k.lower() == 'referer':
                cmd.append(f"--referrer={v}")
            elif k.lower() == 'subtitles':
                try:
                    import json
                    subs_list = json.loads(v)
                    if isinstance(subs_list, list):
                        subtitles = subs_list
                except Exception:
                    pass
            else:
                cmd.append(f"--http-header-fields={k}: {v}")

        for sub in subtitles:
            sub_url = sub.get('url')
            if sub_url:
                cmd.append(f"--sub-file={sub_url}")

        if title:
            cmd.append(f"--force-media-title={title}")
            
        lang_pref = settings.getString("providers.lang")
        if lang_pref == "Polish":
            cmd.append("--alang=pol,pl,polski,polish")
            cmd.append("--slang=pol,pl,polski,polish")
            
        cmd.append(url)
        return cmd
    except Exception as e:
        append_app_log(f"[MPV ERROR] Error preparing mpv command: {e}")
        return None

def get_db_path():
    from xbmcvfs import translatePath
    userdata = translatePath('special://userdata')
    profile_dir = os.path.join(userdata, 'addon_data', 'plugin.video.fanfilm')
    try:
        os.makedirs(profile_dir, exist_ok=True)
    except:
        pass
    return os.path.join(profile_dir, 'tui_playback.db')

def init_db():
    import sqlite3
    db_path = get_db_path()
    conn = sqlite3.connect(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS playback_progress (
                ref_str TEXT PRIMARY KEY,
                seconds REAL,
                percent REAL,
                title TEXT,
                year INTEGER,
                type TEXT,
                updated_at REAL
            )
        """)
        conn.commit()
    finally:
        conn.close()

def load_local_progress():
    import sqlite3
    init_db()
    db_path = get_db_path()
    progress = {}
    conn = sqlite3.connect(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT ref_str, seconds, percent, title, year, type, updated_at FROM playback_progress")
        for row in cursor.fetchall():
            ref_str, seconds, percent, title, year, itype, updated_at = row
            progress[ref_str] = {
                "seconds": seconds,
                "percent": percent,
                "title": title,
                "year": year,
                "type": itype,
                "updated_at": updated_at
            }
    except Exception:
        pass
    finally:
        conn.close()
    return progress

def save_local_progress(ref_str, seconds, percent, title, year, itype, extra_data=None):
    import sqlite3
    init_db()
    db_path = get_db_path()
    try:
        percent = float(percent)
        seconds = float(seconds)
        year = int(year) if year is not None else None
    except (ValueError, TypeError):
        return

    conn = sqlite3.connect(db_path)
    try:
        cursor = conn.cursor()
        if percent >= 85.0:
            cursor.execute("DELETE FROM playback_progress WHERE ref_str = ?", (ref_str,))
        else:
            cursor.execute("""
                REPLACE INTO playback_progress (ref_str, seconds, percent, title, year, type, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (ref_str, seconds, percent, title, year, itype, time.time()))
        conn.commit()
    except Exception:
        pass
    finally:
        conn.close()

def delete_local_progress(ref_str):
    import sqlite3
    db_path = get_db_path()
    conn = sqlite3.connect(db_path)
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM playback_progress WHERE ref_str = ?", (ref_str,))
        conn.commit()
    except Exception:
        pass
    finally:
        conn.close()

def is_latin_only(s: str) -> bool:
    for c in s:
        code = ord(c)
        if not (code <= 0x024F or 0x2000 <= code <= 0x206F or 0x2100 <= code <= 0x218F):
            return False
    return True

def sanitize_title(title: str) -> str:
    if not title:
        return ""
    if not is_latin_only(title):
        try:
            import anyascii
            return anyascii.anyascii(title)
        except Exception:
            pass
    return title
