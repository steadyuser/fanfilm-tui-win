"""UI localization helper (English default, selectable Polish)."""

from __future__ import annotations

import dataclasses
import re

from lib.ff.settings import settings

STRINGS: dict[str, dict[str, str]] = {
    "en": {
        # Global / Menu
        "menu_start": "\uf015 Home",
        "menu_popular": "\U000f0422 Popular",
        "menu_top_rated": "\uf005 Top Rated",
        "menu_seasonal": "\uf073 Seasonal",
        "menu_genres": "\U000f040d Genres",
        "menu_progress": "\uf252 In Progress",
        "menu_search": "\uf002 Search",
        "menu_mode_normal": "🎬 Mode: Normal",
        "menu_mode_anime": "🌸 Mode: Anime",
        "menu_downloads": "\uf019 Downloads",
        "menu_settings": "\uf013 Settings",
        "menu_quit": "\uf011 Quit",
        "bind_quit": "Quit",
        "bind_menu": "Menu",
        "bind_back": "Back",
        "bind_movies": "Movies",
        "bind_shows": "Shows",
        "bind_all": "All",
        "bind_delete": "Remove",
        "bind_menu_dec": "Menu -",
        "bind_menu_inc": "Menu +",
        "bind_desc_dec": "Info -",
        "bind_desc_inc": "Info +",
        "bind_refresh": "Refresh",
        "bind_continue": "Continue",
        "bind_stream_mpv": "Stream (MPV)",
        "bind_download": "Download",
        "bind_tab_torrents": "Tab: Torrents",
        "bind_tab_web": "Tab: Web",
        "bind_tab_all": "Tab: All",
        "bind_quality": "Quality",
        "bind_lang": "Language",
        "bind_sort": "Sort",
        "btn_yes": "Yes",
        "btn_no": "No",
        "btn_save": "Save",
        "btn_cancel": "Cancel",
        # Update banner & updater tab
        "update_available": "New update available: {label}",
        "btn_install_update": "Install Update",
        "btn_close": "Close",
        "update_installing": "Installing update, please wait...",
        "btn_installing": "Installing...",
        "btn_retry": "Retry",
        "update_installed": "Update installed! Please restart fanfilm-tui.",
        "update_failed": "Update failed: {error}",
        "update_up_to_date": "You are already on the latest version.",
        "update_checking": "Checking for updates...",
        "btn_check_updates": "Check for Updates",
        # Home screen
        "search_placeholder": "Enter search query and press Enter...",
        "col_title": "Title",
        "col_genre": "Genre",
        "col_year": "Year",
        "col_type": "Type",
        "col_season": "Season",
        "col_genre_name": "Genre Name",
        "type_movie": "Movie",
        "type_show": "Show",
        "type_episode": "Episode",
        "type_movies": "Movies",
        "type_shows": "Shows",
        "unknown": "Unknown",
        "back_to_genres": "⬅️ Back to genres",
        "back_to_seasons": "⬅️ Back to seasons",
        "season_winter": "❄️ Winter",
        "season_spring": "🌸 Spring",
        "season_summer": "☀️ Summer",
        "season_fall": "🍂 Fall",
        "season_prev_year": "⬅️ Switch year to: {year}",
        "season_next_year": "➡️ Switch year to: {year}",
        "season_title": "Season {season} {year}",
        "filter_movies": "Filter: Movies only",
        "filter_shows": "Filter: Shows only",
        "filter_all": "Filter: All",
        "load_error": "Failed to load data: {error}",
        "removed_progress": "Removed from In Progress: {title}",
        "genre_action_adv": "Action / Adventure",
        "genre_scifi_fantasy": "Sci-Fi / Fantasy",
        "genre_war_politics": "War / Politics",
        "genre_kids_family": "Kids / Family",
        "genre_crime_thriller": "Crime / Thriller",
        # Meta panel / helpers
        "select_item": "Select an item from the list...",
        "genre_hint": "Select this genre to view matching titles.",
        "no_description": "No description available.",
        "no_image": "[red]No image[/red]",
        "label_title": "Title:",
        "label_year": "Year:",
        "label_rating": "Rating:",
        "label_genre": "Genre:",
        "error_prefix": "Error",
        # Seasons / Episodes
        "seasons_title": "Seasons: {title}",
        "episodes_season": "Episodes - Season {season}",
        "episodes_anime": "Anime Episode List",
        "col_episode": "Episode",
        "download_full_series": "[ DOWNLOAD FULL SERIES ]",
        "download_full_season": "[ DOWNLOAD FULL SEASON ]",
        "episode_row": "Episode {ep}: {title}",
        # Scraping & Scraper Status
        "scraping_title": "Searching sources: {title}",
        "scraping_progress_init": "Searching...",
        "scraping_done": "Completed: {percent}%",
        "scraping_active_plugins": "Active providers ({count}):",
        "status_searching": "Searching...",
        "cf_blocked_alert": (
            "Cloudflare block detected (403/503) on: {providers}.\n\n"
            "Your cf_clearance cookie may have expired or your IP changed.\n\n"
            "Open those sites in your browser to refresh cookies for the TUI."
        ),
        "cf_blocked_toast": "Cloudflare block (403/503) on: {providers}. Check cookies!",
        "no_sources_found": "No sources found for this title.",
        "scraper_status_title": "Scraper Status (Advanced Mode)",
        "col_scraper": "Scraper",
        "col_status_err": "Status / Error",
        # Source Select
        "source_select_title": "Select Source",
        "tab_all": "All",
        "tab_torrents": "Torrents (P2P)",
        "tab_web": "Web / Direct",
        "filter_type_all": "All",
        "filter_type_torrents": "Torrents Only",
        "filter_type_web": "Web Only",
        "filter_lang_all": "All",
        "filter_lang_pl": "PL Only",
        "filter_lang_en": "EN Only",
        "sort_default": "Score",
        "sort_seeds": "Seeds",
        "sort_size": "Size",
        "sources_header": (
            "🎬 [bold]{title}[/bold]  |  "
            "💾 Torrents: [bold]{torrents}[/bold], Web: [bold]{web}[/bold]  |  "
            "🔍 Type: [yellow]{type_str}[/yellow], Quality: [yellow]{qual_str}[/yellow], Lang: [yellow]{lang_str}[/yellow], Sort: [yellow]{sort_str}[/yellow]"
        ),
        "col_provider_type": "Provider / Type",
        "col_quality": "Quality",
        "col_lang": "Language",
        "col_info": "Info",
        "detail_title": "Source Details",
        "detail_filename_label": "Filename / Description:",
        "detail_quality_label": "Quality:",
        "detail_lang_label": "Language:",
        "detail_provider_label": "Provider:",
        "detail_hosting_label": "Host / Protocol:",
        "detail_info_label": "Extra Info:",
        "no_matching_sources": "[italic]No sources match the current filters.[/italic]",
        "no_filename": "No filename",
        # Stream
        "stream_resolving_init": "Resolving link...",
        "stream_no_mpv": "'mpv' player not found. Install mpv to enable streaming.",
        "stream_resolving": "Resolving stream link...",
        "stream_webtorrent": "Starting WebTorrent...",
        "stream_webtorrent_err": "WebTorrent error: {error}",
        "stream_qb_connecting": "Connecting to qBittorrent (headless)...",
        "stream_qb_banned": "Error: Your IP is banned in qBittorrent (too many failed logins). Restart it to clear.",
        "stream_qb_auth": "Error: Invalid qBittorrent WebUI username or password. Check Settings.",
        "stream_qb_conn_err": "Error: Could not start or connect to qBittorrent WebUI. Check installation/Settings.",
        "stream_qb_adding": "Adding torrent...",
        "stream_qb_add_err": "Error: Failed to add torrent.",
        "stream_qb_meta": "Fetching torrent metadata... (Seeds: {seeds})",
        "stream_qb_meta_err": "Error: Failed to fetch torrent metadata.",
        "stream_qb_buffering": "Buffering torrent: {pct}% | Seeds: {seeds} | Speed: {speed:.2f} MB/s",
        "stream_starting_mpv": "Starting MPV player...",
        "stream_next_episode": "Play next episode?\n{title} S{season:02d}E{episode:02d}",
        "stream_resolve_failed": "Failed to resolve stream link.",
        "stream_error": "Streaming error: {error}",
        # Downloads
        "dl_starting": "Starting download...",
        "dl_queue_ep": "Season: Episode {current} of {total}",
        "dl_resolving": "resolving...",
        "dl_resolving_prov": "resolving {provider}...",
        "dl_file_label": "File: {filename}",
        "dl_speed": " | Speed: {speed} MB/s",
        "dl_state_label": "State: {state}{speed_str}",
        "downloads_title": "Active and Completed Downloads",
        "col_file": "File",
        "col_status": "Status",
        "col_progress": "Progress",
        "col_speed": "Speed",
        # Settings
        "settings_title": "Settings",
        "tab_general": "General",
        "tab_paths": "Paths",
        "tab_torrents": "Torrents",
        "tab_discord": "Discord",
        "tab_updates": "Updates",
        "set_ui_lang": "UI Language:",
        "set_sources_lang": "Scrapers Language:",
        "opt_lang_pl": "Polish Only",
        "opt_lang_en": "English Only",
        "opt_lang_both": "Polish and English",
        "set_poster_style": "Poster Display Mode:",
        "opt_poster_auto": "Auto (Detect)",
        "opt_poster_sixel": "SIXEL (High Resolution)",
        "opt_poster_kitty": "Kitty Protocol (High Resolution)",
        "opt_poster_halfcell": "Block (Unicode Halfcell)",
        "opt_poster_ascii": "Text (ASCII Art)",
        "set_theme": "TUI Color Theme:",
        "set_adv_mode": "Advanced Scraper Mode:",
        "opt_disabled_std": "Disabled (Standard)",
        "opt_enabled_errs": "Enabled (Show Errors)",
        "set_menu_layout": "Menu Layout:",
        "opt_menu_sidebar": "Sidebar",
        "opt_menu_palette": "Command Palette (Ctrl+P)",
        "set_anime_title": "Anime Title Language:",
        "opt_anime_romaji": "Japanese Romanized (Romaji)",
        "opt_anime_english": "English",
        "set_rpc_enable": "Enable Discord RPC (Activity Status):",
        "opt_enabled": "Enabled",
        "opt_disabled": "Disabled",
        "set_rpc_client_id": "Discord Client ID (Optional):",
        "set_rpc_client_id_ph": "Enter custom Client ID...",
        "set_rpc_menu": "Discord RPC - Show menu browsing:",
        "set_rpc_scraping": "Discord RPC - Show source search:",
        "set_rpc_watching": "Discord RPC - Show watching details:",
        "set_rpc_time": "Discord RPC - Show remaining time:",
        "set_rpc_images": "Discord RPC - Show cover images:",
        "opt_yes": "Yes",
        "opt_no": "No",
        "set_movie_path": "Movie download folder:",
        "set_tv_path": "TV show download folder:",
        "set_torrent_engine": "Torrent Streaming Engine:",
        "opt_engine_qb": "qBittorrent (Headless Local / WebUI)",
        "opt_engine_wt": "WebTorrent CLI (npx)",
        "set_torrentio_url": "Torrentio Base URL:",
        "set_qb_url": "qBittorrent WebUI URL:",
        "set_qb_user": "qBittorrent Username:",
        "set_qb_pass": "qBittorrent Password:",
        "set_buf_threshold": "Torrent Buffering Threshold (%) [e.g. 5.0]:",
        "set_seeding_limits": "Automatic Seeding Limits:",
        "opt_seed_unlimited": "Disabled (Unlimited Seeding)",
        "opt_seed_limited": "Enabled (Use limits below)",
        "set_ratio_limit": "Max Share Ratio [e.g. 1.0]:",
        "set_time_limit": "Max Seeding Time (Hours) [e.g. 168]:",
        "set_seed_action": "Action When Limit Reached:",
        "opt_seed_stop": "Pause torrent",
        "opt_seed_delete": "Remove torrent and delete files",
        "set_update_check": "Check for Updates on Startup:",
        "set_current_version": "Installed Version: v{version}",
        "settings_saved": "Settings saved",
        # Discord RPC
        "rpc_watching": "Watching",
        "rpc_watching_video": "Watching video",
        "rpc_browsing": "Browsing menu",
        "rpc_home": "Home",
        "rpc_popular": "Popular",
        "rpc_top_rated": "Top Rated",
        "rpc_genres": "Genres",
        "rpc_seasonal": "Seasonal",
        "rpc_progress": "In Progress",
        "rpc_search": "Search",
        "rpc_searching": "Searching: {query}",
        "rpc_genre": "Genre: {name}",
        "rpc_scraping": "Searching sources",
        "rpc_scraping_ep": "Searching: {title} - S{season:02d}E{episode:02d}",
        # Desktop GUI
        "nav_title": "Browse",
        "catalog_title": "Catalog",
        "details_card_title": "Overview",
        "meta_synopsis": "Synopsis",
        "meta_empty_hint": "Select a title from the grid to view details, rating, and artwork.",
        "badge_mode_normal": "Movies & TV",
        "badge_mode_anime": "Anime",
        "items_count": "{count} titles",
        "settings_hint": "Configure playback, appearance, torrent engine & updates",
        "view_grid": "Grid",
        "view_list": "List",
        "watch_action": "Watch",
        "seasons_action": "Browse Seasons",
        "episodes_action": "Browse Episodes",
        "download_season": "Download Whole Season",
        "scraper_diag_btn": "Scraper Status",
        "sort_recommended": "Sort: Recommended",
        "sort_seeds": "Sort: Seeds",
        "sort_size": "Sort: Size",
        "playing_in_mpv": "Playing in MPV...",
        "gui_theme_crimson": "Cinema Crimson",
        "gui_theme_gold": "Solar Gold",
        "gui_theme_purple": "Cinema Violet",
        "watch_now": "WATCH NOW",
        "last_watched": "Last Watched",
        "continue_watching": "Continue Watching",
        "trending_now": "Trending Now",
        "new_noteworthy": "Popular & Noteworthy",
        "top_rated_now": "Top Rated Picks",
        "more_info": "More Info",
        "load_more": "Load More",
        "loading": "Loading...",
        "no_poster": "No Poster",
        "mode_label": "Mode",
        "next_ep_title": "Up Next",
        "confirm_delete": "Remove progress for '{title}'?",
    },
    "pl": {
        "menu_start": "\uf015 Start",
        "menu_popular": "\U000f0422 Popularne",
        "menu_top_rated": "\uf005 Najlepsze",
        "menu_seasonal": "\uf073 Sezonowe",
        "menu_genres": "\U000f040d Gatunki",
        "menu_progress": "\uf252 W toku",
        "menu_search": "\uf002 Szukaj",
        "menu_mode_normal": "🎬 Tryb: Normalny",
        "menu_mode_anime": "🌸 Tryb: Anime",
        "menu_downloads": "\uf019 Pobierania",
        "menu_settings": "\uf013 Ustawienia",
        "menu_quit": "\uf011 Wyjście",
        "bind_quit": "Wyjście",
        "bind_menu": "Menu",
        "bind_back": "Powrót",
        "bind_movies": "Filmy",
        "bind_shows": "Seriale",
        "bind_all": "Wszystko",
        "bind_delete": "Usuń",
        "bind_menu_dec": "Menu -",
        "bind_menu_inc": "Menu +",
        "bind_desc_dec": "Opis -",
        "bind_desc_inc": "Opis +",
        "bind_refresh": "Odśwież",
        "bind_continue": "Kontynuuj",
        "bind_stream_mpv": "Streamuj (MPV)",
        "bind_download": "Pobierz",
        "bind_tab_torrents": "Zakładka: Torrenty",
        "bind_tab_web": "Zakładka: Webowe",
        "bind_tab_all": "Zakładka: Wszystko",
        "bind_quality": "Jakość",
        "bind_lang": "Język",
        "bind_sort": "Sortowanie",
        "btn_yes": "Tak",
        "btn_no": "Nie",
        "btn_save": "Zapisz",
        "btn_cancel": "Anuluj",
        "update_available": "Dostępna nowa aktualizacja: {label}",
        "btn_install_update": "Zainstaluj",
        "btn_close": "Zamknij",
        "update_installing": "Instalowanie aktualizacji, proszę czekać...",
        "btn_installing": "Instalowanie...",
        "btn_retry": "Ponów",
        "update_installed": "Aktualizacja zainstalowana! Uruchom ponownie fanfilm-tui.",
        "update_failed": "Błąd aktualizacji: {error}",
        "update_up_to_date": "Posiadasz już najnowszą wersję.",
        "update_checking": "Sprawdzanie aktualizacji...",
        "btn_check_updates": "Sprawdź aktualizacje",
        "search_placeholder": "Wpisz szukaną frazę i naciśnij Enter...",
        "col_title": "Tytuł",
        "col_genre": "Gatunek",
        "col_year": "Rok",
        "col_type": "Typ",
        "col_season": "Sezon",
        "col_genre_name": "Nazwa gatunku",
        "type_movie": "Film",
        "type_show": "Serial",
        "type_episode": "Odcinek",
        "type_movies": "Filmy",
        "type_shows": "Seriale",
        "unknown": "Nieznany",
        "back_to_genres": "⬅️ Powrót do listy gatunków",
        "back_to_seasons": "⬅️ Powrót do menu sezonów",
        "season_winter": "❄️ Zima (Winter)",
        "season_spring": "🌸 Wiosna (Spring)",
        "season_summer": "☀️ Lato (Summer)",
        "season_fall": "🍂 Jesień (Fall)",
        "season_prev_year": "⬅️ Zmień rok na: {year}",
        "season_next_year": "➡️ Zmień rok na: {year}",
        "season_title": "Sezon {season} {year}",
        "filter_movies": "Filtrowanie: Tylko filmy",
        "filter_shows": "Filtrowanie: Tylko seriale",
        "filter_all": "Filtrowanie: Wszystko",
        "load_error": "Błąd ładowania danych: {error}",
        "removed_progress": "Usunięto z w toku: {title}",
        "genre_action_adv": "Akcja / Przygoda",
        "genre_scifi_fantasy": "Sci-Fi / Fantasy",
        "genre_war_politics": "Wojna / Polityka",
        "genre_kids_family": "Dla dzieci / Familijny",
        "genre_crime_thriller": "Kryminał / Thriller",
        "select_item": "Wybierz pozycję z listy...",
        "genre_hint": "Wybierz ten gatunek, aby wyświetlić powiązane pozycje.",
        "no_description": "Brak opisu.",
        "no_image": "[red]Brak obrazka[/red]",
        "label_title": "Tytuł:",
        "label_year": "Rok:",
        "label_rating": "Ocena:",
        "label_genre": "Gatunek:",
        "error_prefix": "Błąd",
        "seasons_title": "Sezony: {title}",
        "episodes_season": "Odcinki - Sezon {season}",
        "episodes_anime": "Lista odcinków Anime",
        "col_episode": "Odcinek",
        "download_full_series": "[ POBIERZ CAŁĄ SERIĘ ]",
        "download_full_season": "[ POBIERZ CAŁY SEZON ]",
        "episode_row": "Odcinek {ep}: {title}",
        "scraping_title": "Szukanie źródeł: {title}",
        "scraping_progress_init": "Trwa przeszukiwanie...",
        "scraping_done": "Zakończono: {percent}%",
        "scraping_active_plugins": "Aktywne wtyczki ({count}):",
        "status_searching": "Przeszukiwanie...",
        "cf_blocked_alert": (
            "Wykryto blokadę Cloudflare (błąd 403/503) w serwisach: {providers}.\n\n"
            "Prawdopodobnie wygasło ciasteczko cf_clearance lub zmienił się Twój adres IP.\n\n"
            "Uruchom przeglądarkę, wejdź na te strony i wyślij nowe ciasteczka do TUI."
        ),
        "cf_blocked_toast": "Blokada Cloudflare (403/503) w: {providers}. Sprawdź ciasteczka!",
        "no_sources_found": "Nie znaleziono żadnych źródeł dla tej pozycji.",
        "scraper_status_title": "Statusy Scraperów (Tryb Zaawansowany)",
        "col_scraper": "Scraper",
        "col_status_err": "Status / Błąd",
        "source_select_title": "Wybór źródła",
        "tab_all": "Wszystko",
        "tab_torrents": "Torrenty (P2P)",
        "tab_web": "Webowe / Direct",
        "filter_type_all": "Wszystko",
        "filter_type_torrents": "Tylko Torrenty",
        "filter_type_web": "Tylko Webowe",
        "filter_lang_all": "Wszystkie",
        "filter_lang_pl": "Tylko PL",
        "filter_lang_en": "Tylko EN",
        "sort_default": "Ocena",
        "sort_seeds": "Seedy",
        "sort_size": "Rozmiar",
        "sources_header": (
            "🎬 [bold]{title}[/bold]  |  "
            "💾 Torrenty: [bold]{torrents}[/bold], Web: [bold]{web}[/bold]  |  "
            "🔍 Typ: [yellow]{type_str}[/yellow], Jakość: [yellow]{qual_str}[/yellow], Język: [yellow]{lang_str}[/yellow], Sort: [yellow]{sort_str}[/yellow]"
        ),
        "col_provider_type": "Serwis / Typ",
        "col_quality": "Jakość",
        "col_lang": "Język",
        "col_info": "Informacje",
        "detail_title": "Szczegóły źródła",
        "detail_filename_label": "Nazwa pliku / Opis:",
        "detail_quality_label": "Jakość:",
        "detail_lang_label": "Język:",
        "detail_provider_label": "Dostawca:",
        "detail_hosting_label": "Hosting / Protokół:",
        "detail_info_label": "Inne informacje:",
        "no_matching_sources": "[italic]Brak wyników spełniających kryteria filtru.[/italic]",
        "no_filename": "Brak nazwy pliku",
        "stream_resolving_init": "Rozwiązywanie linku...",
        "stream_no_mpv": "Brak odtwarzacza 'mpv' w systemie. Zainstaluj go, aby korzystać ze streamingu.",
        "stream_resolving": "Rozwiązywanie linku do streamingu...",
        "stream_webtorrent": "Uruchamianie WebTorrent...",
        "stream_webtorrent_err": "Błąd WebTorrent: {error}",
        "stream_qb_connecting": "Łączenie z qBittorrent (tryb bez GUI)...",
        "stream_qb_banned": "Błąd: Twój adres IP został zbanowany w qBittorrent (zbyt wiele nieudanych logowań). Zrestartuj go, aby odblokować IP.",
        "stream_qb_auth": "Błąd: Błędne hasło lub użytkownik w qBittorrent WebUI. Sprawdź Ustawienia.",
        "stream_qb_conn_err": "Błąd: Nie można uruchomić lub połączyć się z qBittorrent WebUI. Sprawdź instalację/Ustawienia.",
        "stream_qb_adding": "Dodawanie torrenta do pobierania...",
        "stream_qb_add_err": "Błąd: Nie udało się dodać torrenta.",
        "stream_qb_meta": "Pobieranie metadanych torrenta... (Seedy: {seeds})",
        "stream_qb_meta_err": "Błąd: Nie udało się pobrać metadanych torrenta.",
        "stream_qb_buffering": "Buforowanie torrenta: {pct}% | Seedy: {seeds} | Prędkość: {speed:.2f} MB/s",
        "stream_starting_mpv": "Uruchamianie odtwarzacza MPV...",
        "stream_next_episode": "Odtworzyć następny odcinek?\n{title} S{season:02d}E{episode:02d}",
        "stream_resolve_failed": "Nie udało się rozwiązać linku.",
        "stream_error": "Błąd podczas uruchamiania streamingu: {error}",
        "dl_starting": "Rozpoczynanie pobierania...",
        "dl_queue_ep": "Sezon: Odcinek {current} z {total}",
        "dl_resolving": "rozwiązywanie...",
        "dl_resolving_prov": "rozwiązywanie {provider}...",
        "dl_file_label": "Plik: {filename}",
        "dl_speed": " | Prędkość: {speed} MB/s",
        "dl_state_label": "Stan: {state}{speed_str}",
        "downloads_title": "Aktywne i Zakończone Pobierania",
        "col_file": "Plik",
        "col_status": "Status",
        "col_progress": "Postęp",
        "col_speed": "Prędkość",
        "settings_title": "Ustawienia",
        "tab_general": "Ogólne",
        "tab_paths": "Ścieżki",
        "tab_torrents": "Torrenty",
        "tab_discord": "Discord",
        "tab_updates": "Aktualizacje",
        "set_ui_lang": "Język interfejsu (UI):",
        "set_sources_lang": "Język źródeł (Scrapery):",
        "opt_lang_pl": "Tylko Polskie",
        "opt_lang_en": "Tylko Angielskie",
        "opt_lang_both": "Polskie i Angielskie",
        "set_poster_style": "Styl wyświetlania plakatów:",
        "opt_poster_auto": "Automatyczny (Detekcja)",
        "opt_poster_sixel": "SIXEL (Wysoka rozdzielczość)",
        "opt_poster_kitty": "Kitty Protocol (Wysoka rozdzielczość)",
        "opt_poster_halfcell": "Blokowy (Unicode Halfcell)",
        "opt_poster_ascii": "Tekstowy (ASCII Art)",
        "set_theme": "Motyw kolorystyczny TUI:",
        "set_adv_mode": "Tryb zaawansowany scraperów:",
        "opt_disabled_std": "Wyłączony (Standardowy)",
        "opt_enabled_errs": "Włączony (Pokazuj błędy)",
        "set_menu_layout": "Typ menu (Menu layout):",
        "opt_menu_sidebar": "Panel boczny (Sidebar)",
        "opt_menu_palette": "Paleta komend (Ctrl+P)",
        "set_anime_title": "Język tytułów Anime:",
        "opt_anime_romaji": "Japoński zromanizowany (Romaji)",
        "opt_anime_english": "Angielski (English)",
        "set_rpc_enable": "Włącz Discord RPC (Status aktywności):",
        "opt_enabled": "Włączony",
        "opt_disabled": "Wyłączony",
        "set_rpc_client_id": "Discord Client ID (Opcjonalny):",
        "set_rpc_client_id_ph": "Wpisz własny Client ID...",
        "set_rpc_menu": "Discord RPC - Pokazuj aktywność w menu:",
        "set_rpc_scraping": "Discord RPC - Pokazuj szukanie źródeł:",
        "set_rpc_watching": "Discord RPC - Pokazuj szczegóły oglądania:",
        "set_rpc_time": "Discord RPC - Pokazuj pozostały czas:",
        "set_rpc_images": "Discord RPC - Pokazuj ikony (grafiki):",
        "opt_yes": "Tak",
        "opt_no": "Nie",
        "set_movie_path": "Katalog pobierania filmów:",
        "set_tv_path": "Katalog pobierania seriali:",
        "set_torrent_engine": "Silnik strumieniowania torrentów:",
        "opt_engine_qb": "qBittorrent (Lokalny bez GUI / WebUI)",
        "opt_engine_wt": "WebTorrent CLI (npx)",
        "set_torrentio_url": "Torrentio Base URL (Config):",
        "set_qb_url": "qBittorrent WebUI URL:",
        "set_qb_user": "qBittorrent Użytkownik:",
        "set_qb_pass": "qBittorrent Hasło:",
        "set_buf_threshold": "Próg buforowania torrenta (Procent) [np. 5.0]:",
        "set_seeding_limits": "Automatyczne limity seedowania:",
        "opt_seed_unlimited": "Wyłączone (Seeding bez limitu)",
        "opt_seed_limited": "Włączone (Zgodnie z limitami poniżej)",
        "set_ratio_limit": "Maksymalny współczynnik (Ratio) [np. 1.0]:",
        "set_time_limit": "Maksymalny czas seedowania (Godziny) [np. 168]:",
        "set_seed_action": "Akcja po przekroczeniu limitu:",
        "opt_seed_stop": "Zatrzymaj seedowanie (Pauza)",
        "opt_seed_delete": "Usuń torrent i pobrane pliki",
        "set_update_check": "Sprawdzaj aktualizacje przy starcie:",
        "set_current_version": "Zainstalowana wersja: v{version}",
        "settings_saved": "Zapisano ustawienia",
        "rpc_watching": "Ogląda",
        "rpc_watching_video": "Ogląda wideo",
        "rpc_browsing": "Przegląda menu",
        "rpc_home": "Strona główna",
        "rpc_popular": "Popularne",
        "rpc_top_rated": "Najlepsze",
        "rpc_genres": "Gatunki",
        "rpc_seasonal": "Sezonowe",
        "rpc_progress": "W toku",
        "rpc_search": "Wyszukiwanie",
        "rpc_searching": "Szuka: {query}",
        "rpc_genre": "Gatunek: {name}",
        "rpc_scraping": "Szuka źródeł",
        "rpc_scraping_ep": "Szuka: {title} - S{season:02d}E{episode:02d}",
        # Desktop GUI
        "nav_title": "Przeglądaj",
        "catalog_title": "Katalog",
        "details_card_title": "Szczegóły",
        "meta_synopsis": "Opis",
        "meta_empty_hint": "Wybierz tytuł z katalogu, aby zobaczyć opis, ocenę i plakat.",
        "badge_mode_normal": "Filmy i Seriale",
        "badge_mode_anime": "Anime",
        "items_count": "{count} tytułów",
        "settings_hint": "Skonfiguruj odtwarzanie, wygląd, torrenty i aktualizacje",
        "view_grid": "Kafelki",
        "view_list": "Lista",
        "watch_action": "Oglądaj",
        "seasons_action": "Przeglądaj sezony",
        "episodes_action": "Przeglądaj odcinki",
        "download_season": "Pobierz cały sezon",
        "scraper_diag_btn": "Status scraperów",
        "sort_recommended": "Sortuj: Polecane",
        "sort_seeds": "Sortuj: Seedy",
        "sort_size": "Sortuj: Rozmiar",
        "playing_in_mpv": "Odtwarzanie w MPV...",
        "gui_theme_crimson": "Kinowy Szkarłat",
        "gui_theme_gold": "Słoneczne Złoto",
        "gui_theme_purple": "Kinowy Fiolet",
        "watch_now": "OGLĄDAJ TERAZ",
        "last_watched": "Ostatnio oglądane",
        "continue_watching": "Kontynuuj oglądanie",
        "trending_now": "Na czasie",
        "new_noteworthy": "Popularne i warte uwagi",
        "top_rated_now": "Najwyżej oceniane",
        "more_info": "Więcej informacji",
        "load_more": "Załaduj więcej",
        "loading": "Ładowanie...",
        "no_poster": "Brak plakatu",
        "mode_label": "Tryb",
        "next_ep_title": "Następny odcinek",
        "confirm_delete": "Usunąć postęp dla '{title}'?",
    },
}

