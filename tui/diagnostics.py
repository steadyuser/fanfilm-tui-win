"""Offline installation and environment checks."""

import xml.etree.ElementTree as ET


def check_installation() -> dict:
    from tui import __version__
    from tui.environment import ADDON_DIR, PROFILE_DIR
    from tui.external_tools import find_tool
    from lib.defs import MediaRef, VideoIds
    from lib.fake.xbmcaddon import Addon
    from lib.ff.item import FFItem
    from lib.sources import scan_source_modules
    import resolveurl

    failures: list[str] = []
    item = FFItem(MediaRef("movie", VideoIds.ffid_from_tmdb_id(603)))
    item.title = "The Matrix"
    providers = scan_source_modules(ffitem=item)
    resolvers = resolveurl.relevant_resolvers()

    if not providers:
        failures.append("No providers loaded")
    if not resolvers:
        failures.append("No resolvers loaded")

    for rel_path in (
        "addon.xml",
        "resources/settings.xml",
        "fanart.jpg",
        "web/index.html",
        "web/mod/fanfilm.user.js",
    ):
        if not (ADDON_DIR / rel_path).is_file():
            failures.append(f"Missing resource: {rel_path}")

    resolveurl_addon = Addon("script.module.resolveurl")
    if not (resolveurl_addon.path / "resources" / "settings.xml").is_file():
        failures.append("Missing ResolveURL defaults: resources/settings.xml")

    addon_version = ET.parse(ADDON_DIR / "addon.xml").getroot().get("version")

    return {
        "ok": not failures,
        "version": __version__,
        "fanfilm_addon_version": addon_version,
        "providers": len(providers),
        "resolvers": len(resolvers),
        "profile": str(PROFILE_DIR),
        "tools": {
            name: bool(find_tool(name))
            for name in ("mpv", "ffmpeg", "ffprobe", "yt-dlp", "qbittorrent")
        },
        "errors": failures,
    }
