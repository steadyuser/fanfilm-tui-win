"""Backend controller and worker threads for the FanFilm ImGui desktop app."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from datetime import datetime
import json
import os
import queue
import re
import socket
import subprocess
import sys
import tempfile
from threading import Thread
import time
import traceback
from typing import Any, Callable, Optional
import urllib.parse

from lib.ff.settings import settings
from tui.helpers import (
    append_app_log,
    delete_local_progress,
    is_torrent_source,
    load_local_progress,
    play_in_mpv,
    prepare_scraping_query,
    rate_source,
    run_mpv_logged,
    sanitize_title,
    save_local_progress,
)
from tui.i18n import apply_locale_from_ui_lang, get_anime_genres, get_genre_map, get_ui_lang, tr
from tui.trackers import TUIProgressDialog, dl_tracker


GENRE_EQUIVALENTS = {
    28: 10759,
    12: 10759,
    16: 16,
    35: 35,
    80: 80,
    99: 99,
    18: 18,
    10751: 10751,
    14: 10765,
    9648: 9648,
    878: 10765,
    53: 80,
    10752: 10768,
    37: 37,
    10759: [28, 12],
    10762: 10751,
    10765: [878, 14],
    10768: 10752,
}


@dataclass
class Toast:
    message: str
    severity: str = "info"  # info | success | warning | error
    expires_at: float = 0.0


@dataclass
class DrilldownState:
    open: bool = False
    show_item: Any = None
    is_anilist: bool = False
    seasons: list[Any] = field(default_factory=list)
    selected_season_idx: int = 0
    episodes: list[Any] = field(default_factory=list)
    selected_ep_idx: int = 0
    loading_seasons: bool = False
    loading_episodes: bool = False
    error: str = ""


@dataclass
class ScrapingState:
    open: bool = False
    item: Any = None
    queue: list[Any] = field(default_factory=list)
    dialog: TUIProgressDialog = field(default_factory=TUIProgressDialog)
    cancelled: bool = False
    finished: bool = False
    found: list[Any] = field(default_factory=list)
    statuses: dict[str, Any] = field(default_factory=dict)


@dataclass
class SourcesState:
    open: bool = False
    item: Any = None
    all_sources: list[Any] = field(default_factory=list)
    queue: list[Any] = field(default_factory=list)
    statuses: dict[str, Any] = field(default_factory=dict)
    type_filter: str = "all"      # all | torrents | web
    quality_filter: str = "all"   # all | 1080p+ | 720p+
    lang_filter: str = "all"      # all | pl | en
    sort_mode: str = "default"    # default | seeds | size
    selected_idx: int = 0
    show_diag: bool = False


@dataclass
class StreamState:
    open: bool = False
    source: Any = None
    status_text: str = ""
    progress: float = 0.05
    playing_in_mpv: bool = False
    cancelled: bool = False


@dataclass
class DownloadModalState:
    open: bool = False
    sources_list: list[Any] = field(default_factory=list)
    queue: list[Any] = field(default_factory=list)
    current_idx: int = 0
    total_queue: int = 1
    active: bool = False


@dataclass
class SettingsDraft:
    open: bool = False
    active_tab: int = 0
    ui_lang: str = "en"
    providers_lang: str = "Polish+English"
    theme: str = "fanfilm-purple"
    advanced_mode: bool = False
    anime_title_lang: str = "romaji"
    discord_enabled: bool = True
    discord_client_id: str = "1517667151920496821"
    rpc_menu: bool = True
    rpc_scraping: bool = True
    rpc_watching: bool = True
    rpc_time: bool = True
    rpc_images: bool = True
    movie_path: str = ""
    tv_path: str = ""
    torrentio_enabled: bool = True
    torrent_engine: str = "qbittorrent"
    torrentio_url: str = "https://torrentio.strem.fun"
    qb_url: str = "http://localhost:8080"
    qb_user: str = "admin"
    qb_pass: str = ""
    buf_threshold: str = "5.0"
    seeding_limits: bool = False
    ratio_limit: str = "1.0"
    time_limit: str = "168"
    seed_action: str = "stop"
    update_check: bool = True


@dataclass
class LogsState:
    open: bool = False
    log_path: str = ""
    lines: list[str] = field(default_factory=list)
    filter_text: str = ""
    only_errors: bool = False
    auto_scroll: bool = True
    scroll_to_bottom: bool = False
    last_refresh: float = 0.0
    verbose_fflog: bool = False


@dataclass
class ConfirmModalState:
    open: bool = False
    title: str = ""
    message: str = ""
    on_confirm: Optional[Callable[[], None]] = None
    on_cancel: Optional[Callable[[], None]] = None


class GuiController:
    """Thread-safe application state and background workers for FanFilm Desktop GUI."""

    def __init__(self) -> None:
        self._main_queue: queue.Queue[Callable[[], None]] = queue.Queue()

        # Runtime services
        self.cf_server = None
        self.discord_rpc = None
        self.theme_name = "fanfilm-purple"
        self.view_mode = "grid"  # grid | list
        self.anime_mode = False
        self.last_watched_entries: list[tuple[Any, float]] = []
        self.shelf_popular: list[Any] = []
        self.shelf_top_rated: list[Any] = []
        self.shelf_scroll_targets: dict[str, float] = {}

        # Catalog navigation
        self.section = "menu-trending"
        self.section_gen = 0
        self.media_filter = "all"  # all | movie | show
        self.search_input = ""
        self.current_search_query = ""
        self.seasonal_year = datetime.now().year

        # Data
        self.items: list[Any] = []
        self.genres: list[dict[str, Any]] = []
        self.seasons_list: list[dict[str, Any]] = []
        self.progress_map: dict[str, str] = {}
        self.selected_item: Any = None
        self.selected_idx: int = -1
        self.genre_map_cache: dict[int, str] = {}
        self.romanized_refs: set[str] = set()
        self.active_sub_title: str = ""

        # Pagination / loading
        self.page = 1
        self.has_more = True
        self.is_loading = False
        self.is_loading_more = False

        # Updates
        self.available_update = None
        self.update_dismissed = False
        self.update_checking = False
        self.update_installing = False
        self.update_installed = False
        self.update_status_msg = ""

        # Modals & Notifications
        self.drilldown = DrilldownState()
        self.scraping = ScrapingState()
        self.sources = SourcesState()
        self.stream = StreamState()
        self.dl_modal = DownloadModalState()
        self.downloads_open = False
        self.logs = LogsState()
        self.settings_draft = SettingsDraft()
        self.confirm = ConfirmModalState()
        self.alert_message = ""
        self.toasts: list[Toast] = []

    # ------------------------------------------------------------------
    # Thread marshalling & lifecycle
    # ------------------------------------------------------------------

    def post(self, fn: Callable[[], None]) -> None:
        self._main_queue.put(fn)

    def pump_events(self) -> None:
        while True:
            try:
                fn = self._main_queue.get_nowait()
            except queue.Empty:
                break
            try:
                fn()
            except Exception as exc:
                print(f"[GUI pump error] {exc}", file=sys.stderr)

        now = time.time()
        if self.toasts:
            self.toasts = [t for t in self.toasts if t.expires_at > now]
        if self.logs.open and (now - self.logs.last_refresh) >= 1.2:
            self.refresh_logs()

    @property
    def has_active_work(self) -> bool:
        return (
            self.is_loading
            or self.is_loading_more
            or self.scraping.open
            or self.stream.open
            or self.dl_modal.open
            or self.drilldown.loading_seasons
            or self.drilldown.loading_episodes
            or self.update_checking
            or self.update_installing
            or bool(self.toasts)
        )

    def notify(self, msg: str, severity: str = "info", duration: float = 4.0) -> None:
        self.toasts.append(Toast(message=str(msg), severity=severity, expires_at=time.time() + duration))
        if len(self.toasts) > 5:
            self.toasts = self.toasts[-5:]

    def startup(self) -> None:
        from tui.server import CloudflareServer
        from tui.discord_rpc import DiscordRPCManager

        self.cf_server = CloudflareServer(self)
        self.cf_server.start()

        self.setup_settings()

        raw_theme = settings.getString("tui.theme")
        self.theme_name = raw_theme if raw_theme in ("fanfilm-purple", "fanfilm-gold", "fanfilm-crimson") else "fanfilm-purple"

        rpc_enabled = settings.getString("tui.discord_rpc_enabled") != "false"
        rpc_client_id = settings.getString("tui.discord_client_id") or "1517667151920496821"
        self.discord_rpc = DiscordRPCManager(client_id=rpc_client_id, enabled=rpc_enabled)
        self.discord_rpc.start()

        self.load_genre_map()
        self.refresh_last_watched()
        self.select_section("menu-trending")
        if os.environ.get("FANFILM_NO_UPDATE_CHECK") != "1":
            self.check_updates_async(manual=False)

    def shutdown(self) -> None:
        if self.cf_server:
            try:
                self.cf_server.stop()
            except Exception:
                pass
        if self.discord_rpc:
            try:
                self.discord_rpc.shutdown()
            except Exception:
                pass
        try:
            from tui.qbittorrent import stop_headless_qbittorrent

            stop_headless_qbittorrent()
        except Exception:
            pass

    def setup_settings(self) -> None:
        if not settings.getString("tui.ui_lang"):
            settings.set("tui.ui_lang", "en")
        apply_locale_from_ui_lang()
        if not settings.getString("tui.update_check_enabled"):
            settings.set("tui.update_check_enabled", "true")
        if not settings.getString("tui.theme"):
            settings.set("tui.theme", "fanfilm-purple")
        if not settings.getString("tui.poster.type"):
            settings.set("tui.poster.type", "auto")
        if not settings.getString("tui.discord_rpc_enabled"):
            settings.set("tui.discord_rpc_enabled", "true")
        if not settings.getString("tui.discord_client_id"):
            settings.set("tui.discord_client_id", "1517667151920496821")
        for key in (
            "tui.discord_show_menu",
            "tui.discord_show_scraping",
            "tui.discord_show_watching",
            "tui.discord_show_time",
            "tui.discord_show_images",
        ):
            if not settings.getString(key):
                settings.set(key, "true")

        if not settings.getString("torrentio.enabled"):
            settings.set("torrentio.enabled", "true")
        if not settings.getString("torrentio.base_url"):
            settings.set("torrentio.base_url", "https://torrentio.strem.fun")
        if not settings.getString("torrent.engine"):
            settings.set("torrent.engine", "qbittorrent")
        if not settings.getString("qbittorrent.url"):
            settings.set("qbittorrent.url", "http://localhost:8080")
        if not settings.getString("torrent.buffering_threshold") or settings.getString("torrent.buffering_threshold") == "1.0":
            settings.set("torrent.buffering_threshold", "5.0")

        if not settings.getString("qbittorrent.username"):
            qb_user = "admin"
            try:
                for filename in ("qBittorrent.conf", "qBittorrent-nox.conf"):
                    path = os.path.expanduser(f"~/.config/qBittorrent/{filename}")
                    if os.path.exists(path):
                        with open(path, "r", encoding="utf-8") as fh:
                            for line in fh:
                                if "WebUI\\Username=" in line:
                                    qb_user = line.split("=", 1)[1].strip()
                                    break
            except Exception:
                pass
            settings.set("qbittorrent.username", qb_user)
        if not settings.getString("qbittorrent.password"):
            settings.set("qbittorrent.password", "")

        if not settings.getString("movie.download.path") or not settings.getString("tv.download.path"):
            from pathlib import Path
            from tui.environment import REPO_ROOT

            if (REPO_ROOT / "plugin.video").is_dir():
                dl_path = str((REPO_ROOT / "downloads").resolve())
            else:
                dl_path = str((Path.home() / "Downloads" / "FanFilm").resolve())
            os.makedirs(dl_path, exist_ok=True)
            settings.set("movie.download.path", dl_path)
            settings.set("tv.download.path", dl_path)
            settings.set("downloads", "true")
            settings.set("download.show_manager", "false")

        lang = settings.getString("providers.lang")
        if not lang:
            settings.set("providers.lang", "Polish+English")
            lang = "Polish+English"

        en_providers = [
            "african", "animerealms", "dahmermovies", "embed2", "filmlinks4u",
            "goojara", "multivid", "onlyflix", "streamimdb", "videasy",
            "vidlink", "vidzee", "vixsrc", "vsembed_vidsrc", "webstreamr", "yesmovies",
        ]
        pl_providers = [
            "adapterpl", "animezone", "bajeczki24", "cda", "cdahd", "desuonline",
            "docchi", "dramaclub24", "dramaqueen", "ekinotv", "filman", "filmoteka",
            "frixysubs", "ninateka", "obejrzyj_filmy", "ogladajcc",
            "rapideo_nopremium_twojlimit", "shinden", "starekino", "tb7_xt7",
            "tvpvod", "vestroiakr", "vodpl", "wrzucaj", "youtube_channels", "zaluknijcc",
        ]
        torrent_providers = ["seadex", "torrentio", "torrentio_anime"]

        if lang == "Polish":
            for p in en_providers:
                settings.set(f"provider.{p}", "false")
            for p in pl_providers:
                settings.set(f"provider.{p}", "true")
        elif lang == "English":
            for p in en_providers:
                settings.set(f"provider.{p}", "true")
            for p in pl_providers:
                settings.set(f"provider.{p}", "false")
        else:
            for p in en_providers + pl_providers:
                settings.set(f"provider.{p}", "true")

        torrentio_enabled = "false" if settings.getString("torrentio.enabled") == "false" else "true"
        for p in torrent_providers:
            settings.set(f"provider.{p}", torrentio_enabled)

    # ------------------------------------------------------------------
    # Updates
    # ------------------------------------------------------------------

    def check_updates_async(self, manual: bool = False) -> None:
        if self.update_checking:
            return
        self.update_checking = True
        self.update_status_msg = tr("update_checking") if manual else ""

        def _worker():
            try:
                if not manual and settings.getString("tui.update_check_enabled") == "false":
                    self.post(lambda: setattr(self, "update_checking", False))
                    return
                from tui.updater import check_for_updates

                info = check_for_updates()
            except Exception:
                info = None

            def _apply():
                self.update_checking = False
                if info:
                    self.available_update = info
                    self.update_dismissed = False
                    self.update_status_msg = tr("update_available", label=info.label)
                elif manual:
                    self.update_status_msg = tr("update_none")

            self.post(_apply)

        Thread(target=_worker, daemon=True, name="GuiUpdateCheck").start()

    def install_update_async(self) -> None:
        if self.update_installing or not self.available_update:
            return
        self.update_installing = True
        self.update_status_msg = tr("update_installing")
        info = self.available_update

        def _worker():
            from tui.updater import install_update

            ok, msg = install_update(info)

            def _apply():
                self.update_installing = False
                if ok:
                    self.update_installed = True
                    self.update_status_msg = tr("update_installed")
                    self.notify(self.update_status_msg, severity="success", duration=6.0)
                else:
                    err = tr("update_failed", error=msg)
                    self.update_status_msg = err
                    self.notify(err, severity="error", duration=6.0)

            self.post(_apply)

        Thread(target=_worker, daemon=True, name="GuiUpdateInstall").start()

    # ------------------------------------------------------------------
    # Metadata helpers
    # ------------------------------------------------------------------

    def load_genre_map(self) -> None:
        def _worker():
            try:
                from lib.ff.tmdb import tmdb

                merged = {}
                for g in list(tmdb.genres("movie")) + list(tmdb.genres("show")):
                    gid, name = g.get("id"), g.get("name")
                    if gid and name:
                        merged[gid] = name
                self.post(lambda: self.genre_map_cache.update(merged))
            except Exception:
                pass

        Thread(target=_worker, daemon=True, name="GuiGenreMap").start()

    def get_genre_list(self, item: Any, limit: int = 3) -> list[str]:
        if item is None or isinstance(item, dict):
            return []
        gmap = get_genre_map()

        def _extract(it) -> list[str]:
            if it is None:
                return []
            if hasattr(it, "getVideoInfoTag"):
                raw_g = it.getVideoInfoTag().getGenre()
                if raw_g:
                    if isinstance(raw_g, list):
                        clean = [str(g).strip() for g in raw_g if str(g).strip() and str(g).strip() not in ("Nieznany", "Unknown")]
                        if clean:
                            return clean[:limit]
                    elif isinstance(raw_g, str):
                        val = raw_g.strip()
                        if val and val not in ("Nieznany", "Unknown"):
                            parts = [p.strip() for p in val.replace(" / ", ",").split(",") if p.strip()]
                            if parts:
                                return parts[:limit]

            sd = getattr(it, "source_data", None)
            if isinstance(sd, dict):
                genre_ids = sd.get("genre_ids")
                if isinstance(genre_ids, list) and genre_ids:
                    names = []
                    for gid in genre_ids:
                        igid = int(gid) if isinstance(gid, str) and gid.isdigit() else gid
                        name = gmap.get(gid) or gmap.get(igid) or self.genre_map_cache.get(igid)
                        if name:
                            names.append(str(name))
                    if names:
                        return names[:limit]
                genres_list = sd.get("genres")
                if isinstance(genres_list, list) and genres_list:
                    names = []
                    for g in genres_list:
                        if isinstance(g, dict) and g.get("name"):
                            names.append(str(g["name"]))
                        elif isinstance(g, int):
                            name = gmap.get(g) or self.genre_map_cache.get(g)
                            if name:
                                names.append(str(name))
                    if names:
                        return names[:limit]

            raw_attr = getattr(it, "genres", None)
            if isinstance(raw_attr, list) and raw_attr:
                names = []
                for g in raw_attr:
                    if isinstance(g, int):
                        name = gmap.get(g) or self.genre_map_cache.get(g)
                        if name:
                            names.append(str(name))
                    elif isinstance(g, dict) and g.get("name"):
                        names.append(str(g["name"]))
                    elif g:
                        names.append(str(g))
                if names:
                    return names[:limit]
            return []

        res = _extract(item)
        if not res and hasattr(item, "show_item") and item.show_item:
            res = _extract(item.show_item)
        return res

    def get_genre_string(self, item: Any) -> str:
        names = self.get_genre_list(item, limit=2)
        if names:
            return ", ".join(names)
        if hasattr(item, "ref") and (getattr(item.ref, "is_season", False) or getattr(item.ref, "is_episode", False)):
            try:
                from lib.ff.info import ffinfo
                from lib.defs import MediaRef

                tv_item = ffinfo.get_item(MediaRef("show", item.ref.ffid))
                if tv_item:
                    names = self.get_genre_list(tv_item, limit=2)
                    if names:
                        return ", ".join(names)
            except Exception:
                pass
        return tr("unknown")

    def get_display_title(self, idx: int, item: Any) -> str:
        if isinstance(item, dict):
            return sanitize_title(str(item.get("name", "")))
        title = item.title
        if hasattr(item, "ref") and item.ref.is_episode:
            show_title = item.vtag.getEnglishTvShowTitle() or item.vtag.getTvShowTitle() or tr("type_show")
            title = f"{show_title} - S{item.season:02d}E{item.episode:02d}"
        title = sanitize_title(title)
        if self.section == "menu-progress":
            pct = self.progress_map.get(str(idx))
            if pct:
                return f"{title} ({pct})"
        return title

    def filtered_items(self) -> list[tuple[int, Any]]:
        out: list[tuple[int, Any]] = []
        for idx, item in enumerate(self.items):
            if item is None:
                continue
            if hasattr(item, "ref"):
                is_movie = item.ref.is_movie
                if self.media_filter == "movie" and not is_movie:
                    continue
                if self.media_filter == "show" and is_movie:
                    continue
            out.append((idx, item))
        return out

    def filtered_genres(self) -> list[dict[str, Any]]:
        out = []
        for g in self.genres:
            movie_id = g.get("movie_id")
            show_id = g.get("show_id")
            if self.media_filter == "movie" and not movie_id:
                continue
            if self.media_filter == "show" and not show_id:
                continue
            out.append(g)
        return out

    # ------------------------------------------------------------------
    # Catalog navigation & loaders
    # ------------------------------------------------------------------

    def toggle_anime_mode(self) -> None:
        self.anime_mode = not self.anime_mode
        if not self.anime_mode and self.section in ("menu-seasonal",) or self.section.startswith("seasonal-results:"):
            self.select_section("menu-trending")
        elif self.section.startswith("genre-"):
            self.select_section("menu-genres")
        else:
            self.select_section(self.section)

    def select_section(self, section_id: str) -> None:
        self.section_gen += 1
        gen = self.section_gen
        self.section = section_id
        self.active_sub_title = ""
        self.items = []
        self.genres = []
        self.seasons_list = []
        self.progress_map = {}
        self.selected_item = None
        self.selected_idx = -1
        self.page = 1
        self.has_more = section_id in ("menu-trending", "menu-popular", "menu-top-rated", "menu-search")
        self.is_loading_more = False

        if section_id == "menu-search":
            self.is_loading = False
            self._set_rpc(tr("rpc_browsing"), tr("rpc_search"))
            return

        if section_id == "menu-seasonal":
            self.is_loading = False
            self._build_seasonal_choices()
            self._set_rpc(tr("rpc_browsing"), tr("rpc_seasonal"))
            return

        self.is_loading = True
        rpc_key_map = {
            "menu-trending": "rpc_home",
            "menu-popular": "rpc_popular",
            "menu-top-rated": "rpc_top_rated",
            "menu-genres": "rpc_genres",
            "menu-progress": "rpc_progress",
        }
        self._set_rpc(tr("rpc_browsing"), tr(rpc_key_map.get(section_id, "rpc_home")))

        if section_id in ("menu-trending", "menu-popular", "menu-top-rated"):
            self._spawn_catalog_fetch(section_id, gen, page=1)
            if section_id == "menu-trending":
                self._spawn_home_secondary_shelves(gen)
        elif section_id == "menu-genres":
            self._spawn_genres_fetch(gen)
        elif section_id == "menu-progress":
            self._spawn_progress_fetch(gen)

    def refresh_last_watched(self) -> None:
        def _worker():
            try:
                from lib.defs import MediaRef
                from lib.ff.info import ffinfo

                raw = load_local_progress()
                rows = []
                for ref_str, data in raw.items():
                    try:
                        ref = MediaRef.from_slash_string(ref_str)
                        if ref:
                            it = ffinfo.get_item(ref)
                            if it:
                                pct = max(0.0, min(1.0, float(data.get("percent", 0)) / 100.0))
                                rows.append((it, pct, float(data.get("updated_at", 0))))
                    except Exception:
                        pass
                rows.sort(key=lambda r: r[2], reverse=True)
                entries = [(r[0], r[1]) for r in rows[:12]]
                self.post(lambda: setattr(self, "last_watched_entries", entries))
            except Exception:
                pass

        Thread(target=_worker, daemon=True, name="GuiLastWatched").start()

    def _spawn_home_secondary_shelves(self, gen: int) -> None:
        self.shelf_popular = []
        self.shelf_top_rated = []

        def _worker():
            try:
                if self.anime_mode:
                    from lib.api.anilist import get_popular_anime, get_top_rated_anime

                    pop = get_popular_anime(page=1)
                    top = get_top_rated_anime(page=1)
                else:
                    from lib.ff.tmdb import tmdb

                    pm = list(tmdb.discover_list("movie", "popular", page=1))[:10]
                    ps = list(tmdb.discover_list("show", "popular", page=1))[:10]
                    pop = [x for pair in zip(pm, ps) for x in pair]
                    tm = list(tmdb.discover_list("movie", "top_rated", page=1))[:10]
                    ts = list(tmdb.discover_list("show", "top_rated", page=1))[:10]
                    top = [x for pair in zip(tm, ts) for x in pair]

                def _apply():
                    if gen != self.section_gen:
                        return
                    self.shelf_popular = pop
                    self.shelf_top_rated = top

                self.post(_apply)
            except Exception:
                pass

        Thread(target=_worker, daemon=True, name="GuiHomeShelves").start()

    def _set_rpc(self, state_txt: str, details_txt: str, **kwargs) -> None:
        if self.discord_rpc:
            self.discord_rpc.set_status(state_txt, details_txt, **kwargs)

    def _build_seasonal_choices(self) -> None:
        self.seasons_list = [
            {"type": "seasonal_choice", "name": tr("season_winter"), "code": "winter", "year": self.seasonal_year},
            {"type": "seasonal_choice", "name": tr("season_spring"), "code": "spring", "year": self.seasonal_year},
            {"type": "seasonal_choice", "name": tr("season_summer"), "code": "summer", "year": self.seasonal_year},
            {"type": "seasonal_choice", "name": tr("season_fall"), "code": "fall", "year": self.seasonal_year},
        ]

    def change_seasonal_year(self, offset: int) -> None:
        self.seasonal_year += offset
        if self.section == "menu-seasonal":
            self._build_seasonal_choices()

    def open_seasonal_results(self, code: str, year: int) -> None:
        self.section_gen += 1
        gen = self.section_gen
        menu_id = f"seasonal-results:{code}:{year}"
        self.section = menu_id
        self.active_sub_title = tr("season_title", season=code.capitalize(), year=year)
        self.items = []
        self.selected_item = None
        self.selected_idx = -1
        self.page = 1
        self.has_more = True
        self.is_loading = True

        def _worker():
            try:
                from lib.api.anilist import get_seasonal_anime

                results = get_seasonal_anime(code, year, page=1)
                self.post(lambda: self._finish_items(gen, menu_id, results, page=1))
            except Exception as exc:
                self.post(lambda e=exc: self._fail_load(gen, str(e)))

        Thread(target=_worker, daemon=True, name="GuiSeasonal").start()

    def submit_search(self, query: str) -> None:
        q = query.strip()
        if not q:
            return
        self.section_gen += 1
        gen = self.section_gen
        self.section = "menu-search"
        self.active_sub_title = q
        self.current_search_query = q
        self.items = []
        self.selected_item = None
        self.selected_idx = -1
        self.page = 1
        self.has_more = True
        self.is_loading = True
        self._set_rpc(tr("rpc_browsing"), tr("rpc_searching", query=q))

        def _worker():
            try:
                if self.anime_mode:
                    from lib.api.anilist import search_anime

                    res = search_anime(q, page=1)
                    page = 1
                else:
                    from lib.ff.tmdb import tmdb

                    res = []
                    for p in (1, 2):
                        res.extend(list(tmdb.search("multi", q, page=p)))
                    page = 2
                self.post(lambda: self._finish_items(gen, "menu-search", res, page=page))
            except Exception as exc:
                self.post(lambda e=exc: self._fail_load(gen, str(e)))

        Thread(target=_worker, daemon=True, name="GuiSearch").start()

    def open_genre(self, genre: dict[str, Any]) -> None:
        self.section_gen += 1
        gen = self.section_gen
        genre_name = genre.get("name", tr("unknown"))
        self.active_sub_title = genre_name
        self.items = []
        self.selected_item = None
        self.selected_idx = -1
        self.page = 1
        self.has_more = True
        self.is_loading = True
        self._set_rpc(tr("rpc_browsing"), tr("rpc_genre", name=genre_name))

        if "code" in genre:
            code = genre["code"]
            menu_id = f"genre-anime:{code}"
            self.section = menu_id

            def _worker():
                try:
                    from lib.api.anilist import get_anime_by_genre

                    res = get_anime_by_genre(code, page=1)
                    self.post(lambda: self._finish_items(gen, menu_id, res, page=1))
                except Exception as exc:
                    self.post(lambda e=exc: self._fail_load(gen, str(e)))

            Thread(target=_worker, daemon=True, name="GuiAnimeGenre").start()
            return

        movie_id = genre.get("movie_id")
        show_id = genre.get("show_id")
        if movie_id and not show_id and not isinstance(movie_id, list):
            show_id = GENRE_EQUIVALENTS.get(movie_id)
        elif show_id and not movie_id and not isinstance(show_id, list):
            movie_id = GENRE_EQUIVALENTS.get(show_id)

        m_str = ",".join(str(x) for x in movie_id) if isinstance(movie_id, list) else str(movie_id)
        s_str = ",".join(str(x) for x in show_id) if isinstance(show_id, list) else str(show_id)
        menu_id = f"genre-combined:{m_str}:{s_str}"
        self.section = menu_id

        def _worker():
            try:
                res = self._fetch_combined_genre(movie_id, show_id, page=1)
                self.post(lambda: self._finish_items(gen, menu_id, res, page=1))
            except Exception as exc:
                self.post(lambda e=exc: self._fail_load(gen, str(e)))

        Thread(target=_worker, daemon=True, name="GuiGenreCombined").start()

    def _fetch_combined_genre(self, movie_id, show_id, page: int) -> list[Any]:
        from lib.ff.tmdb import tmdb

        movies = []
        shows = []
        if movie_id:
            q = "|".join(str(x) for x in movie_id) if isinstance(movie_id, list) else str(movie_id)
            movies.extend(list(tmdb.discover("movie", with_genres=q, page=page))[:30])
        if show_id:
            q = "|".join(str(x) for x in show_id) if isinstance(show_id, list) else str(show_id)
            shows.extend(list(tmdb.discover("show", with_genres=q, page=page))[:30])
        out = []
        for m, s in zip(movies, shows):
            out.extend((m, s))
        if len(movies) > len(shows):
            out.extend(movies[len(shows) :])
        elif len(shows) > len(movies):
            out.extend(shows[len(movies) :])
        return out

    def _spawn_catalog_fetch(self, section_id: str, gen: int, page: int) -> None:
        def _worker():
            try:
                if self.anime_mode:
                    from lib.api.anilist import get_popular_anime, get_top_rated_anime, get_trending_anime

                    fn = {
                        "menu-trending": get_trending_anime,
                        "menu-popular": get_popular_anime,
                        "menu-top-rated": get_top_rated_anime,
                    }[section_id]
                    res = fn(page=page)
                    next_p = page
                else:
                    from lib.ff.tmdb import tmdb

                    movies, shows = [], []
                    pages = (page, page + 1)
                    if section_id == "menu-trending":
                        for p in pages:
                            movies.extend(list(tmdb.trending("movie", "week", page=p))[:15])
                            shows.extend(list(tmdb.trending("show", "week", page=p))[:15])
                    else:
                        kind = "popular" if section_id == "menu-popular" else "top_rated"
                        for p in pages:
                            movies.extend(list(tmdb.discover_list("movie", kind, page=p))[:15])
                            shows.extend(list(tmdb.discover_list("show", kind, page=p))[:15])
                    res = []
                    for m, s in zip(movies, shows):
                        res.extend((m, s))
                    if len(movies) > len(shows):
                        res.extend(movies[len(shows) :])
                    elif len(shows) > len(movies):
                        res.extend(shows[len(movies) :])
                    next_p = pages[-1]

                self.post(lambda: self._finish_items(gen, section_id, res, page=next_p))
            except Exception as exc:
                self.post(lambda e=exc: self._fail_load(gen, str(e)))

        Thread(target=_worker, daemon=True, name="GuiCatalog").start()

    def _spawn_genres_fetch(self, gen: int) -> None:
        def _worker():
            try:
                if self.anime_mode:
                    res = get_anime_genres()
                    self.post(lambda: self._finish_genres(gen, res))
                    return
                from lib.ff.tmdb import tmdb

                m_genres = list(tmdb.genres("movie"))
                s_genres = list(tmdb.genres("show"))
                groups = [
                    {"name": tr("genre_action_adv"), "movie_ids": [28, 12], "show_ids": [10759]},
                    {"name": tr("genre_scifi_fantasy"), "movie_ids": [878, 14], "show_ids": [10765]},
                    {"name": tr("genre_war_politics"), "movie_ids": [10752], "show_ids": [10768]},
                    {"name": tr("genre_kids_family"), "movie_ids": [10751], "show_ids": [10762, 10751]},
                    {"name": tr("genre_crime_thriller"), "movie_ids": [80, 53], "show_ids": [80]},
                ]
                gm, gs = set(), set()
                for grp in groups:
                    gm.update(grp["movie_ids"])
                    gs.update(grp["show_ids"])
                results = [{"name": grp["name"], "movie_id": grp["movie_ids"], "show_id": grp["show_ids"]} for grp in groups]
                merged: dict[str, dict[str, Any]] = {}
                for g in m_genres:
                    if g.get("id") in gm or not g.get("name"):
                        continue
                    key = g["name"].lower().strip()
                    merged[key] = {"name": g["name"], "movie_id": g.get("id"), "show_id": None}
                for g in s_genres:
                    if g.get("id") in gs or not g.get("name"):
                        continue
                    key = g["name"].lower().strip()
                    if key in merged:
                        merged[key]["show_id"] = g.get("id")
                    else:
                        merged[key] = {"name": g["name"], "movie_id": None, "show_id": g.get("id")}
                extra = sorted(merged.values(), key=lambda x: x["name"])
                results.extend(extra)
                self.post(lambda: self._finish_genres(gen, results))
            except Exception as exc:
                self.post(lambda e=exc: self._fail_load(gen, str(e)))

        Thread(target=_worker, daemon=True, name="GuiGenres").start()

    def _spawn_progress_fetch(self, gen: int) -> None:
        def _worker():
            try:
                from lib.defs import MediaRef
                from lib.ff.info import ffinfo

                raw = load_local_progress()
                rows = []
                for ref_str, data in raw.items():
                    try:
                        ref = MediaRef.from_slash_string(ref_str)
                        if ref:
                            item = ffinfo.get_item(ref)
                            if item:
                                rows.append((item, int(data["percent"]), data.get("updated_at", 0)))
                    except Exception:
                        pass
                rows.sort(key=lambda x: x[2], reverse=True)
                items = [r[0] for r in rows]
                pmap = {str(i): f"{r[1]}%" for i, r in enumerate(rows)}
                self.post(lambda: self._finish_items(gen, "menu-progress", items, progress_map=pmap, page=1, has_more=False))
            except Exception as exc:
                self.post(lambda e=exc: self._fail_load(gen, str(e)))

        Thread(target=_worker, daemon=True, name="GuiProgress").start()

    def _finish_items(self, gen: int, section_id: str, results: list[Any], page: int = 1, progress_map: Optional[dict[str, str]] = None, has_more: bool = True) -> None:
        if gen != self.section_gen or self.section != section_id:
            return
        self.is_loading = False
        self.items = list(results)
        self.progress_map = progress_map or {}
        self.page = page
        self.has_more = has_more and bool(results)
        self.romanized_refs.clear()
        if self.items and self.selected_item is None:
            self.selected_idx = 0
            self.selected_item = self.items[0]
        self._fetch_romanized_titles(self.items, gen)

    def _finish_genres(self, gen: int, genres: list[dict[str, Any]]) -> None:
        if gen != self.section_gen or self.section != "menu-genres":
            return
        self.is_loading = False
        self.genres = genres
        self.has_more = False

    def _fail_load(self, gen: int, err: str) -> None:
        if gen != self.section_gen:
            return
        self.is_loading = False
        self.is_loading_more = False
        self.notify(tr("load_error", error=err), severity="error")

    def load_next_page(self) -> None:
        if self.is_loading or self.is_loading_more or not self.has_more:
            return
        gen = self.section_gen
        menu_id = self.section
        if menu_id not in ("menu-trending", "menu-popular", "menu-top-rated", "menu-search") and not menu_id.startswith(("genre-", "seasonal-results:")):
            return

        self.is_loading_more = True
        next_page = self.page + 1

        def _worker():
            try:
                results: list[Any] = []
                if self.anime_mode:
                    from lib.api import anilist

                    if menu_id == "menu-trending":
                        results = anilist.get_trending_anime(page=next_page)
                    elif menu_id == "menu-popular":
                        results = anilist.get_popular_anime(page=next_page)
                    elif menu_id == "menu-top-rated":
                        results = anilist.get_top_rated_anime(page=next_page)
                    elif menu_id == "menu-search" and self.current_search_query:
                        results = anilist.search_anime(self.current_search_query, page=next_page)
                    elif menu_id.startswith("genre-anime:"):
                        results = anilist.get_anime_by_genre(menu_id.split(":", 1)[1], page=next_page)
                    elif menu_id.startswith("seasonal-results:"):
                        _, scode, syear = menu_id.split(":")
                        results = anilist.get_seasonal_anime(scode, int(syear), page=next_page)
                else:
                    from lib.ff.tmdb import tmdb

                    if menu_id == "menu-trending":
                        ms = list(tmdb.trending("movie", "week", page=next_page))[:15]
                        ss = list(tmdb.trending("show", "week", page=next_page))[:15]
                        for m, s in zip(ms, ss):
                            results.extend((m, s))
                    elif menu_id in ("menu-popular", "menu-top-rated"):
                        kind = "popular" if menu_id == "menu-popular" else "top_rated"
                        ms = list(tmdb.discover_list("movie", kind, page=next_page))[:15]
                        ss = list(tmdb.discover_list("show", kind, page=next_page))[:15]
                        for m, s in zip(ms, ss):
                            results.extend((m, s))
                    elif menu_id == "menu-search" and self.current_search_query:
                        results = list(tmdb.search("multi", self.current_search_query, page=next_page))
                    elif menu_id.startswith("genre-combined:"):
                        _, m_s, s_s = menu_id.split(":")
                        mid = None if m_s == "None" else ([int(x) for x in m_s.split(",")] if "," in m_s else int(m_s))
                        sid = None if s_s == "None" else ([int(x) for x in s_s.split(",")] if "," in s_s else int(s_s))
                        results = self._fetch_combined_genre(mid, sid, page=next_page)

                def _append():
                    self.is_loading_more = False
                    if gen != self.section_gen or self.section != menu_id:
                        return
                    if not results:
                        self.has_more = False
                        return
                    self.page = next_page
                    self.items.extend(results)
                    self._fetch_romanized_titles(self.items, gen)

                self.post(_append)
            except Exception:
                self.post(lambda: setattr(self, "is_loading_more", False))

        Thread(target=_worker, daemon=True, name="GuiNextPage").start()

    def _fetch_romanized_titles(self, results: list[Any], gen: int) -> None:
        if get_ui_lang() == "en":
            return

        def _worker():
            try:
                from cdefs import InfoDetails
                from lib.defs import MediaRef
                from lib.ff.info import ffinfo

                snapshot = list(enumerate(results))
                for idx, it in snapshot:
                    if gen != self.section_gen:
                        return
                    if it is None or isinstance(it, dict) or getattr(it, "is_anilist", False):
                        continue
                    if not hasattr(it, "ref") or not it.ref.ffid:
                        continue
                    rkey = str(it.ref)
                    if rkey in self.romanized_refs:
                        continue
                    if not sanitize_title(it.title) or any(ord(c) > 0x024F for c in it.title):
                        self.romanized_refs.add(rkey)
                        full_it = ffinfo.get_item(
                            MediaRef(it.ref.type, it.ref.ffid),
                            details=InfoDetails.INFO_LANG | InfoDetails.SHOW_SEASONS,
                        )
                        if full_it and full_it.vtag.getEnglishTitle():
                            it.title = full_it.vtag.getEnglishTitle()
            except Exception:
                pass

        Thread(target=_worker, daemon=True, name="GuiRomanize").start()

    def request_delete_progress(self, item: Any) -> None:
        if not item or not hasattr(item, "ref"):
            return
        title = sanitize_title(item.title)

        def _do_delete():
            delete_local_progress(str(item.ref))
            self.notify(tr("removed_progress", title=title), severity="info")
            self.refresh_last_watched()
            if self.section == "menu-progress":
                self.select_section("menu-progress")

        self.confirm = ConfirmModalState(
            open=True,
            title=tr("bind_delete"),
            message=tr("confirm_delete", title=title),
            on_confirm=_do_delete,
        )

    # ------------------------------------------------------------------
    # Item drilldown (Seasons / Episodes) -> Scraping -> Sources
    # ------------------------------------------------------------------

    def open_item(self, item: Any) -> None:
        if not item:
            return
        if isinstance(item, dict):
            if item.get("type") == "seasonal_choice":
                self.open_seasonal_results(item["code"], item["year"])
            elif "name" in item:
                self.open_genre(item)
            return

        if getattr(item, "is_anilist", False):
            if item.ref.is_movie:
                self.start_scraping(item, [item])
            else:
                self._open_anilist_episodes(item)
            return

        if item.ref.is_movie or item.ref.is_episode:
            self.start_scraping(item, [item])
        else:
            self._open_tmdb_seasons(item)

    def _open_tmdb_seasons(self, tvshow: Any) -> None:
        self.drilldown = DrilldownState(open=True, show_item=tvshow, is_anilist=False, loading_seasons=True)

        def _worker():
            try:
                from cdefs import InfoDetails
                from lib.ff.info import ffinfo

                tv_item = ffinfo.get_item(tvshow.ref, details=InfoDetails.INFO_LANG | InfoDetails.SHOW_SEASONS)
                seasons = list(tv_item.season_iter()) if tv_item else []

                def _apply():
                    self.drilldown.loading_seasons = False
                    self.drilldown.seasons = seasons
                    if seasons:
                        self.load_season_episodes(0)

                self.post(_apply)
            except Exception as exc:
                self.post(lambda e=exc: setattr(self.drilldown, "error", str(e)) or setattr(self.drilldown, "loading_seasons", False))

        Thread(target=_worker, daemon=True, name="GuiSeasons").start()

    def load_season_episodes(self, season_idx: int) -> None:
        if not (0 <= season_idx < len(self.drilldown.seasons)):
            return
        self.drilldown.selected_season_idx = season_idx
        self.drilldown.episodes = []
        self.drilldown.selected_ep_idx = 0
        self.drilldown.loading_episodes = True
        season = self.drilldown.seasons[season_idx]
        tvshow = self.drilldown.show_item

        def _worker():
            try:
                from lib.defs import MediaRef
                from lib.ff.info import ffinfo

                s_item = ffinfo.get_item(MediaRef.tvshow(tvshow.ffid, season.season))
                eps = list(s_item.episode_iter()) if s_item else []

                def _apply():
                    self.drilldown.loading_episodes = False
                    self.drilldown.episodes = eps

                self.post(_apply)
            except Exception as exc:
                self.post(lambda e=exc: setattr(self.drilldown, "error", str(e)) or setattr(self.drilldown, "loading_episodes", False))

        Thread(target=_worker, daemon=True, name="GuiEpisodes").start()

    def _open_anilist_episodes(self, anime_item: Any) -> None:
        self.drilldown = DrilldownState(open=True, show_item=anime_item, is_anilist=True, loading_episodes=True)

        def _worker():
            try:
                from lib.api.anilist import get_anilist_episodes

                eps = get_anilist_episodes(anime_item.anilist_id)

                def _apply():
                    self.drilldown.loading_episodes = False
                    self.drilldown.episodes = eps

                self.post(_apply)
            except Exception as exc:
                self.post(lambda e=exc: setattr(self.drilldown, "error", str(e)) or setattr(self.drilldown, "loading_episodes", False))

        Thread(target=_worker, daemon=True, name="GuiAniEpisodes").start()

    def download_episode_batch(self, start_idx: int) -> None:
        eps = self.drilldown.episodes
        if not (0 <= start_idx < len(eps)):
            return
        q = list(eps[start_idx:])
        self.drilldown.open = False
        self.start_scraping(q[0], q)

    # ------------------------------------------------------------------
    # Scraping
    # ------------------------------------------------------------------

    def start_scraping(self, item: Any, queue_items: Optional[list[Any]] = None) -> None:
        q = list(queue_items) if queue_items else [item]
        dialog = TUIProgressDialog()
        self.scraping = ScrapingState(open=True, item=item, queue=q, dialog=dialog)
        self.drilldown.open = False

        if self.discord_rpc:
            if item.ref.is_episode:
                show_title = item.vtag.getTvShowTitle() or item.title
                state_val = tr("rpc_scraping_ep", title=item.title, season=item.season, episode=item.episode)
                details_val = show_title
            else:
                state_val = tr("rpc_scraping")
                details_val = item.title
            poster = item.getArt("poster") if hasattr(item, "getArt") else None
            self.discord_rpc.set_status(state_val, details_val, is_scraping=True, poster_url=poster)

        def _worker():
            try:
                from lib.ff.sources import sources

                ffitem, query_dict = prepare_scraping_query(item)
                sf = sources()
                sf.getConstants(ffitem=ffitem)
                found = sf.get_sources(**query_dict, progress_dialog=dialog)
            except Exception as exc:
                print(f"[GUI scrape error] {exc}", file=sys.stderr)
                found = []

            self.post(lambda: self._on_scraping_finished(found, dialog))

        Thread(target=_worker, daemon=True, name="GuiScrape").start()

    def cancel_scraping(self) -> None:
        self.scraping.cancelled = True
        self.scraping.dialog.iscanceled = True
        self.scraping.open = False
        self._set_rpc(tr("rpc_browsing"), tr("rpc_home"))

    def _on_scraping_finished(self, found: list[Any], dialog: TUIProgressDialog) -> None:
        if self.scraping.cancelled:
            return
        self.scraping.open = False
        statuses = dict(dialog.scraper_statuses)
        cf_failed = [
            name.upper()
            for name, st in statuses.items()
            if any(tok in str(st).lower() for tok in ("403", "503", "forbidden", "cloudflare"))
        ]
        q = list(self.scraping.queue)
        item = self.scraping.item

        if not found:
            if cf_failed:
                self.alert_message = tr("cf_blocked_alert", providers=", ".join(cf_failed))
            else:
                self.notify(tr("no_sources_found"), severity="warning")
            if len(q) > 1:
                self.start_scraping(q[1], q[1:])
            return

        if cf_failed:
            self.notify(tr("cf_blocked_toast", providers=", ".join(cf_failed)), severity="error", duration=7.0)

        found.sort(key=rate_source, reverse=True)
        if len(q) > 1:
            self.start_download(found, q)
            return

        self.sources = SourcesState(
            open=True,
            item=item,
            all_sources=found,
            queue=q,
            statuses=statuses,
            show_diag=(settings.getString("tui.advanced_mode") == "true"),
        )

    def get_source_counts(self) -> tuple[int, int, int]:
        """Return ``(total, torrents, web)`` across all scraped sources."""
        all_s = self.sources.all_sources
        tor = sum(1 for s in all_s if is_torrent_source(s))
        return len(all_s), tor, len(all_s) - tor

    def get_filtered_sources(self) -> list[Any]:
        st = self.sources
        out = []
        for s in st.all_sources:
            is_torrent = is_torrent_source(s)
            if st.type_filter == "torrents" and not is_torrent:
                continue
            if st.type_filter == "web" and is_torrent:
                continue

            qual = s.meta.get("quality", "SD").lower()
            if st.quality_filter == "1080p+" and qual not in ("1080p", "1080", "1080i", "1440p", "2k", "4k", "2160p", "8k", "fhd", "uhd"):
                continue
            if st.quality_filter == "720p+" and qual not in ("720p", "720", "hd", "1080p", "1080", "1080i", "1440p", "2k", "4k", "2160p", "8k", "fhd", "uhd"):
                continue

            lang = s.meta.get("language", "en").lower()
            if st.lang_filter == "pl" and lang != "pl":
                continue
            if st.lang_filter == "en" and lang != "en":
                continue
            out.append(s)

        if st.sort_mode == "seeds":
            def _seeds(src):
                seeds = src.meta.get("seeds")
                if seeds is not None:
                    try:
                        return int(seeds)
                    except (ValueError, TypeError):
                        pass
                info = src.meta.get("info", "")
                m = re.search(r"(\d+)", info)
                return int(m.group(1)) if m else 0

            out.sort(key=_seeds, reverse=True)
        elif st.sort_mode == "size":
            def _size(src):
                info = src.meta.get("info", "")
                m = re.search(r"([\d.]+)\s*(TB|GB|MB|KB)", info, re.IGNORECASE)
                if not m:
                    return 0
                val = float(m.group(1))
                mult = {"KB": 1024, "MB": 1024**2, "GB": 1024**3, "TB": 1024**4}[m.group(2).upper()]
                return int(val * mult)

            out.sort(key=_size, reverse=True)
        else:
            out.sort(key=rate_source, reverse=True)

        return out

    # ------------------------------------------------------------------
    # Streaming (MPV + qBittorrent)
    # ------------------------------------------------------------------

    def start_stream(self, source: Any) -> None:
        self.sources.open = False
        self.stream = StreamState(open=True, source=source, status_text=tr("stream_resolving_init"), progress=0.05)

        def _worker():
            try:
                from tui.external_tools import find_tool

                if not find_tool("mpv"):
                    self.post(lambda: self._end_stream_err(tr("stream_no_mpv")))
                    return

                from lib.ff.sources import sources

                prov = getattr(source, "provider", "unknown")
                host = getattr(source, "hosting", "unknown")
                raw_url = str(getattr(source, "url", "") or "")
                self._log(f"[Stream] Resolving source: provider={prov} hosting={host} url={raw_url[:180]}")

                self.post(lambda: setattr(self.stream, "status_text", tr("stream_resolving")))
                sf = sources()
                sf.getConstants(ffitem=source.ffitem)
                resolved = sf.resolve_source(source)
                if self.stream.cancelled:
                    self._log(f"[Stream] Cancelled during resolve ({prov})")
                    return

                if not resolved:
                    reason = getattr(sf, "last_resolve_error", "") or "empty URL returned"
                    self._log(f"[Stream ERROR] Resolve failed ({prov}/{host}): {reason}")
                    err_txt = tr("stream_error", error=reason) if getattr(sf, "last_resolve_error", "") else tr("stream_resolve_failed")
                    self.post(lambda msg=err_txt: self._end_stream_err(msg))
                    return

                safe_res = str(resolved).split("|", 1)[0]
                self._log(f"[Stream] Resolved ({prov}/{host}): {safe_res[:200]}")

                if isinstance(resolved, str) and resolved.startswith("magnet:"):
                    resolved = self._prepare_magnet_stream(resolved)
                    if not resolved or self.stream.cancelled:
                        return

                if not resolved:
                    self._log(f"[Stream ERROR] Empty playback target after preparation ({prov}/{host})")
                    self.post(lambda: self._end_stream_err(tr("stream_resolve_failed")))
                    return

                ffitem = source.ffitem
                if ffitem.ref.is_episode:
                    media_title = f"{ffitem.vtag.getTvShowTitle() or ffitem.title} - S{ffitem.season:02d}E{ffitem.episode:02d}"
                else:
                    media_title = f"{ffitem.title} ({ffitem.year})"

                prog_data = load_local_progress()
                start_sec = prog_data.get(str(ffitem.ref), {}).get("seconds", 0)
                cmd = play_in_mpv(resolved, media_title, start_time=start_sec)
                if not cmd:
                    self._log(f"[Stream ERROR] play_in_mpv failed to build command for {prov}/{host}")
                    self.post(lambda: self._end_stream_err(tr("stream_resolve_failed")))
                    return

                self._log(f"[Stream] Launching mpv ({prov}/{host}) -> {safe_res[:160]}")
                self.post(lambda: (setattr(self.stream, "status_text", tr("playing_in_mpv")), setattr(self.stream, "progress", 1.0), setattr(self.stream, "playing_in_mpv", True)))
                self._run_mpv_monitored(cmd, ffitem, source_label=f"{prov}/{host}")
            except Exception as exc:
                self._log(f"[Stream ERROR] Unhandled exception: {exc}\n{traceback.format_exc().rstrip()}")
                self.post(lambda e=exc: self._end_stream_err(tr("stream_error", error=e)))

        Thread(target=_worker, daemon=True, name="GuiStream").start()

    def _prepare_magnet_stream(self, resolved: str) -> Optional[str]:
        parsed = urllib.parse.urlparse(resolved)
        params = urllib.parse.parse_qs(parsed.query)
        file_idx = int(params.get("file_idx", [0])[0])
        engine = settings.getString("torrent.engine") or "qbittorrent"

        if engine == "webtorrent":
            self.post(lambda: setattr(self.stream, "status_text", tr("stream_webtorrent")))
            cmd = ["npx", "-y", "webtorrent-cli", resolved, "-s", str(file_idx), "--mpv"]
            try:
                subprocess.run(cmd)
            except Exception as exc:
                self.post(lambda e=exc: self._end_stream_err(tr("stream_webtorrent_err", error=e)))
            else:
                self.post(lambda: setattr(self.stream, "open", False))
            return None

        self.post(lambda: setattr(self.stream, "status_text", tr("stream_qb_connecting")))
        from tui.qbittorrent import ensure_qbittorrent_client

        client = ensure_qbittorrent_client(
            settings.getString("qbittorrent.url") or "http://localhost:8080",
            settings.getString("qbittorrent.username"),
            settings.getString("qbittorrent.password"),
            download_dir=settings.getString("movie.download.path"),
        )
        if not client.login():
            err = getattr(client, "last_error", None)
            msg = tr("stream_qb_banned") if err == "IP_BANNED" else (tr("stream_qb_auth") if err == "WRONG_CREDENTIALS" else tr("stream_qb_conn_err"))
            self.post(lambda: self._end_stream_err(msg))
            return None
        if self.stream.cancelled:
            return None

        self.post(lambda: setattr(self.stream, "status_text", tr("stream_qb_adding")))
        info_hash = client.add_torrent(resolved)
        if not info_hash:
            self.post(lambda: self._end_stream_err(tr("stream_qb_add_err")))
            return None

        metadata_ok = False
        for _ in range(45):
            if self.stream.cancelled:
                client.delete_torrent(info_hash, delete_files=True)
                return None
            info = client.get_torrent_info(info_hash)
            if info and info.get("size", 0) > 0 and client.get_torrent_files(info_hash):
                metadata_ok = True
                break
            seeds = info.get("num_seeds", 0) if info else 0
            self.post(lambda s=seeds: setattr(self.stream, "status_text", tr("stream_qb_meta", seeds=s)))
            time.sleep(1)

        if not metadata_ok:
            client.delete_torrent(info_hash, delete_files=True)
            self.post(lambda: self._end_stream_err(tr("stream_qb_meta_err")))
            return None

        client.apply_seeding_limits(info_hash)
        client.set_file_priorities(info_hash, file_idx)
        files = client.get_torrent_files(info_hash)
        target_file = files[file_idx]
        file_name = target_file["name"]
        file_size = target_file["size"]

        try:
            thresh_pct = max(0.0, float(settings.getString("torrent.buffering_threshold") or "5.0"))
        except ValueError:
            thresh_pct = 5.0
        thresh_ratio = thresh_pct / 100.0

        while True:
            if self.stream.cancelled:
                client.delete_torrent(info_hash, delete_files=True)
                return None
            info = client.get_torrent_info(info_hash)
            files = client.get_torrent_files(info_hash)
            if info and files and file_idx < len(files):
                prog = files[file_idx].get("progress", 0.0)
                downloaded = int(prog * file_size)
                seeds = info.get("num_seeds", 0)
                speed = info.get("dlspeed", 0) / (1024 * 1024)
                pct = int(prog * 100)
                self.post(
                    lambda p=prog, pc=pct, sd=seeds, sp=speed: (
                        setattr(self.stream, "progress", max(0.05, min(1.0, p / max(thresh_ratio, 0.01)))),
                        setattr(self.stream, "status_text", tr("stream_qb_buffering", pct=pc, seeds=sd, speed=sp)),
                    )
                )
                if prog >= thresh_ratio or downloaded >= 5 * 1024 * 1024:
                    return os.path.join(info["save_path"], file_name)
            time.sleep(1)

    def _run_mpv_monitored(self, cmd: list[str], ffitem: Any, source_label: str = "") -> None:
        is_win = os.name == "nt"
        sock_path = rf"\\.\pipe\fanfilm_mpv_{os.getpid()}" if is_win else os.path.join(tempfile.gettempdir(), f"fanfilm_mpv_{os.getpid()}")
        if not is_win and os.path.exists(sock_path):
            try:
                os.unlink(sock_path)
            except Exception:
                pass
        run_cmd = list(cmd) + [f"--input-ipc-server={sock_path}"]
        playback = {"percent": 0.0, "time": 0.0, "duration": 0.0}
        stop_flag = {"stop": False}

        def _read_prop(prop: str) -> Optional[float]:
            payload = json.dumps({"command": ["get_property", prop]}).encode("utf-8") + b"\n"
            if is_win:
                with open(sock_path, "r+b", buffering=0) as pipe:
                    pipe.write(payload)
                    raw = pipe.readline()
            else:
                with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
                    s.settimeout(1.0)
                    s.connect(sock_path)
                    s.sendall(payload)
                    raw = s.recv(4096)
            for line in raw.decode("utf-8", errors="ignore").split("\n"):
                if line.strip():
                    data = json.loads(line)
                    if "data" in data and isinstance(data["data"], (int, float)):
                        return float(data["data"])
            return None

        def _monitor():
            time.sleep(2)
            while not stop_flag["stop"]:
                if not is_win and not os.path.exists(sock_path):
                    time.sleep(1)
                    continue
                try:
                    pos = _read_prop("time-pos")
                    dur = _read_prop("duration")
                    if pos is not None:
                        playback["time"] = pos
                    if dur is not None:
                        playback["duration"] = dur
                    if playback["time"] > 0 and playback["duration"] > 0:
                        playback["percent"] = (playback["time"] / playback["duration"]) * 100.0
                        if self.discord_rpc:
                            now = time.time()
                            start_ts = now - playback["time"]
                            end_ts = start_ts + playback["duration"]
                            self._push_watching_rpc(ffitem, start_ts, end_ts)
                except Exception:
                    pass
                time.sleep(2)

        self._push_watching_rpc(ffitem, None, None)
        mon = Thread(target=_monitor, daemon=True)
        mon.start()
        rc = 0
        mpv_tail: list[str] = []
        try:
            rc, mpv_tail = run_mpv_logged(run_cmd, source_label=source_label)
        finally:
            stop_flag["stop"] = True
            if not is_win and os.path.exists(sock_path):
                try:
                    os.unlink(sock_path)
                except Exception:
                    pass
            self._set_rpc(tr("rpc_browsing"), tr("rpc_home"))

        sec = playback["time"]
        pct = playback["percent"]
        if rc != 0 and not self.stream.cancelled and sec <= 1.0:
            err_lines = [ln for ln in mpv_tail if any(w in ln.lower() for w in ("error", "fail", "403", "404", "forbidden", "unable", "cannot", "invalid"))]
            detail = (err_lines[-1] if err_lines else (mpv_tail[-1] if mpv_tail else "unknown error"))[:140]
            self.post(lambda c=rc, d=detail: self._end_stream_err(tr("stream_mpv_failed", code=c, detail=d)))
            return
        if sec > 10:
            itype = "movie" if ffitem.ref.is_movie else ("episode" if ffitem.ref.is_episode else "show")
            save_local_progress(str(ffitem.ref), sec, pct, ffitem.title, ffitem.year, itype)

        next_item = None
        if ffitem.ref.is_episode and pct >= 75.0:
            try:
                from lib.defs import MediaRef
                from lib.ff.info import ffinfo

                next_item = ffinfo.get_item(MediaRef.tvshow(ffitem.ref.ffid, ffitem.season, ffitem.episode + 1))
            except Exception:
                next_item = None

        def _done():
            self.stream.open = False
            self.refresh_last_watched()
            if next_item:
                show_title = next_item.vtag.getTvShowTitle() or next_item.title
                self.confirm = ConfirmModalState(
                    open=True,
                    title=tr("next_ep_title"),
                    message=tr("stream_next_episode", title=show_title, season=next_item.season, episode=next_item.episode),
                    on_confirm=lambda ni=next_item: self.start_scraping(ni, [ni]),
                )

        self.post(_done)

    def _push_watching_rpc(self, ffitem: Any, start_ts: Optional[float], end_ts: Optional[float]) -> None:
        if not self.discord_rpc:
            return
        if ffitem.ref.is_episode:
            state_val = f"{ffitem.title} - S{ffitem.season:02d}E{ffitem.episode:02d}"
            details_val = ffitem.vtag.getTvShowTitle() or ffitem.title
        else:
            state_val = tr("rpc_watching")
            details_val = ffitem.title
        poster = ffitem.getArt("poster") if hasattr(ffitem, "getArt") else None
        self.discord_rpc.set_status(state_val, details_val, is_watching=True, start_time=start_ts, end_time=end_ts, poster_url=poster)

    def _log(self, msg: str) -> None:
        append_app_log(msg)
        if self.logs.open:
            self.post(lambda: self.refresh_logs(scroll_bottom=self.logs.auto_scroll))

    def _end_stream_err(self, msg: str) -> None:
        self._log(f"[Stream ERROR] {msg}")
        self.stream.open = False
        self.notify(msg, severity="error", duration=5.0)

    def cancel_stream(self) -> None:
        self.stream.cancelled = True
        self.stream.open = False

    # ------------------------------------------------------------------
    # Downloading
    # ------------------------------------------------------------------

    def start_download(self, candidates: list[Any], queue_items: list[Any]) -> None:
        self.sources.open = False
        total = len(queue_items)
        self.dl_modal = DownloadModalState(
            open=True,
            sources_list=list(candidates),
            queue=list(queue_items),
            current_idx=0,
            total_queue=max(1, total),
            active=True,
        )

        ffitem0 = candidates[0].ffitem
        dname = (
            f"{ffitem0.vtag.getTvShowTitle() or ffitem0.title} S{ffitem0.season:02d}E{ffitem0.episode:02d}"
            if ffitem0.ref.is_episode
            else ffitem0.title
        )
        dl_tracker.filename = f"{dname} ({tr('dl_resolving')})"
        dl_tracker.percent = 5
        dl_tracker.state = "starting"
        dl_tracker.speed = "0"

        def _worker():
            try:
                from lib.ff.downloader import download, probe_media_streams
                from lib.ff.sources import sources

                lang_pref = settings.getString("providers.lang")
                resolved = None
                chosen = None
                fallback_res = None
                fallback_src = None

                for src in candidates:
                    fi = src.ffitem
                    base = f"{fi.vtag.getTvShowTitle() or fi.title} S{fi.season:02d}E{fi.episode:02d}" if fi.ref.is_episode else fi.title
                    dl_tracker.filename = f"{base} ({tr('dl_resolving_prov', provider=src.provider)})"

                    sf = sources()
                    sf.getConstants(ffitem=fi)
                    res_url = sf.resolve_source(src)
                    if not res_url:
                        continue
                    if fallback_res is None:
                        fallback_res, fallback_src = res_url, src

                    url_only = res_url.split("|")[0] if isinstance(res_url, str) else res_url[0].split("|")[0]
                    if lang_pref == "Polish" and not url_only.startswith("magnet:"):
                        headers = None
                        if isinstance(res_url, str) and "|" in res_url:
                            try:
                                headers = dict(urllib.parse.parse_qsl(res_url.rsplit("|", 1)[1]))
                            except Exception:
                                pass
                        streams = probe_media_streams(url_only, headers)
                        if streams:
                            has_pl = any(
                                (s.get("tags", {}).get("language", "").lower() in ("pol", "pl", "polski", "pl_pl"))
                                or any(w in s.get("tags", {}).get("title", "").lower() for w in ("pl", "lektor", "dubbing", "napisy", "polski", "polish"))
                                for s in streams
                                if s.get("codec_type") in ("audio", "subtitle", "subtitles")
                            )
                            if not has_pl:
                                continue

                    resolved, chosen = res_url, src
                    break

                if not resolved and fallback_res:
                    resolved, chosen = fallback_res, fallback_src

                if resolved and chosen:
                    fi = chosen.ffitem
                    yr = fi.year
                    if fi.ref.is_episode:
                        if fi.show_item and fi.show_item.vtag.getYear():
                            yr = int(fi.show_item.vtag.getYear())
                        fn = f"{fi.vtag.getTvShowTitle() or fi.title}.S{fi.season:02d}E{fi.episode:02d}"
                    else:
                        fn = fi.title
                    info_content = chosen.get("info", "").strip()
                    audio_t = next((t for t in ("Lektor", "Dubbing", "Napisy") if t in info_content), "")
                    downinfo = f"{audio_t} | {chosen.get('language', '').upper()} | {chosen.get('quality', '')} | {chosen.get('info2', '')}"
                    download(fn, yr, fi.getArt("poster"), downinfo, resolved)
            except Exception as exc:
                self._log(f"[Download ERROR] {exc}\n{traceback.format_exc().rstrip()}")

            def _next():
                self.dl_modal.active = False
                rem = self.dl_modal.queue[1:]
                if rem:
                    self.start_scraping(rem[0], rem)
                else:
                    self.dl_modal.open = False
                    self.notify(tr("downloads_title"), severity="success")

            self.post(_next)

        Thread(target=_worker, daemon=True, name="GuiDownload").start()

    # ------------------------------------------------------------------
    # Logs Viewer
    # ------------------------------------------------------------------

    def _resolve_log_path(self) -> str:
        env_p = os.environ.get("FF_LOG_PATH", "").strip()
        if env_p:
            return env_p
        try:
            from tui.environment import log_path

            return str(log_path)
        except Exception:
            return ""

    def open_logs(self) -> None:
        self.logs.open = True
        self.logs.verbose_fflog = settings.getString("dev.fflog") == "true"
        self.refresh_logs(scroll_bottom=True)

    def refresh_logs(self, scroll_bottom: bool = False) -> None:
        path = self._resolve_log_path()
        self.logs.log_path = path
        self.logs.last_refresh = time.time()
        prev_count = len(self.logs.lines)
        lines: list[str] = []
        if path and os.path.isfile(path):
            try:
                with open(path, "r", encoding="utf-8", errors="replace") as fh:
                    lines = [ln.rstrip("\r\n") for ln in deque(fh, maxlen=800)]
            except Exception as exc:
                lines = [f"[Error reading log file: {exc}]"]
        self.logs.lines = lines
        if scroll_bottom or (self.logs.auto_scroll and len(lines) != prev_count):
            self.logs.scroll_to_bottom = True

    def get_filtered_logs(self) -> list[str]:
        out = self.logs.lines
        if self.logs.only_errors:
            err_toks = ("error", "warn", "traceback", "exception", "failed", "błąd", "<3>", "<4>")
            out = [ln for ln in out if any(tok in ln.lower() for tok in err_toks)]
        q = self.logs.filter_text.strip().lower()
        if q:
            out = [ln for ln in out if q in ln.lower()]
        return out

    def toggle_verbose_logs(self) -> None:
        new_val = not self.logs.verbose_fflog
        self.logs.verbose_fflog = new_val
        settings.set("dev.fflog", "true" if new_val else "false")
        try:
            from lib.ff.log_utils import options as fflog_options

            fflog_options.show_fflog = new_val
        except Exception:
            pass

    def clear_logs(self) -> None:
        path = self.logs.log_path or self._resolve_log_path()
        if path and os.path.exists(path):
            try:
                with open(path, "w", encoding="utf-8"):
                    pass
            except Exception as exc:
                self.notify(str(exc), severity="error")
                return
        self.logs.lines = []
        self.logs.last_refresh = time.time()
        self.notify(tr("logs_cleared"), severity="info")

    # ------------------------------------------------------------------
    # Settings
    # ------------------------------------------------------------------

    def open_settings(self) -> None:
        s = self.settings_draft
        s.open = True
        s.ui_lang = get_ui_lang()
        s.providers_lang = settings.getString("providers.lang") or "Polish+English"
        tval = settings.getString("tui.theme")
        s.theme = tval if tval in ("fanfilm-purple", "fanfilm-gold", "fanfilm-crimson") else "fanfilm-purple"
        s.advanced_mode = settings.getString("tui.advanced_mode") == "true"
        s.anime_title_lang = settings.getString("tui.anime_title_lang") or "romaji"
        s.discord_enabled = settings.getString("tui.discord_rpc_enabled") != "false"
        s.discord_client_id = settings.getString("tui.discord_client_id") or "1517667151920496821"
        s.rpc_menu = settings.getString("tui.discord_show_menu") != "false"
        s.rpc_scraping = settings.getString("tui.discord_show_scraping") != "false"
        s.rpc_watching = settings.getString("tui.discord_show_watching") != "false"
        s.rpc_time = settings.getString("tui.discord_show_time") != "false"
        s.rpc_images = settings.getString("tui.discord_show_images") != "false"
        s.movie_path = settings.getString("movie.download.path") or ""
        s.tv_path = settings.getString("tv.download.path") or ""
        s.torrentio_enabled = settings.getString("torrentio.enabled") != "false"
        s.torrent_engine = settings.getString("torrent.engine") or "qbittorrent"
        s.torrentio_url = settings.getString("torrentio.base_url") or "https://torrentio.strem.fun"
        s.qb_url = settings.getString("qbittorrent.url") or "http://localhost:8080"
        s.qb_user = settings.getString("qbittorrent.username") or "admin"
        s.qb_pass = settings.getString("qbittorrent.password") or ""
        s.buf_threshold = settings.getString("torrent.buffering_threshold") or "5.0"
        s.seeding_limits = settings.getString("torrent.seeding_limits_enabled") == "true"
        s.ratio_limit = settings.getString("torrent.ratio_limit") or "1.0"
        s.time_limit = settings.getString("torrent.seeding_time_limit") or "168"
        s.seed_action = settings.getString("torrent.action_on_limit") or "stop"
        s.update_check = settings.getString("tui.update_check_enabled") != "false"

    def save_settings(self) -> None:
        s = self.settings_draft
        old_lang = get_ui_lang()
        settings.set("tui.ui_lang", s.ui_lang)
        apply_locale_from_ui_lang(s.ui_lang)
        settings.set("providers.lang", s.providers_lang)
        settings.set("tui.theme", s.theme)
        self.theme_name = s.theme
        settings.set("tui.advanced_mode", "true" if s.advanced_mode else "false")
        settings.set("tui.anime_title_lang", s.anime_title_lang)

        settings.set("tui.discord_rpc_enabled", "true" if s.discord_enabled else "false")
        settings.set("tui.discord_client_id", s.discord_client_id.strip() or "1517667151920496821")
        settings.set("tui.discord_show_menu", "true" if s.rpc_menu else "false")
        settings.set("tui.discord_show_scraping", "true" if s.rpc_scraping else "false")
        settings.set("tui.discord_show_watching", "true" if s.rpc_watching else "false")
        settings.set("tui.discord_show_time", "true" if s.rpc_time else "false")
        settings.set("tui.discord_show_images", "true" if s.rpc_images else "false")
        if self.discord_rpc:
            self.discord_rpc.update_config(s.discord_enabled, settings.getString("tui.discord_client_id"))

        if s.movie_path.strip():
            settings.set("movie.download.path", s.movie_path.strip())
        if s.tv_path.strip():
            settings.set("tv.download.path", s.tv_path.strip())
        settings.set("torrentio.enabled", "true" if s.torrentio_enabled else "false")
        settings.set("torrent.engine", s.torrent_engine)
        settings.set("torrentio.base_url", s.torrentio_url.strip() or "https://torrentio.strem.fun")
        settings.set("qbittorrent.url", s.qb_url.strip() or "http://localhost:8080")
        settings.set("qbittorrent.username", s.qb_user.strip() or "admin")
        settings.set("qbittorrent.password", s.qb_pass)
        settings.set("torrent.buffering_threshold", s.buf_threshold.strip() or "5.0")
        settings.set("torrent.seeding_limits_enabled", "true" if s.seeding_limits else "false")
        settings.set("torrent.ratio_limit", s.ratio_limit.strip() or "1.0")
        settings.set("torrent.seeding_time_limit", s.time_limit.strip() or "168")
        settings.set("torrent.action_on_limit", s.seed_action)
        settings.set("tui.update_check_enabled", "true" if s.update_check else "false")

        self.setup_settings()
        s.open = False
        self.notify(tr("settings_saved"), severity="success")

        if s.ui_lang != old_lang:
            self.load_genre_map()
            if self.section in ("menu-trending", "menu-popular", "menu-top-rated", "menu-genres", "menu-seasonal", "menu-progress"):
                self.select_section(self.section)
