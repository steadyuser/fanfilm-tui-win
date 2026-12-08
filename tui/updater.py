"""Self-update checker and installer for FanFilm TUI."""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

import requests

from tui import __version__
from tui.environment import REPO_ROOT
from tui.external_tools import find_tool

REPO_GIT_URL = "https://github.com/steadyuser/fanfilm-tui-win.git"
REPO_BRANCH = "master"
RAW_PYPROJECT_URL = "https://raw.githubusercontent.com/steadyuser/fanfilm-tui-win/master/pyproject.toml"
ARCHIVE_ZIP_URL = "https://github.com/steadyuser/fanfilm-tui-win/archive/refs/heads/master.zip"


@dataclass
class UpdateInfo:
    method: str  # "git" | "zip" | "pip"
    label: str
    local_version: str
    remote_version: str | None = None
    behind_count: int = 0
    remote_sha: str = ""


def _parse_version(version_str: str) -> tuple[int, ...]:
    nums = [int(part) for part in re.findall(r"\d+", version_str)]
    return tuple(nums) if nums else (0,)


def _extract_version_from_pyproject(text: str) -> str | None:
    match = re.search(r'(?m)^\s*version\s*=\s*["\']([^"\']+)["\']', text)
    return match.group(1).strip() if match else None


def _run_cmd(cmd: list[str], cwd: Path | None = None, timeout: float = 60.0) -> subprocess.CompletedProcess:
    kwargs: dict = {
        "cwd": str(cwd) if cwd else None,
        "capture_output": True,
        "text": True,
        "timeout": timeout,
    }
    if os.name == "nt":
        kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
    return subprocess.run(cmd, **kwargs)


def _is_git_checkout() -> bool:
    return (REPO_ROOT / ".git").is_dir() and bool(find_tool("git"))


def check_for_updates(timeout: float = 5.0) -> UpdateInfo | None:
    """Return UpdateInfo when a newer version is available on GitHub, else None."""
    if os.environ.get("FF_NO_UPDATE_CHECK") == "1":
        return None

    if _is_git_checkout():
        git = find_tool("git")
        try:
            fetch = _run_cmd([git, "-C", str(REPO_ROOT), "fetch", "--quiet", "origin", REPO_BRANCH], timeout=timeout)
            if fetch.returncode == 0:
                behind_res = _run_cmd(
                    [git, "-C", str(REPO_ROOT), "rev-list", "--count", "HEAD..FETCH_HEAD"],
                    timeout=timeout,
                )
                behind = int((behind_res.stdout or "0").strip() or "0")
                if behind <= 0:
                    return None
                sha_res = _run_cmd(
                    [git, "-C", str(REPO_ROOT), "rev-parse", "--short", "FETCH_HEAD"],
                    timeout=timeout,
                )
                remote_sha = (sha_res.stdout or "").strip()
                pyproj_res = _run_cmd(
                    [git, "-C", str(REPO_ROOT), "show", "FETCH_HEAD:pyproject.toml"],
                    timeout=timeout,
                )
                remote_ver = _extract_version_from_pyproject(pyproj_res.stdout or "") if pyproj_res.returncode == 0 else None
                if remote_ver and _parse_version(remote_ver) > _parse_version(__version__):
                    label = f"v{remote_ver} ({remote_sha})" if remote_sha else f"v{remote_ver}"
                else:
                    noun = "commit" if behind == 1 else "commits"
                    label = f"{behind} new {noun} ({remote_sha})" if remote_sha else f"{behind} new {noun}"
                return UpdateInfo(
                    method="git",
                    label=label,
                    local_version=__version__,
                    remote_version=remote_ver,
                    behind_count=behind,
                    remote_sha=remote_sha,
                )
        except Exception:
            pass

    try:
        resp = requests.get(RAW_PYPROJECT_URL, timeout=timeout)
        if resp.status_code != 200:
            return None
        remote_ver = _extract_version_from_pyproject(resp.text)
        if not remote_ver:
            return None
        if _parse_version(remote_ver) > _parse_version(__version__):
            method = "zip" if (REPO_ROOT / "pyproject.toml").is_file() else "pip"
            return UpdateInfo(
                method=method,
                label=f"v{remote_ver}",
                local_version=__version__,
                remote_version=remote_ver,
            )
    except Exception:
        return None

    return None


