# FanFilm TUI (Windows-Ready)

A terminal browser for movies, TV shows, and anime built with **Textual** around FanFilm scrapers and ResolveURL. Streams in **mpv** and downloads with **ffmpeg** — no Kodi required.

## Quick Install (Windows)

Run in PowerShell:

```powershell
irm https://raw.githubusercontent.com/steadyuser/fanfilm-tui-win/master/install.ps1 | iex
```

This single script installs `uv`, Python 3.12+, `mpv`, `ffmpeg`/`ffprobe`, `yt-dlp`, and `qBittorrent` (preinstalled & auto-started headless with no GUI), sets up `.venv`, adds `fanfilm-tui` to `PATH`, and creates a Start Menu shortcut.

<details>
<summary>Installer options &amp; local install</summary>

```powershell
git clone https://github.com/steadyuser/fanfilm-tui-win.git
cd fanfilm-tui-win
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

Flags: `-SkipQBittorrent`, `-InstallDir <path>`, `-Branch <name>`, `-NoShortcut`, `-SkipCheck`.

</details>

Then launch from any terminal:

```powershell
fanfilm-tui --check
fanfilm-tui
```

---

## Differences from the Originals

### vs Original Kodi Addon (`fanfilm-pl/repository.fanfilm`)
- **No Kodi required** — runs standalone via compatibility shims (`FF_FAKE=1`, `lib/fake/`, `FakeServiceClient`).
- **Textual TUI** — keyboard navigation, sidebar or command palette (`Ctrl+P`), 10 themes, and terminal poster rendering (`SIXEL`, `Kitty`, `Halfcell`, `ASCII`).
- **External `mpv` playback** — passes HTTP headers, subtitles, audio/sub language prefs, and syncs resume progress to local SQLite (`tui_playback.db`).
- **Anime mode** — AniList seasonal browsing, Romaji/English titles, `anyascii` transliteration, and SeaDex release priority.
- **Extras** — Discord Rich Presence, local download manager (`ffmpeg`/`ffprobe`), qBittorrent WebUI / WebTorrent CLI torrent streaming, and a loopback HTTP bridge (`127.0.0.1:8663`) for Tampermonkey Cloudflare cookies.

### vs `4zjata/fanfilm-tui`
- **One-file Windows installer** ([`install.ps1`](install.ps1)) preinstalling `uv`, Python 3.12+, `mpv`, `ffmpeg`/`ffprobe`, and `qBittorrent`, plus `PATH` and Start Menu setup.
- **Headless qBittorrent (no GUI)** — auto-launches an isolated `qBittorrent` instance on a hidden Windows desktop (or `qbittorrent-nox`/offscreen on POSIX) with WebUI preconfigured and stops it on exit.
- **Update notification** — non-blocking English banner on startup (`Install Update` / `Close`) to pull/upgrade to the latest version.
- **Packaged & build-ready** — added `pyproject.toml`, `uv.lock`, `MANIFEST.in`, wheel-safe resource paths, isolated profile handling (`--profile` / `%LOCALAPPDATA%\fanfilm`), and the `fanfilm-tui` CLI (`--version`, `--check`, `--profile`).
- **Windows runtime fixes** — named pipe IPC (`\\.\pipe\fanfilm_mpv_<pid>`) for live `mpv` progress tracking and automatic detection of WinGet/Scoop/`Program Files` binaries.

---

## Build & Run from Source

Requires **Python 3.12+**, **[uv](https://docs.astral.sh/uv/)**, `mpv`, and `ffmpeg` (`ffprobe`). Optional: `qBittorrent` (WebUI) or `Node.js` (`npx webtorrent-cli`) for torrents.

### Run from source
```bash
git clone https://github.com/steadyuser/fanfilm-tui-win.git
cd fanfilm-tui-win
uv sync --frozen
uv run --frozen fanfilm-tui --check
uv run --frozen fanfilm-tui
```
*(Linux/macOS also supports `./run_tui.sh`.)*

### Build wheel & sdist
```bash
uv build
```
Outputs `dist/fanfilm_tui-0.2.0-py3-none-any.whl` and `dist/fanfilm_tui-0.2.0.tar.gz`:

```bash
python -m pip install dist/fanfilm_tui-0.2.0-py3-none-any.whl
fanfilm-tui --version
fanfilm-tui --check
```

### Lint
```bash
uv sync --frozen --extra dev
ruff check tui fanfilm_tui.py
```

---

## Controls

| Key | Action |
| --- | --- |
| `Ctrl+P` | Command palette (when enabled in Settings) |
| `Enter` | Select title / play source in `mpv` |
| `d` | Download source (or delete from *In Progress* on Home) |
| `f` / `s` / `a` | Filter Movies / Shows / All (Home) |
| `a` / `w` / `t` | Show All / Web / Torrent sources |
| `q` / `l` / `o` | Cycle Quality / Language / Sort (Sources) |
| `[` / `]` and `{` / `}` | Resize sidebar / description pane |
| `r` | Refresh Downloads list |
| `Esc` / `q` | Back / Quit |

---

## Profile & Cloudflare Pairing

- **Profile**: override with `--profile DIR` or `FF_PROFILE_DIR` (defaults to existing repo/Kodi settings, else `%LOCALAPPDATA%\fanfilm` on Windows or `~/.local/share/fanfilm` on Linux/macOS). Stores `settings.xml`, `tui_playback.db`, and `fanfilm_tui.log`.
- **Cloudflare bypass**: open `http://127.0.0.1:8663/` while the app is running to install the Tampermonkey userscript — see [docs/cloudflare_bypass_guide.md](docs/cloudflare_bypass_guide.md).