GENRE_MAPS: dict[str, dict[int, str]] = {
    "en": {
        28: "Action", 12: "Adventure", 16: "Animation", 35: "Comedy",
        80: "Crime", 99: "Documentary", 18: "Drama", 10751: "Family",
        14: "Fantasy", 36: "History", 27: "Horror", 10402: "Music",
        9648: "Mystery", 10749: "Romance", 878: "Sci-Fi", 10770: "TV Movie",
        53: "Thriller", 10752: "War", 37: "Western",
        10759: "Action & Adventure", 10762: "Kids", 10763: "News",
        10764: "Reality", 10765: "Sci-Fi & Fantasy", 10766: "Soap",
        10767: "Talk", 10768: "War & Politics",
    },
    "pl": {
        28: "Akcja", 12: "Przygodowy", 16: "Animacja", 35: "Komedia",
        80: "Kryminał", 99: "Dokumentalny", 18: "Dramat", 10751: "Familijny",
        14: "Fantasy", 36: "Historyczny", 27: "Horror", 10402: "Muzyczny",
        9648: "Tajemnica", 10749: "Romantyczny", 878: "Sci-Fi", 10770: "Film TV",
        53: "Thriller", 10752: "Wojenny", 37: "Western",
        10759: "Akcja i Przygoda", 10762: "Dla dzieci", 10763: "Wiadomości",
        10764: "Reality", 10765: "Sci-Fi & Fantasy", 10766: "Telenowela",
        10767: "Talk-show", 10768: "Wojna i Polityka",
    },
}

