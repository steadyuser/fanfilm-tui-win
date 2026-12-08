# FanFilm TUI (Windows-Ready Build)

Terminalowa przeglądarka filmów, seriali i anime napisana w oparciu o **Textual**, wykorzystująca scrapery FanFilm (`plugin.video.fanfilm`) oraz `ResolveURL` (`script.module.resolveurl`). Pozwala przeglądać katalogi TMDB/AniList, wybierać źródła, strumieniować w **mpv** oraz pobierać materiały przy użyciu **ffmpeg** — bez konieczności instalowania Kodi.

---

## Co się różni od oryginału?

### 1. Różnice względem oryginalnego dodatku Kodi (`fanfilm-pl/repository.fanfilm`)

- **Brak wymagania Kodi** — całość działa samodzielnie w terminalu dzięki warstwie kompatybilności (`FF_FAKE=1`, katalog `plugin.video/plugin.video.fanfilm/lib/fake/`, `FakeServiceClient` oraz mocki `pyxbmct` i `xbmcgui.Dialog` w `tui/environment.py`).
- **Interfejs TUI w Textual** — obsługa klawiaturą z układem panelu bocznego lub paletą komend (`Ctrl+P`), dynamiczną zmianą szerokości paneli (`[`, `]`, `{`, `}`), 10 motywami kolorystycznymi oraz renderowaniem plakatów w terminalu (`auto`, `sixel`, `kitty`, `halfcell`, `ascii`).
- **Odtwarzanie przez zewnętrzny `mpv`** — zamiast wewnętrznego odtwarzacza Kodi aplikacja buduje wywołanie `mpv` z nagłówkami HTTP, napisami oraz preferencjami językowymi (`tui/helpers.py`, `tui/screens/stream.py`).
- **Lokalny postęp oglądania w SQLite** — historia odtwarzania i wznawianie zapisywane są lokalnie w `tui_playback.db` (zakładka **W toku**), niezależnie od bazy Kodi.
- **Tryb Anime (AniList + SeaDex)** — osobny tryb z listą *Sezonowe*, wyborem tytułów `Romaji` lub `English`, transliteracją `anyascii` (aby znaki CJK/cyrylica nie rozjeżdżały tabelek w terminalu) oraz priorytetyzacją źródeł SeaDex.
- **Discord Rich Presence** — wbudowana integracja (`tui/discord_rpc.py`) z osobną zakładką *Discord* w ustawieniach.
- **Strumieniowanie torrentów poza Kodi** — obsługa **qBittorrent WebUI** (`tui/qbittorrent.py`, wraz z progiem buforowania i limitami ratio/czasu seedowania) lub **WebTorrent CLI** (`npx -y webtorrent-cli`), m.in. dla źródeł Torrentio.
- **Wbudowany menedżer pobierania** (`tui/screens/downloads.py`, `lib/ff/downloader.py`) wykorzystujący `ffmpeg` i `ffprobe`.
- **Lokalny bridge HTTP na porcie `8663`** (`tui/server.py`) + skrypt Tampermonkey (`fanfilm.user.js`) do automatycznej synchronizacji ciasteczek Cloudflare (`cf_clearance`) i `User-Agent`.

### 2. Różnice tego forka (`steadyuser/fanfilm-tui-win`) względem `4zjata/fanfilm-tui`

- **Jednoplikowy instalator Windows ([`install.ps1`](install.ps1))** — automatycznie instaluje `uv`, Pythona 3.12+, `ffmpeg`, `ffprobe`, `mpv`, synchronizuje środowisko z `uv.lock` (`uv sync --frozen`), dodaje globalną komendę `fanfilm-tui` do `PATH` użytkownika oraz tworzy skrót w Menu Start.
- **Pełne pakietowanie Pythona (`pyproject.toml` + `uv.lock` + `MANIFEST.in`)** — gotowe do budowania paczek `.whl` i `.tar.gz` (`uv build` / `python -m build`), instalacji przez `pip` / `uv`, z punktem wejścia `fanfilm-tui`, flagami `--version`, `--profile DIR` i offline diagnostyką `--check`.
- **Natywne wsparcie Windows w runtime**:
  - Obsługa **Windows Named Pipes** (`\\.\pipe\fanfilm_mpv_<pid>`) w `tui/screens/stream.py` do monitorowania pozycji i czasu odtwarzania `mpv` na żywo (obok `AF_UNIX` na Linuksie/macOS).
  - Wykrywanie `mpv`, `ffmpeg`, `ffprobe` i `yt-dlp` w `PATH` oraz w lokalizacjach `WinGet` / `Scoop` / `Program Files` / `C:\Tools\mpv` (`tui/external_tools.py`).
  - Izolowany katalog profilu użytkownika (`--profile DIR` / `FF_PROFILE_DIR` / `%LOCALAPPDATA%\fanfilm`) i bezpieczny domyślny katalog pobrań (`~/Downloads/FanFilm` po instalacji z paczki).

---

## Szybka instalacja na Windows (1 plik `.ps1`)

Skrypt [`install.ps1`](install.ps1) działa zarówno w **Windows PowerShell 5.1**, jak i **PowerShell 7+**.

