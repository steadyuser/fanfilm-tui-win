# FanFilm TUI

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

### 2. Różnice tego forka (`steadyuser/fanfilm-tui`, gałąź `win-work`) względem `4zjata/fanfilm-tui`

- **Jednoplikowy instalator Windows ([`install.ps1`](install.ps1))** — automatycznie instaluje `uv`, Pythona 3.12+, `ffmpeg`, `ffprobe`, `mpv`, tworzy środowisko `.venv`, instaluje wszystkie wymagane pakiety Pythona (łącznie z pominiętymi w `run_tui.sh` zależnościami `pypresence`, `anyascii` i `yt-dlp`), dodaje globalną komendę `fanfilm-tui` do `PATH` użytkownika oraz skrót w Menu Start.
- **Dokumentacja GitHub (`README.md`)** — instrukcja instalacji na Windows, ręcznego budowania/uruchamiania ze źródeł oraz zestawienie różnic.
- **Uwaga dotycząca Windows**: w `tui/screens/stream.py` monitorowanie postępu w `mpv` na żywo używa `socket.AF_UNIX`. Na Windows sam odtwarzacz `mpv` uruchamia się normalnie, natomiast odczyt pozycji/czasu na żywo przez IPC działa w pełni pod Linuksem/macOS.

---

## Szybka instalacja na Windows (1 plik `.ps1`)

Skrypt [`install.ps1`](install.ps1) działa zarówno w **Windows PowerShell 5.1**, jak i **PowerShell 7+** i nie wymaga ręcznego doinstalowywania zależności.

### Opcja A: Instalacja jednym poleceniem (bez ręcznego klonowania)

```powershell
irm https://raw.githubusercontent.com/steadyuser/fanfilm-tui/win-work/install.ps1 | iex
```

### Opcja B: Z lokalnego repozytorium

```powershell
git clone -b win-work https://github.com/steadyuser/fanfilm-tui.git
cd fanfilm-tui
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

### Co robi `install.ps1`?
1. Instaluje **`uv`** (przez `winget` `astral-sh.uv` lub oficjalny instalator `astral.sh/uv/install.ps1`) i upewnia się, że dostępny jest **Python 3.12+**.
2. Instaluje **`ffmpeg` i `ffprobe`** (`Gyan.FFmpeg` przez `winget`, z fallbackiem do `scoop` lub archiwum z `gyan.dev`) i dopisuje je do `PATH` użytkownika.
3. Instaluje **`mpv`** (`mpv-player.mpv-CI.MSVC` lub `shinchiro.mpv` przez `winget`, z fallbackiem do `scoop` lub wydania ZIP z GitHuba `mpv-player/mpv`) i dopisuje do `PATH`.
4. Tworzy izolowane środowisko `.venv` i instaluje zależności Pythona (`textual`, `rich`, `pillow`, `requests`, `requests-cache`, `textual-image`, `pynacl`, `six`, `pypresence`, `anyascii`, `yt-dlp`).
5. Tworzy globalne polecenie `%USERPROFILE%\.local\bin\fanfilm-tui.cmd` na `PATH` użytkownika oraz skrót **FanFilm TUI** w Menu Start.
6. Weryfikuje poprawność importów aplikacji i obecność narzędzi (`mpv`, `ffmpeg`, `ffprobe`, `yt-dlp`).

### Opcjonalne flagi instalatora
- `-WithQBittorrent` — dodatkowo instaluje `qBittorrent` (`qBittorrent.qBittorrent` przez `winget`) do strumieniowania torrentów.
- `-InstallDir <ścieżka>` — własny katalog instalacji przy uruchamianiu poza sklonowanym repozytorium (domyślnie `%LOCALAPPDATA%\Programs\fanfilm-tui`).
- `-Branch <gałąź>` / `-RepoUrl <url>` — wybór innej gałęzi lub repozytorium przy instalacji zdalnej.
- `-NoShortcut` — pomija tworzenie skrótu w Menu Start.
- `-SkipCheck` — pomija końcową weryfikację.

Po zakończeniu instalacji uruchom program z dowolnego terminala:

```powershell
fanfilm-tui
```

---

## Jak zbudować i uruchomić ręcznie ze źródeł

### Wymagania
- **Python 3.12+**
- **mpv** dostępny w `PATH`
- **ffmpeg** i **ffprobe** dostępne w `PATH`
- **Nowoczesny terminal** (na Windows zalecany **Windows Terminal**, obsługa plakatów zależy od protokołu graficznego terminala i czcionek Nerd Font dla ikon menu)
- *Opcjonalnie*: **qBittorrent** z włączonym WebUI lub **Node.js** (`npx webtorrent-cli`) do strumieniowania torrentów

### Windows (ręcznie przez `uv`)

```powershell
git clone -b win-work https://github.com/steadyuser/fanfilm-tui.git
cd fanfilm-tui
uv venv --python ">=3.12" .venv
uv pip install --python .venv\Scripts\python.exe textual rich pillow requests requests-cache textual-image pynacl six pypresence anyascii yt-dlp
.venv\Scripts\python.exe fanfilm_tui.py
```

Alternatywnie ze standardowym `venv` i `pip`:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -U pip
.venv\Scripts\python.exe -m pip install textual rich pillow requests requests-cache textual-image pynacl six pypresence anyascii yt-dlp
.venv\Scripts\python.exe fanfilm_tui.py
```

### Linux / macOS

1. Zainstaluj narzędzia systemowe:
   - **Debian / Ubuntu**: `sudo apt install python3 python3-venv mpv ffmpeg`
   - **Arch Linux**: `sudo pacman -S python mpv ffmpeg`
   - **macOS (Homebrew)**: `brew install python mpv ffmpeg`
2. Uruchom skrypt startowy i doinstaluj opcjonalne/rozszerzone paczki używane przez RPC i tryb Anime:

```bash
git clone -b win-work https://github.com/steadyuser/fanfilm-tui.git
cd fanfilm-tui
./run_tui.sh
```

Jeśli chcesz mieć również Discord RPC, transliterację tytułów anime oraz `yt-dlp`:

```bash
.venv/bin/pip install pypresence anyascii yt-dlp
.venv/bin/python fanfilm_tui.py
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

## Omijanie Cloudflare (Tampermonkey)

Niektóre źródła angielskie chronione przez Cloudflare wymagają przekazania ciasteczka `cf_clearance` oraz nagłówka `User-Agent`.
Po uruchomieniu FanFilm TUI lokalny serwer nasłuchuje pod adresem `http://127.0.0.1:8663/`. Możesz pobrać z niego skrypt `fanfilm.user.js` dla Tampermonkey lub skonfigurować dane ręcznie w ustawieniach — szczegóły opisano w [docs/cloudflare_bypass_guide.md](docs/cloudflare_bypass_guide.md).

---

## Logi i pliki lokalne

- **Logi aplikacji**: `fanfilm_tui.log` w katalogu repozytorium (standardowe wyjście i błędy są przekierowywane do logu podczas startu w `tui/environment.py`).
- **Domyślny katalog pobrań**: `./downloads` (konfigurowalne w zakładce *Ścieżki* w Ustawieniach).
- **Postęp oglądania**: baza SQLite `tui_playback.db` w katalogu danych addonu (`userdata/addon_data/plugin.video.fanfilm/tui_playback.db`).
