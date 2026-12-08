"""Helpers for locating external media tools across platforms."""

import os
import shutil
from pathlib import Path


def find_tool(name: str) -> str | None:
    """Locate an executable on PATH or in standard Windows tool directories."""
    found = shutil.which(name)
    if found:
        return found

    if os.name != "nt":
        return None

    executables = [f"{name}.exe", f"{name}.com"] if name == "mpv" else [f"{name}.exe"]
    roots: list[Path] = []
    local_app_data = os.environ.get("LOCALAPPDATA")
    user_profile = os.environ.get("USERPROFILE")
    if local_app_data:
        roots.extend([
            Path(local_app_data) / "Microsoft" / "WinGet" / "Links",
            Path(local_app_data) / "Microsoft" / "WinGet" / "Packages",
            Path(local_app_data) / "Programs" / name,
        ])
    if user_profile:
        roots.extend([
            Path(user_profile) / ".local" / "bin",
            Path(user_profile) / "scoop" / "shims",
        ])
    roots.extend([
        Path("C:/Tools/mpv"),
        Path("C:/Program Files/mpv"),
        Path("C:/Program Files/MPV.NET"),
        Path("C:/Program Files/qBittorrent"),
        Path("C:/Program Files (x86)/qBittorrent"),
    ])

    for root in roots:
        if not root.is_dir():
            continue
        for executable in executables:
            direct = root / executable
            if direct.is_file():
                return str(direct)
        for executable in executables:
            for candidate in root.rglob(executable):
                if candidate.is_file():
                    return str(candidate)
    return None