ANIME_GENRES: dict[str, list[dict[str, str]]] = {
    "en": [
        {"name": "Action", "code": "Action"},
        {"name": "Adventure", "code": "Adventure"},
        {"name": "Comedy", "code": "Comedy"},
        {"name": "Drama", "code": "Drama"},
        {"name": "Fantasy", "code": "Fantasy"},
        {"name": "Horror", "code": "Horror"},
        {"name": "Mecha", "code": "Mecha"},
        {"name": "Music", "code": "Music"},
        {"name": "Mystery", "code": "Mystery"},
        {"name": "Psychological", "code": "Psychological"},
        {"name": "Romance", "code": "Romance"},
        {"name": "Sci-Fi", "code": "Sci-Fi"},
        {"name": "Slice of Life", "code": "Slice of Life"},
        {"name": "Sports", "code": "Sports"},
        {"name": "Supernatural", "code": "Supernatural"},
        {"name": "Thriller", "code": "Thriller"},
    ],
    "pl": [
        {"name": "Akcja (Action)", "code": "Action"},
        {"name": "Przygoda (Adventure)", "code": "Adventure"},
        {"name": "Komedia (Comedy)", "code": "Comedy"},
        {"name": "Dramat (Drama)", "code": "Drama"},
        {"name": "Fantasy", "code": "Fantasy"},
        {"name": "Horror", "code": "Horror"},
        {"name": "Mecha", "code": "Mecha"},
        {"name": "Muzyczny (Music)", "code": "Music"},
        {"name": "Tajemnica (Mystery)", "code": "Mystery"},
        {"name": "Psychologiczny (Psychological)", "code": "Psychological"},
        {"name": "Romantyczny (Romance)", "code": "Romance"},
        {"name": "Sci-Fi", "code": "Sci-Fi"},
        {"name": "Okruchy życia (Slice of Life)", "code": "Slice of Life"},
        {"name": "Sportowy (Sports)", "code": "Sports"},
        {"name": "Nadzwyczajny (Supernatural)", "code": "Supernatural"},
        {"name": "Thriller", "code": "Thriller"},
    ],
}