### Opcja A: Instalacja jednym poleceniem (bez ręcznego klonowania)

```powershell
irm https://raw.githubusercontent.com/steadyuser/fanfilm-tui-win/master/install.ps1 | iex
```

### Opcja B: Z lokalnego repozytorium

```powershell
git clone https://github.com/steadyuser/fanfilm-tui-win.git
cd fanfilm-tui-win
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

### Opcjonalne flagi instalatora
- `-WithQBittorrent` — dodatkowo instaluje `qBittorrent` (`qBittorrent.qBittorrent` przez `winget`) do strumieniowania torrentów.
- `-InstallDir <ścieżka>` — własny katalog instalacji przy uruchamianiu poza sklonowanym repozytorium (domyślnie `%LOCALAPPDATA%\Programs\fanfilm-tui`).
- `-Branch <gałąź>` / `-RepoUrl <url>` — wybór innej gałęzi lub repozytorium przy instalacji zdalnej.
- `-NoShortcut` — pomija tworzenie skrótu w Menu Start.
- `-SkipCheck` — pomija końcową weryfikację `fanfilm-tui --check`.

Po instalacji uruchom aplikację lub test diagnostyczny z dowolnego terminala:

```powershell
fanfilm-tui --check
fanfilm-tui
```

---

## Jak zbudować i uruchomić ze źródeł

### Wymagania
- **Python 3.12+** i **[uv](https://docs.astral.sh/uv/)**
- **mpv** w `PATH` (do odtwarzania)
- **ffmpeg** i **ffprobe** w `PATH` (do pobierania/przetwarzania HLS/DASH)
- **Nowoczesny terminal** (na Windows zalecany **Windows Terminal**; wygląd ikon menu zależy od czcionki Nerd Font)
- *Opcjonalnie*: **qBittorrent** z włączonym WebUI lub **Node.js** (`npx webtorrent-cli`) do strumieniowania torrentów

### Uruchomienie ze źródeł (Windows / Linux / macOS)

```powershell
git clone https://github.com/steadyuser/fanfilm-tui-win.git
cd fanfilm-tui-win
uv sync --frozen
uv run --frozen fanfilm-tui --check
uv run --frozen fanfilm-tui
```

Na Linuksie/macOS można też użyć skryptu startowego:

```bash
./run_tui.sh
```

### Budowanie paczek dystrybucyjnych (`.whl` i `.tar.gz`)

```powershell
uv build
```

Lub z użyciem `python -m build` po zainstalowaniu zależności deweloperskich (`uv sync --frozen --extra dev`):

```powershell
.venv\Scripts\python.exe -m build --no-isolation
```

Gotowe artefakty pojawią się w katalogu `dist/` (`fanfilm_tui-0.2.0-py3-none-any.whl` i `fanfilm_tui-0.2.0.tar.gz`). Zbudowany wheel można zainstalować w dowolnym środowisku Python `3.12+`:

```powershell
python -m pip install dist/fanfilm_tui-0.2.0-py3-none-any.whl
fanfilm-tui --version
fanfilm-tui --check
fanfilm-tui
```

### Kontrola kodu (lint)

```powershell
uv sync --frozen --extra dev
.venv\Scripts\ruff.exe check tui fanfilm_tui.py
```

---

## Sterowanie

| Ekran | Klawisz | Akcja |
| --- | --- | --- |
| Globalnie | `q` | Wyjście z aplikacji |
| Globalnie | `Ctrl+P` | Paleta komend (gdy w ustawieniach wybrano tryb palety) |
| Ekran główny | `f` / `s` / `a` | Filtruj: Filmy / Seriale / Wszystko |
| Ekran główny | `Delete` / `d` | Usuń wpis z historii *W toku* |
| Ekran główny | `[` / `]` | Zmniejsz / zwiększ szerokość menu bocznego |
| Ekran główny | `{` / `}` | Zmniejsz / zwiększ szerokość panelu opisu |
| Wybór źródła | `Enter` | Odtwórz wybrane źródło w `mpv` |
| Wybór źródła | `d` | Pobierz wybrane źródło |
| Wybór źródła | `a` / `w` / `t` | Zakładka: Wszystko / Webowe / Torrenty |
| Wybór źródła | `q` / `l` / `o` | Przełącz filtr jakości / języka / sortowania |
| Pobierania | `r` | Odśwież listę |
| Dowolny ekran | `Escape` | Powrót |

---

## Profil, logi i omijanie Cloudflare

- **Katalog profilu**: można wskazać przez `--profile DIR` lub zmienną `FF_PROFILE_DIR`. Domyślnie używany jest istniejący profil repozytorium/Kodi, a w przeciwnym razie `%LOCALAPPDATA%\fanfilm` (Windows) lub `~/.local/share/fanfilm` (Linux/macOS). Znajdują się tam `settings.xml`, `tui_playback.db` oraz `fanfilm_tui.log`.
- **Cloudflare (Tampermonkey)**: po starcie aplikacji lokalny bridge słucha pod adresem `http://127.0.0.1:8663/`. Szczegóły konfiguracji opisuje [docs/cloudflare_bypass_guide.md](docs/cloudflare_bypass_guide.md).