def _sync_repo_environment() -> tuple[bool, str]:
    uv = find_tool("uv")
    if uv and (REPO_ROOT / "pyproject.toml").is_file():
        args = [uv, "sync", "--frozen"] if (REPO_ROOT / "uv.lock").is_file() else [uv, "sync"]
        res = _run_cmd(args, cwd=REPO_ROOT, timeout=300.0)
        if res.returncode != 0:
            # On Windows, fanfilm-tui.exe may be locked if launched directly; sync deps only.
            fallback = _run_cmd([*args, "--no-install-project"], cwd=REPO_ROOT, timeout=300.0)
            if fallback.returncode == 0:
                return True, "Updated dependencies via uv."
            err = (res.stderr or res.stdout or "uv sync failed").strip()
            return False, err.splitlines()[-1]
        return True, "Updated dependencies via uv."

    res = _run_cmd([sys.executable, "-m", "pip", "install", "--no-deps", "-e", str(REPO_ROOT)], cwd=REPO_ROOT, timeout=300.0)
    if res.returncode != 0:
        err = (res.stderr or res.stdout or "pip install failed").strip()
        return False, err.splitlines()[-1]
    return True, "Updated package."


def _update_zip_checkout() -> tuple[bool, str]:
    tmp_dir = Path(tempfile.mkdtemp(prefix="fanfilm-update-"))
    try:
        zip_path = tmp_dir / "update.zip"
        resp = requests.get(ARCHIVE_ZIP_URL, timeout=60)
        if resp.status_code != 200:
            return False, f"Download failed (HTTP {resp.status_code})."
        zip_path.write_bytes(resp.content)

        extract_dir = tmp_dir / "extract"
        with zipfile.ZipFile(zip_path, "r") as zf:
            zf.extractall(extract_dir)

        inner_dirs = [p for p in extract_dir.iterdir() if p.is_dir()]
        if not inner_dirs:
            return False, "Downloaded archive was empty."
        src_root = inner_dirs[0]

        skip_top = {".venv", "downloads", ".git"}
        for item in src_root.iterdir():
            if item.name in skip_top:
                continue
            dest = REPO_ROOT / item.name
            if item.is_dir():
                shutil.copytree(item, dest, dirs_exist_ok=True)
            else:
                shutil.copy2(item, dest)

        return _sync_repo_environment()
    except Exception as exc:
        return False, str(exc)
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def install_update(info: UpdateInfo | None = None) -> tuple[bool, str]:
    """Install the latest version from GitHub and return (ok, message)."""
    method = info.method if info else ("git" if _is_git_checkout() else ("zip" if (REPO_ROOT / "pyproject.toml").is_file() else "pip"))

    if method == "git":
        git = find_tool("git")
        if not git:
            return False, "git not found."
        res = _run_cmd([git, "-C", str(REPO_ROOT), "pull", "--ff-only", "origin", REPO_BRANCH], timeout=60.0)
        if res.returncode != 0:
            err = (res.stderr or res.stdout or "git pull failed").strip()
            return False, err.splitlines()[-1]
        ok, sync_msg = _sync_repo_environment()
        if not ok:
            return False, sync_msg
        return True, "Update installed! Please restart fanfilm-tui."

    if method == "zip":
        ok, msg = _update_zip_checkout()
        if not ok:
            return False, msg
        return True, "Update installed! Please restart fanfilm-tui."

    uv = find_tool("uv")
    if uv:
        res = _run_cmd([uv, "pip", "install", "--python", sys.executable, "--upgrade", ARCHIVE_ZIP_URL], timeout=300.0)
    else:
        res = _run_cmd([sys.executable, "-m", "pip", "install", "--upgrade", ARCHIVE_ZIP_URL], timeout=300.0)
    if res.returncode != 0:
        err = (res.stderr or res.stdout or "Package upgrade failed").strip()
        return False, err.splitlines()[-1]
    return True, "Update installed! Please restart fanfilm-tui."