def get_ui_lang() -> str:
    val = (settings.getString("tui.ui_lang") or "en").strip().lower()
    return "pl" if val == "pl" else "en"


def apply_locale_from_ui_lang(ui_lang: str | None = None) -> str:
    """Sync FanFilm/TMDB API locale with the selected UI language."""
    import sys

    lang = ui_lang if ui_lang in ("en", "pl") else get_ui_lang()
    locale = "en-US" if lang == "en" else "pl-PL"
    try:
        settings.set("api.language", locale)
    except Exception:
        pass
    try:
        from lib.fake.fake_api import set_locale

        set_locale(locale, api=locale)
    except Exception:
        pass
    try:
        from lib.ff.tmdb import tmdb as ff_tmdb

        ff_tmdb.lang = locale
    except Exception:
        pass
    try:
        if "lib.ff.info" in sys.modules:
            sys.modules["lib.ff.info"].ffinfo.reset()
    except Exception:
        pass
    return locale


_PLACEHOLDER_RE = re.compile(r"\{\{|\}\}|\{([a-zA-Z_][a-zA-Z0-9_]*)(?::([^{}]*))?\}")


def tr(key: str, **kwargs) -> str:
    lang = get_ui_lang()
    template = STRINGS.get(lang, STRINGS["en"]).get(key) or STRINGS["en"].get(key, key)
    if not kwargs:
        return template

    def _replace(match: re.Match[str]) -> str:
        name = match.group(1)
        if name is None or name not in kwargs:
            return match.group(0)
        val = kwargs[name]
        spec = match.group(2)
        if spec is not None:
            try:
                return format(val, spec)
            except (ValueError, TypeError):
                return str(val)
        return str(val)

    return _PLACEHOLDER_RE.sub(_replace, template)


def get_genre_map() -> dict[int, str]:
    return GENRE_MAPS.get(get_ui_lang(), GENRE_MAPS["en"])


def get_anime_genres() -> list[dict[str, str]]:
    return ANIME_GENRES.get(get_ui_lang(), ANIME_GENRES["en"])


_APP_BINDING_DESC_KEYS: dict[str, str] = {
    "quit": "bind_quit",
    "command_palette": "bind_menu",
}


def localize_active_bindings(active_bindings: dict, action_to_key: dict[str, str]) -> dict:
    """Return active_bindings with translated Binding descriptions via Textual's public API."""
    from textual.binding import ActiveBinding

    key_map = {**_APP_BINDING_DESC_KEYS, **action_to_key}
    localized = {}
    for key_str, entry in active_bindings.items():
        desc_key = key_map.get(entry.binding.action)
        if desc_key is None:
            localized[key_str] = entry
            continue
        new_binding = dataclasses.replace(entry.binding, description=tr(desc_key))
        localized[key_str] = ActiveBinding(
            entry.node,
            new_binding,
            entry.enabled,
            entry.tooltip,
        )
    return localized


class LocalizedBindingsMixin:
    """Screen mixin that localizes binding descriptions via public Screen.active_bindings."""

    BINDING_DESC_KEYS: dict[str, str] = {}

    @property
    def active_bindings(self):
        return localize_active_bindings(super().active_bindings, self.BINDING_DESC_KEYS)
