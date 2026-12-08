"""Dear ImGui views and modal windows for FanFilm Desktop GUI."""

from __future__ import annotations

from typing import Any

from imgui_bundle import hello_imgui, icons_fontawesome_6 as fa, imgui

from gui import __version__
from gui.controller import GuiController
from gui.textures import PosterTextureCache
from gui.theme import (
    FontPack,
    ThemePalette,
    begin_primary_button_style,
    draw_pill,
    end_primary_button_style,
    u32,
    vec4,
)
from tui.helpers import sanitize_title
from tui.i18n import tr
from tui.trackers import dl_tracker


def render_main_window(
    ctrl: GuiController,
    textures: PosterTextureCache,
    pal: ThemePalette,
    fonts: FontPack,
) -> None:
    """Render the complete streaming dashboard and active modals."""
    if ctrl.alert_message:
        imgui.open_popup("##alert_modal")
    elif ctrl.confirm.open:
        imgui.open_popup("##confirm_modal")
    elif ctrl.settings_draft.open:
        imgui.open_popup("##settings_modal")
    elif ctrl.downloads_open:
        imgui.open_popup("##downloads_modal")
    elif ctrl.dl_modal.open:
        imgui.open_popup("##download_progress_modal")
    elif ctrl.stream.open:
        imgui.open_popup("##stream_modal")
    elif ctrl.sources.open:
        imgui.open_popup("##sources_modal")
    elif ctrl.scraping.open:
        imgui.open_popup("##scraping_modal")
    elif ctrl.drilldown.open:
        imgui.open_popup("##drilldown_modal")

    avail = imgui.get_content_region_avail()
    sidebar_w = 224.0
    inspector_w = 340.0 if (avail.x >= 980.0 and ctrl.section not in ("menu-genres", "menu-seasonal")) else 0.0

    # 1. Left navigation rail
    _render_sidebar(ctrl, pal, fonts, sidebar_w)
    imgui.same_line()

    # 2. Center column (top bar + update banner + grid/table)
    center_w = max(320.0, avail.x - sidebar_w - (inspector_w + 10.0 if inspector_w > 0 else 0.0) - 10.0)
    imgui.push_style_color(imgui.Col_.child_bg, vec4(pal.bg))
    imgui.push_style_var(imgui.StyleVar_.child_border_size, 0.0)
    if imgui.begin_child("##center_col", imgui.ImVec2(center_w, 0.0), imgui.ChildFlags_.none):
        _render_topbar(ctrl, pal, fonts)
        if ctrl.available_update and not ctrl.update_dismissed:
            _render_update_banner(ctrl, pal)
        _render_center_content(ctrl, textures, pal, fonts)
    imgui.end_child()
    imgui.pop_style_var()
    imgui.pop_style_color()

    # 3. Right showcase inspector
    if inspector_w > 0:
        imgui.same_line()
        _render_inspector(ctrl, textures, pal, fonts, inspector_w)

    # 4. Modals & corner toasts
    _render_drilldown_modal(ctrl, pal, fonts)
    _render_scraping_modal(ctrl, pal, fonts)
    _render_sources_modal(ctrl, pal, fonts)
    _render_stream_modal(ctrl, pal, fonts)
    _render_download_progress_modal(ctrl, pal, fonts)
    _render_downloads_modal(ctrl, pal, fonts)
    _render_settings_modal(ctrl, pal, fonts)
    _render_confirm_modal(ctrl, pal)
    _render_alert_modal(ctrl, pal)
    _render_toasts(ctrl, pal)


# ------------------------------------------------------------------
# Sidebar & Top Header
# ------------------------------------------------------------------


def _render_sidebar(ctrl: GuiController, pal: ThemePalette, fonts: FontPack, width: float) -> None:
    if imgui.begin_child("##sidebar", imgui.ImVec2(width, 0.0), imgui.ChildFlags_.borders):
        # Brand badge header
        dl = imgui.get_window_draw_list()
        p0 = imgui.get_cursor_screen_pos()
        badge_h = 44.0
        dl.add_rect_filled(p0, imgui.ImVec2(p0.x + width - 28.0, p0.y + badge_h), u32(pal.card), 10.0)
        accent_bar = imgui.ImVec2(p0.x + 4.0, p0.y + badge_h)
        dl.add_rect_filled(p0, accent_bar, u32(pal.primary), 10.0)

        if fonts.bold:
            imgui.push_font(fonts.bold, 0.0)
        dl.add_text(imgui.ImVec2(p0.x + 14.0, p0.y + 7.0), u32(pal.text), f"{fa.ICON_FA_FILM}  FANFILM")
        if fonts.bold:
            imgui.pop_font()
        if fonts.small:
            imgui.push_font(fonts.small, 0.0)
        dl.add_text(imgui.ImVec2(p0.x + 14.0, p0.y + 25.0), u32(pal.text_muted), f"Desktop v{__version__}")
        if fonts.small:
            imgui.pop_font()
        imgui.dummy(imgui.ImVec2(0.0, badge_h + 10.0))

        # Mode switch pill (Movies & TV / Anime)
        btn_w = (width - 34.0) * 0.5
        _render_mode_btn(ctrl, pal, f"{fa.ICON_FA_CLAPPERBOARD} {tr('type_movies')}", False, btn_w)
        imgui.same_line(spacing=6.0)
        _render_mode_btn(ctrl, pal, f"{fa.ICON_FA_DRAGON} Anime", True, btn_w)

        imgui.dummy(imgui.ImVec2(0.0, 8.0))
        imgui.text_colored(vec4(pal.text_muted), tr("nav_title").upper())
        imgui.spacing()

        nav_items = [
            ("menu-trending", fa.ICON_FA_HOUSE, tr("rpc_home")),
            ("menu-popular", fa.ICON_FA_FIRE, tr("rpc_popular")),
            ("menu-top-rated", fa.ICON_FA_STAR, tr("rpc_top_rated")),
        ]
        if ctrl.anime_mode:
            nav_items.append(("menu-seasonal", fa.ICON_FA_CALENDAR, tr("rpc_seasonal")))
        nav_items.extend([
            ("menu-genres", fa.ICON_FA_LAYER_GROUP, tr("rpc_genres")),
            ("menu-progress", fa.ICON_FA_CLOCK_ROTATE_LEFT, tr("rpc_progress")),
            ("menu-search", fa.ICON_FA_MAGNIFYING_GLASS, tr("rpc_search")),
        ])

        for sec_id, icon, label in nav_items:
            is_active = ctrl.section == sec_id or (
                sec_id == "menu-genres" and ctrl.section.startswith("genre-")
            ) or (sec_id == "menu-seasonal" and ctrl.section.startswith("seasonal-results:"))
            _sidebar_nav_button(f"{icon}   {label}", sec_id, is_active, pal, width - 28.0, lambda sid=sec_id: ctrl.select_section(sid))

        # Footer tools pushed to bottom
        footer_h = 86.0
        rem_y = imgui.get_content_region_avail().y
        if rem_y > footer_h:
            imgui.dummy(imgui.ImVec2(0.0, rem_y - footer_h))
        imgui.separator()
        imgui.spacing()

        dl_label = f"{fa.ICON_FA_DOWNLOAD}   {tr('downloads_title')}"
        if ctrl.dl_modal.active or (dl_tracker.state not in ("", "finished", "broken", "stopped")):
            dl_label += f" ({dl_tracker.percent}%)"
        _sidebar_nav_button(dl_label, "util-dl", ctrl.downloads_open, pal, width - 28.0, lambda: setattr(ctrl, "downloads_open", True))
        _sidebar_nav_button(f"{fa.ICON_FA_GEAR}   {tr('settings_title')}", "util-set", ctrl.settings_draft.open, pal, width - 28.0, ctrl.open_settings)
    imgui.end_child()


def _render_mode_btn(ctrl: GuiController, pal: ThemePalette, label: str, target_anime: bool, width: float) -> None:
    active = ctrl.anime_mode == target_anime
    if active:
        begin_primary_button_style(pal)
    if imgui.button(label, imgui.ImVec2(width, 28.0)) and not active:
        ctrl.toggle_anime_mode()
    if active:
        end_primary_button_style()


def _sidebar_nav_button(label: str, uid: str, active: bool, pal: ThemePalette, width: float, on_click) -> None:
    if active:
        imgui.push_style_color(imgui.Col_.button, vec4(pal.primary))
        imgui.push_style_color(imgui.Col_.button_hovered, vec4(pal.primary_hover))
        imgui.push_style_color(imgui.Col_.button_active, vec4(pal.primary))
    else:
        imgui.push_style_color(imgui.Col_.button, vec4((0.0, 0.0, 0.0, 0.0)))
        imgui.push_style_color(imgui.Col_.button_hovered, vec4(pal.card))
        imgui.push_style_color(imgui.Col_.button_active, vec4(pal.card_hover))

    imgui.push_style_var(imgui.StyleVar_.button_text_align, imgui.ImVec2(0.0, 0.5))
    if imgui.button(f"{label}##{uid}", imgui.ImVec2(width, 33.0)):
        on_click()
    imgui.pop_style_var()
    imgui.pop_style_color(3)


def _render_topbar(ctrl: GuiController, pal: ThemePalette, fonts: FontPack) -> None:
    if imgui.begin_child("##topbar", imgui.ImVec2(0.0, 56.0), imgui.ChildFlags_.borders):
        section_titles = {
            "menu-trending": tr("rpc_home"),
            "menu-popular": tr("rpc_popular"),
            "menu-top-rated": tr("rpc_top_rated"),
            "menu-genres": tr("rpc_genres"),
            "menu-seasonal": tr("rpc_seasonal"),
            "menu-progress": tr("rpc_progress"),
            "menu-search": tr("rpc_search"),
        }
        sec_title = ctrl.active_sub_title or section_titles.get(ctrl.section, tr("rpc_home"))

        if fonts.bold:
            imgui.push_font(fonts.bold, 0.0)
        imgui.align_text_to_frame_padding()
        imgui.text(sec_title)
        if fonts.bold:
            imgui.pop_font()

        # Search input right in header
        imgui.same_line(spacing=14.0)
        avail_x = imgui.get_content_region_avail().x
        search_w = min(290.0, max(140.0, avail_x - 320.0))
        imgui.set_next_item_width(search_w)
        if imgui.is_key_chord_pressed(imgui.Key.mod_ctrl | imgui.Key.f):
            imgui.set_keyboard_focus_here()
        submitted, new_q = imgui.input_text_with_hint(
            "##global_search",
            tr("search_placeholder"),
            ctrl.search_input,
            imgui.InputTextFlags_.enter_returns_true,
        )
        ctrl.search_input = new_q
        if submitted and ctrl.search_input.strip():
            ctrl.submit_search(ctrl.search_input)

        imgui.same_line(spacing=6.0)
        if imgui.button(f"{fa.ICON_FA_MAGNIFYING_GLASS}##search_go", imgui.ImVec2(34.0, 0.0)) and ctrl.search_input.strip():
            ctrl.submit_search(ctrl.search_input)

        # Right-aligned Filter chips & Grid/List switch
        filter_opts = [("all", tr("bind_all")), ("movie", tr("bind_movies")), ("show", tr("bind_shows"))]
        right_group_w = 285.0
        cur_x = imgui.get_cursor_pos_x()
        target_x = imgui.get_window_width() - imgui.get_style().window_padding.x - right_group_w
        if target_x > cur_x + 8.0:
            imgui.same_line()
            imgui.set_cursor_pos_x(target_x)
        else:
            imgui.same_line(spacing=10.0)

        for fkey, flabel in filter_opts:
            active = ctrl.media_filter == fkey
            if active:
                begin_primary_button_style(pal)
            if imgui.button(f"{flabel}##filt_{fkey}"):
                ctrl.media_filter = fkey
            if active:
                end_primary_button_style()
            imgui.same_line(spacing=4.0)

        # Grid / List toggle
        is_grid = ctrl.view_mode == "grid"
        if imgui.button(fa.ICON_FA_GRIP if is_grid else fa.ICON_FA_LIST, imgui.ImVec2(34.0, 0.0)):
            ctrl.view_mode = "list" if is_grid else "grid"
    imgui.end_child()


def _render_update_banner(ctrl: GuiController, pal: ThemePalette) -> None:
    info = ctrl.available_update
    imgui.push_style_color(imgui.Col_.child_bg, vec4((0.06, 0.25, 0.17, 0.90)))
    if imgui.begin_child("##update_banner", imgui.ImVec2(0.0, 44.0), imgui.ChildFlags_.borders):
        imgui.align_text_to_frame_padding()
        if ctrl.update_installed:
            imgui.text_colored(vec4(pal.green), f"{fa.ICON_FA_CIRCLE_CHECK}  {tr('update_installed')}")
        elif ctrl.update_installing:
            imgui.text(f"{fa.ICON_FA_SPINNER}  {tr('update_installing')}")
        else:
            imgui.text(f"{fa.ICON_FA_ARROW_UP_RIGHT_FROM_SQUARE}  {tr('update_available', label=info.label)}")

        if not ctrl.update_installed and not ctrl.update_installing:
            imgui.same_line()
            begin_primary_button_style(pal)
            if imgui.button(tr("btn_install_update")):
                ctrl.install_update_async()
            end_primary_button_style()
        imgui.same_line()
        if imgui.button(tr("btn_close")):
            ctrl.update_dismissed = True
    imgui.end_child()
    imgui.pop_style_color()


# ------------------------------------------------------------------
# Center Catalog / Genres / Seasonal
# ------------------------------------------------------------------


def _render_center_content(
    ctrl: GuiController,
    textures: PosterTextureCache,
    pal: ThemePalette,
    fonts: FontPack,
) -> None:
    if imgui.begin_child("##catalog_area", imgui.ImVec2(0.0, 0.0), imgui.ChildFlags_.borders):
        # Breadcrumb back button in drilldown results
        if ctrl.section.startswith("genre-") or ctrl.section.startswith("seasonal-results:"):
            target = "menu-genres" if ctrl.section.startswith("genre-") else "menu-seasonal"
            back_lbl = tr("back_to_genres") if target == "menu-genres" else tr("back_to_seasons")
            if imgui.button(f"{fa.ICON_FA_ARROW_LEFT}  {back_lbl}"):
                ctrl.select_section(target)
                imgui.end_child()
                return
            imgui.same_line()
            imgui.align_text_to_frame_padding()
            imgui.text_colored(vec4(pal.text_muted), tr("items_count", count=len(ctrl.filtered_items())))
            imgui.separator()

        if ctrl.is_loading:
            _render_centered_message(f"{fa.ICON_FA_SPINNER}  {tr('loading')}", pal, fonts)
        elif ctrl.section == "menu-genres":
            _render_genres_grid(ctrl, pal, fonts)
        elif ctrl.section == "menu-seasonal":
            _render_seasonal_grid(ctrl, pal, fonts)
        else:
            filtered = ctrl.filtered_items()
            if not filtered:
                hint = tr("no_results") if ctrl.section == "menu-search" and ctrl.current_search_query else tr("meta_empty_hint")
                _render_centered_message(hint, pal, fonts)
            elif ctrl.view_mode == "grid":
                _render_poster_grid(ctrl, filtered, textures, pal, fonts)
            else:
                _render_list_table(ctrl, filtered, pal)
    imgui.end_child()


def _render_centered_message(text: str, pal: ThemePalette, fonts: FontPack) -> None:
    avail = imgui.get_content_region_avail()
    sz = imgui.calc_text_size(text)
    imgui.set_cursor_pos(imgui.ImVec2(max(12.0, (avail.x - sz.x) * 0.5), max(40.0, avail.y * 0.42)))
    if fonts.bold:
        imgui.push_font(fonts.bold, 0.0)
    imgui.text_colored(vec4(pal.text_muted), text)
    if fonts.bold:
        imgui.pop_font()


def _render_genres_grid(ctrl: GuiController, pal: ThemePalette, fonts: FontPack) -> None:
    genres = ctrl.filtered_genres()
    avail_w = imgui.get_content_region_avail().x
    cols = max(2, int(avail_w // 210.0))
    spacing = 12.0
    card_w = (avail_w - spacing * (cols - 1)) / cols
    card_h = 74.0

    for i, g in enumerate(genres):
        if i % cols != 0:
            imgui.same_line(spacing=spacing)
        pos = imgui.get_cursor_screen_pos()
        if imgui.invisible_button(f"##genre_{i}", imgui.ImVec2(card_w, card_h)):
            ctrl.open_genre(g)
        hovered = imgui.is_item_hovered()

        dl = imgui.get_window_draw_list()
        bg = pal.card_hover if hovered else pal.card
        bcol = pal.secondary if hovered else pal.border
        p_max = imgui.ImVec2(pos.x + card_w, pos.y + card_h)
        dl.add_rect_filled(pos, p_max, u32(bg), 10.0)
        dl.add_rect(pos, p_max, u32(bcol), 10.0, 1.5 if hovered else 1.0)

        name = sanitize_title(g.get("name", tr("unknown")))
        types = []
        if g.get("movie_id"):
            types.append(tr("type_movies"))
        if g.get("show_id"):
            types.append(tr("type_shows"))
        sub = " + ".join(types) if types else "Anime"

        if fonts.bold:
            imgui.push_font(fonts.bold, 0.0)
        dl.add_text(imgui.ImVec2(pos.x + 14.0, pos.y + 15.0), u32(pal.text), name[:28])
        if fonts.bold:
            imgui.pop_font()
        if fonts.small:
            imgui.push_font(fonts.small, 0.0)
        dl.add_text(imgui.ImVec2(pos.x + 14.0, pos.y + 42.0), u32(pal.text_muted), sub)
        if fonts.small:
            imgui.pop_font()


def _render_seasonal_grid(ctrl: GuiController, pal: ThemePalette, fonts: FontPack) -> None:
    if imgui.button(f"{fa.ICON_FA_CHEVRON_LEFT}  {ctrl.seasonal_year - 1}"):
        ctrl.change_seasonal_year(-1)
    imgui.same_line()
    if fonts.title:
        imgui.push_font(fonts.title, 0.0)
    imgui.text(str(ctrl.seasonal_year))
    if fonts.title:
        imgui.pop_font()
    imgui.same_line()
    if imgui.button(f"{ctrl.seasonal_year + 1}  {fa.ICON_FA_CHEVRON_RIGHT}"):
        ctrl.change_seasonal_year(1)

    imgui.spacing()
    imgui.separator()
    imgui.spacing()

    avail_w = imgui.get_content_region_avail().x
    cols = min(4, max(2, int(avail_w // 210.0)))
    spacing = 14.0
    card_w = (avail_w - spacing * (cols - 1)) / cols
    card_h = 110.0

    for i, sc in enumerate(ctrl.seasons_list):
        if i % cols != 0:
            imgui.same_line(spacing=spacing)
        pos = imgui.get_cursor_screen_pos()
        if imgui.invisible_button(f"##season_{i}", imgui.ImVec2(card_w, card_h)):
            ctrl.open_seasonal_results(sc["code"], sc["year"])
        hovered = imgui.is_item_hovered()

        dl = imgui.get_window_draw_list()
        p_max = imgui.ImVec2(pos.x + card_w, pos.y + card_h)
        dl.add_rect_filled(pos, p_max, u32(pal.card_hover if hovered else pal.card), 12.0)
        dl.add_rect(pos, p_max, u32(pal.primary if hovered else pal.border), 12.0, 1.5 if hovered else 1.0)

        if fonts.title:
            imgui.push_font(fonts.title, 0.0)
        dl.add_text(imgui.ImVec2(pos.x + 18.0, pos.y + 24.0), u32(pal.text), sc["name"])
        if fonts.title:
            imgui.pop_font()
        dl.add_text(imgui.ImVec2(pos.x + 18.0, pos.y + 62.0), u32(pal.secondary), str(sc["year"]))


def _render_poster_grid(
    ctrl: GuiController,
    filtered: list[tuple[int, Any]],
    textures: PosterTextureCache,
    pal: ThemePalette,
    fonts: FontPack,
) -> None:
    avail_w = imgui.get_content_region_avail().x
    cols = max(2, int((avail_w - 6.0) // 176.0))
    spacing = 14.0
    card_w = (avail_w - 8.0 - spacing * (cols - 1)) / cols
    poster_h = card_w * 1.44
    footer_h = 56.0
    card_h = poster_h + footer_h

    for grid_pos, (orig_idx, item) in enumerate(filtered):
        if grid_pos % cols != 0:
            imgui.same_line(spacing=spacing)

        pos = imgui.get_cursor_screen_pos()
        is_selected = ctrl.selected_idx == orig_idx

        clicked = imgui.invisible_button(f"##card_{orig_idx}", imgui.ImVec2(card_w, card_h))
        hovered = imgui.is_item_hovered()
        dbl_clicked = hovered and imgui.is_mouse_double_clicked(imgui.MouseButton_.left)

        if clicked:
            ctrl.selected_idx = orig_idx
            ctrl.selected_item = item
        if dbl_clicked:
            ctrl.open_item(item)

        dl = imgui.get_window_draw_list()
        p_max = imgui.ImVec2(pos.x + card_w, pos.y + card_h)
        bg = pal.card_hover if (hovered or is_selected) else pal.card
        border_col = pal.primary if is_selected else (pal.secondary if hovered else pal.border)
        border_w = 2.0 if (is_selected or hovered) else 1.0

        dl.add_rect_filled(pos, p_max, u32(bg), 10.0)

        # Poster image area
        img_min = imgui.ImVec2(pos.x + 1.0, pos.y + 1.0)
        img_max = imgui.ImVec2(pos.x + card_w - 1.0, pos.y + poster_h)
        poster_url = item.getArt("poster") if hasattr(item, "getArt") else ""
        tex = textures.get(poster_url) if poster_url else None
        if tex and tex.texture_id:
            dl.add_image_rounded(
                imgui.ImTextureRef(tex.texture_id),
                img_min,
                img_max,
                imgui.ImVec2(0.0, 0.0),
                imgui.ImVec2(1.0, 1.0),
                0xFFFFFFFF,
                9.0,
                imgui.ImDrawFlags_.round_top,
            )
        else:
            dl.add_rect_filled(img_min, img_max, u32(pal.surface), 9.0, imgui.ImDrawFlags_.round_top)
            icon_txt = fa.ICON_FA_FILM
            tsz = imgui.calc_text_size(icon_txt)
            dl.add_text(
                imgui.ImVec2(img_min.x + (card_w - tsz.x) * 0.5, img_min.y + (poster_h - tsz.y) * 0.5),
                u32(pal.text_muted),
                icon_txt,
            )

        # Badges overlaid cleanly on poster corners
        is_anilist = getattr(item, "is_anilist", False)
        is_movie = hasattr(item, "ref") and item.ref.is_movie
        kind_txt = "ANIME" if is_anilist else (tr("type_movie").upper() if is_movie else tr("type_show").upper())
        kind_bg = pal.purple if is_anilist else (pal.primary if is_movie else (0.01, 0.52, 0.78, 0.92))

        if fonts.small:
            imgui.push_font(fonts.small, 0.0)
        draw_pill(dl, imgui.ImVec2(pos.x + 7.0, pos.y + 7.0), kind_txt, kind_bg, pal.text, pad_x=6.0, pad_y=2.0, rounding=5.0)

        vtag = item.getVideoInfoTag()
        rval = vtag.getRating() if hasattr(vtag, "getRating") else 0.0
        if rval:
            rtxt = f"{fa.ICON_FA_STAR} {rval:.1f}"
            rw = imgui.calc_text_size(rtxt).x + 12.0
            draw_pill(dl, imgui.ImVec2(pos.x + card_w - rw - 7.0, pos.y + 7.0), rtxt, pal.gold, (0.05, 0.05, 0.08, 1.0), pad_x=6.0, pad_y=2.0, rounding=5.0)
        if fonts.small:
            imgui.pop_font()

        # Title + year/progress footer
        title_txt = ctrl.get_display_title(orig_idx, item)
        max_txt_w = card_w - 16.0
        dl.push_clip_rect(imgui.ImVec2(pos.x + 8.0, pos.y + poster_h + 6.0), imgui.ImVec2(pos.x + card_w - 8.0, pos.y + card_h - 4.0), True)
        if fonts.bold:
            imgui.push_font(fonts.bold, 0.0)
        dl.add_text(imgui.ImVec2(pos.x + 8.0, pos.y + poster_h + 7.0), u32(pal.text), _fit_text(title_txt, max_txt_w))
        if fonts.bold:
            imgui.pop_font()
        if fonts.small:
            imgui.push_font(fonts.small, 0.0)
        sub_txt = f"{item.year or '????'}  |  {ctrl.get_genre_string(item)}"
        dl.add_text(imgui.ImVec2(pos.x + 8.0, pos.y + poster_h + 29.0), u32(pal.text_muted), _fit_text(sub_txt, max_txt_w))
        if fonts.small:
            imgui.pop_font()
        dl.pop_clip_rect()

        dl.add_rect(pos, p_max, u32(border_col), 10.0, border_w)

    # Infinite scroll trigger & Load More button
    imgui.spacing()
    if ctrl.has_more:
        scroll_y = imgui.get_scroll_y()
        scroll_max = imgui.get_scroll_max_y()
        if scroll_max > 0 and scroll_y >= scroll_max - 180.0 and not ctrl.is_loading_more:
            ctrl.load_next_page()
        if ctrl.is_loading_more:
            imgui.text_colored(vec4(pal.text_muted), f"{fa.ICON_FA_SPINNER}  {tr('loading')}")
        elif imgui.button(f"{fa.ICON_FA_PLUS}  {tr('load_more')}", imgui.ImVec2(-1.0, 34.0)):
            ctrl.load_next_page()


def _render_list_table(ctrl: GuiController, filtered: list[tuple[int, Any]], pal: ThemePalette) -> None:
    flags = (
        imgui.TableFlags_.row_bg
        | imgui.TableFlags_.borders_inner_h
        | imgui.TableFlags_.resizable
        | imgui.TableFlags_.sizing_stretch_prop
    )
    if imgui.begin_table("##catalog_table", 4, flags):
        imgui.table_setup_column(tr("col_title"), imgui.TableColumnFlags_.width_stretch, 0.50)
        imgui.table_setup_column(tr("col_genre"), imgui.TableColumnFlags_.width_stretch, 0.28)
        imgui.table_setup_column(tr("col_year"), imgui.TableColumnFlags_.width_fixed, 64.0)
        imgui.table_setup_column(tr("col_type"), imgui.TableColumnFlags_.width_fixed, 90.0)
        imgui.table_headers_row()

        for orig_idx, item in filtered:
            imgui.table_next_row()
            imgui.table_set_column_index(0)
            selected = ctrl.selected_idx == orig_idx
            clicked, _ = imgui.selectable(
                f"{ctrl.get_display_title(orig_idx, item)}##row_{orig_idx}",
                selected,
                imgui.SelectableFlags_.span_all_columns | imgui.SelectableFlags_.allow_double_click,
            )
            if clicked:
                ctrl.selected_idx = orig_idx
                ctrl.selected_item = item
                if imgui.is_mouse_double_clicked(imgui.MouseButton_.left):
                    ctrl.open_item(item)

            imgui.table_set_column_index(1)
            imgui.text_colored(vec4(pal.text_muted), ctrl.get_genre_string(item))
            imgui.table_set_column_index(2)
            imgui.text(str(item.year or "????"))
            imgui.table_set_column_index(3)
            itype = tr("type_movie") if item.ref.is_movie else tr("type_show")
            if item.ref.is_episode:
                itype = tr("type_episode")
            imgui.text_colored(vec4(pal.secondary), itype)
        imgui.end_table()


def _fit_text(text: str, max_w: float) -> str:
    if max_w <= 10.0 or imgui.calc_text_size(text).x <= max_w:
        return text
    ell = "..."
    lo, hi = 0, len(text)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if imgui.calc_text_size(text[:mid] + ell).x <= max_w:
            lo = mid
        else:
            hi = mid - 1
    return text[:lo] + ell


# ------------------------------------------------------------------
# Right Showcase Inspector
# ------------------------------------------------------------------


def _render_inspector(
    ctrl: GuiController,
    textures: PosterTextureCache,
    pal: ThemePalette,
    fonts: FontPack,
    width: float,
) -> None:
    if imgui.begin_child("##inspector", imgui.ImVec2(width, 0.0), imgui.ChildFlags_.borders):
        item = ctrl.selected_item
        if not item:
            _render_centered_message(tr("meta_empty_hint"), pal, fonts)
            imgui.end_child()
            return

        poster_url = item.getArt("poster") if hasattr(item, "getArt") else ""
        tex = textures.get(poster_url) if poster_url else None
        img_w = min(210.0, width - 40.0)
        img_h = img_w * 1.42
        pad_x = max(0.0, (width - 28.0 - img_w) * 0.5)
        imgui.set_cursor_pos_x(imgui.get_cursor_pos_x() + pad_x)
        p0 = imgui.get_cursor_screen_pos()
        dl = imgui.get_window_draw_list()
        p1 = imgui.ImVec2(p0.x + img_w, p0.y + img_h)

        if tex and tex.texture_id:
            dl.add_image_rounded(
                imgui.ImTextureRef(tex.texture_id),
                p0,
                p1,
                imgui.ImVec2(0.0, 0.0),
                imgui.ImVec2(1.0, 1.0),
                0xFFFFFFFF,
                12.0,
            )
            dl.add_rect(p0, p1, u32(pal.border), 12.0)
        else:
            dl.add_rect_filled(p0, p1, u32(pal.card), 12.0)
            dl.add_rect(p0, p1, u32(pal.border), 12.0)
            ntxt = tr("no_poster")
            tsz = imgui.calc_text_size(ntxt)
            dl.add_text(imgui.ImVec2(p0.x + (img_w - tsz.x) * 0.5, p0.y + (img_h - tsz.y) * 0.5), u32(pal.text_muted), ntxt)
        imgui.dummy(imgui.ImVec2(img_w, img_h + 6.0))

        # Title & badges
        title = sanitize_title(item.title)
        if fonts.title:
            imgui.push_font(fonts.title, 0.0)
        imgui.push_text_wrap_pos(0.0)
        imgui.text(title)
        imgui.pop_text_wrap_pos()
        if fonts.title:
            imgui.pop_font()

        vtag = item.getVideoInfoTag()
        rval = vtag.getRating() if hasattr(vtag, "getRating") else 0.0
        year = str(item.year or (vtag.getYear() if hasattr(vtag, "getYear") else "") or "????")
        is_anilist = getattr(item, "is_anilist", False)
        is_movie = hasattr(item, "ref") and item.ref.is_movie
        is_ep = hasattr(item, "ref") and item.ref.is_episode
        kind_txt = "ANIME" if is_anilist else (tr("type_episode") if is_ep else (tr("type_movie") if is_movie else tr("type_show")))

        bpos = imgui.get_cursor_screen_pos()
        if fonts.small:
            imgui.push_font(fonts.small, 0.0)
        bx = bpos.x
        if rval:
            bx += draw_pill(dl, imgui.ImVec2(bx, bpos.y), f"{fa.ICON_FA_STAR} {rval:.1f}/10", pal.gold, (0.06, 0.06, 0.09, 1.0)) + 6.0
        bx += draw_pill(dl, imgui.ImVec2(bx, bpos.y), year, pal.card_hover, pal.text) + 6.0
        draw_pill(dl, imgui.ImVec2(bx, bpos.y), kind_txt.upper(), pal.purple if is_anilist else pal.primary, pal.text)
        if fonts.small:
            imgui.pop_font()
        imgui.dummy(imgui.ImVec2(0.0, 28.0))

        imgui.text_colored(vec4(pal.secondary), f"{tr('label_genre')} {ctrl.get_genre_string(item)}")
        imgui.spacing()

        # Primary CTA button
        cta_label = f"{fa.ICON_FA_PLAY}  {tr('watch_action')}" if (is_movie or is_ep) else f"{fa.ICON_FA_LIST}  {tr('seasons_action')}"
        begin_primary_button_style(pal)
        if imgui.button(cta_label, imgui.ImVec2(-1.0, 38.0)):
            ctrl.open_item(item)
        end_primary_button_style()

        if ctrl.section == "menu-progress":
            imgui.spacing()
            if imgui.button(f"{fa.ICON_FA_TRASH}  {tr('bind_delete')}", imgui.ImVec2(-1.0, 32.0)):
                ctrl.request_delete_progress(item)

        imgui.spacing()
        imgui.separator()
        imgui.spacing()

        imgui.text_colored(vec4(pal.text_muted), tr("meta_synopsis").upper())
        if imgui.begin_child("##synopsis_scroll", imgui.ImVec2(0.0, 0.0), imgui.ChildFlags_.none):
            plot = vtag.getPlot() if hasattr(vtag, "getPlot") else ""
            imgui.push_text_wrap_pos(0.0)
            imgui.text(plot or tr("no_description"))
            imgui.pop_text_wrap_pos()
        imgui.end_child()
    imgui.end_child()


# ------------------------------------------------------------------
# Modals (Seasons/Episodes, Scraping, Sources, Streaming, Downloads, Settings)
# ------------------------------------------------------------------


def _center_next_modal(w: float, h: float) -> None:
    vp = imgui.get_main_viewport()
    imgui.set_next_window_pos(imgui.ImVec2(vp.work_pos.x + vp.work_size.x * 0.5, vp.work_pos.y + vp.work_size.y * 0.5), imgui.Cond_.appearing, imgui.ImVec2(0.5, 0.5))
    imgui.set_next_window_size(imgui.ImVec2(w, h), imgui.Cond_.appearing)


def _render_drilldown_modal(ctrl: GuiController, pal: ThemePalette, fonts: FontPack) -> None:
    dd = ctrl.drilldown
    _center_next_modal(780.0, 520.0)
    opened, p_open = imgui.begin_popup_modal("##drilldown_modal", dd.open, imgui.WindowFlags_.no_title_bar)
    if not opened:
        return
    if not p_open or imgui.is_key_pressed(imgui.Key.escape):
        dd.open = False
        imgui.close_current_popup()
        imgui.end_popup()
        return

    title = sanitize_title(dd.show_item.title) if dd.show_item else ""
    if fonts.title:
        imgui.push_font(fonts.title, 0.0)
    imgui.text(f"{fa.ICON_FA_TV}  {title}")
    if fonts.title:
        imgui.pop_font()
    imgui.same_line(imgui.get_window_width() - imgui.get_style().window_padding.x - 90.0)
    if imgui.button(tr("btn_close"), imgui.ImVec2(86.0, 0.0)):
        dd.open = False
        imgui.close_current_popup()
        imgui.end_popup()
        return
    imgui.separator()

    if dd.error:
        imgui.text_colored(vec4(pal.red), dd.error)
    elif dd.loading_seasons:
        imgui.text_colored(vec4(pal.text_muted), f"{fa.ICON_FA_SPINNER}  {tr('loading')}")
    else:
        avail_h = imgui.get_content_region_avail().y
        if not dd.is_anilist and dd.seasons:
            if imgui.begin_child("##seasons_col", imgui.ImVec2(190.0, avail_h), imgui.ChildFlags_.borders):
                for idx, s in enumerate(dd.seasons):
                    sel = idx == dd.selected_season_idx
                    if sel:
                        begin_primary_button_style(pal)
                    if imgui.button(f"{tr('season_label', season=s.season)}##s_{idx}", imgui.ImVec2(-1.0, 34.0)):
                        ctrl.load_season_episodes(idx)
                    if sel:
                        end_primary_button_style()
            imgui.end_child()
            imgui.same_line()

        if imgui.begin_child("##episodes_col", imgui.ImVec2(0.0, avail_h), imgui.ChildFlags_.borders):
            if dd.loading_episodes:
                imgui.text_colored(vec4(pal.text_muted), f"{fa.ICON_FA_SPINNER}  {tr('loading')}")
            elif not dd.episodes:
                imgui.text_colored(vec4(pal.text_muted), tr("no_episodes"))
            else:
                if len(dd.episodes) > 1:
                    if imgui.button(f"{fa.ICON_FA_DOWNLOAD}  {tr('download_season')}", imgui.ImVec2(-1.0, 32.0)):
                        ctrl.download_episode_batch(0)
                    imgui.spacing()

                for idx, ep in enumerate(dd.episodes):
                    ep_num = getattr(ep, "episode", idx + 1)
                    ep_title = sanitize_title(getattr(ep, "title", "")) or tr("episode_fallback", episode=ep_num)
                    row_lbl = f"E{ep_num:02d}  -  {ep_title}"

                    row_w = imgui.get_content_region_avail().x
                    dl_btn_w = 105.0
                    play_btn_w = 95.0
                    text_w = max(120.0, row_w - dl_btn_w - play_btn_w - 20.0)
                    imgui.align_text_to_frame_padding()
                    imgui.text(_fit_text(row_lbl, text_w))
                    imgui.same_line(row_w - dl_btn_w - play_btn_w - 8.0)

                    begin_primary_button_style(pal)
                    if imgui.button(f"{fa.ICON_FA_PLAY} {tr('watch_action')}##ep_p_{idx}", imgui.ImVec2(play_btn_w, 0.0)):
                        ctrl.start_scraping(ep, [ep])
                    end_primary_button_style()
                    imgui.same_line(spacing=6.0)
                    if imgui.button(f"{fa.ICON_FA_DOWNLOAD}##ep_d_{idx}", imgui.ImVec2(dl_btn_w, 0.0)):
                        ctrl.download_episode_batch(idx)
                    imgui.separator()
        imgui.end_child()
    imgui.end_popup()


def _render_scraping_modal(ctrl: GuiController, pal: ThemePalette, fonts: FontPack) -> None:
    sc = ctrl.scraping
    _center_next_modal(560.0, 230.0)
    opened, _ = imgui.begin_popup_modal("##scraping_modal", sc.open, imgui.WindowFlags_.no_title_bar | imgui.WindowFlags_.no_resize)
    if not opened:
        return
    if not sc.open:
        imgui.close_current_popup()
        imgui.end_popup()
        return

    item_title = sanitize_title(sc.item.title) if sc.item else ""
    if fonts.bold:
        imgui.push_font(fonts.bold, 0.0)
    imgui.text(tr("scraping_title", title=item_title))
    if fonts.bold:
        imgui.pop_font()
    imgui.spacing()

    pct = sc.dialog.percent / 100.0
    imgui.progress_bar(pct, imgui.ImVec2(-1.0, 26.0), f"{sc.dialog.percent}%")
    imgui.text(tr("scraping_done", percent=sc.dialog.percent))

    provs = sc.dialog.providers
    if provs:
        txt = tr("scraping_active_plugins", count=len(provs)) + " " + ", ".join(provs[:10])
        if len(provs) > 10:
            txt += "..."
        imgui.push_text_wrap_pos(0.0)
        imgui.text_colored(vec4(pal.secondary), txt)
        imgui.pop_text_wrap_pos()

    imgui.spacing()
    if imgui.button(tr("btn_cancel"), imgui.ImVec2(140.0, 32.0)):
        ctrl.cancel_scraping()
        imgui.close_current_popup()
    imgui.end_popup()


def _render_sources_modal(ctrl: GuiController, pal: ThemePalette, fonts: FontPack) -> None:
    st = ctrl.sources
    _center_next_modal(960.0, 620.0)
    opened, p_open = imgui.begin_popup_modal("##sources_modal", st.open, imgui.WindowFlags_.no_title_bar)
    if not opened:
        return
    if not p_open or imgui.is_key_pressed(imgui.Key.escape):
        st.open = False
        imgui.close_current_popup()
        imgui.end_popup()
        return

    # Header + close
    title = sanitize_title(st.item.title) if st.item else tr("source_select_title")
    if fonts.title:
        imgui.push_font(fonts.title, 0.0)
    imgui.text(f"{fa.ICON_FA_SERVER}  {title}")
    if fonts.title:
        imgui.pop_font()
    imgui.same_line(imgui.get_window_width() - imgui.get_style().window_padding.x - 90.0)
    if imgui.button(tr("btn_close"), imgui.ImVec2(86.0, 0.0)):
        st.open = False
        imgui.close_current_popup()
        imgui.end_popup()
        return

    # Filter & Sort toolbar
    for tkey, tlbl in (("all", tr("bind_tab_all")), ("torrents", tr("bind_tab_torrents")), ("web", tr("bind_tab_web"))):
        active = st.type_filter == tkey
        if active:
            begin_primary_button_style(pal)
        if imgui.button(tlbl):
            st.type_filter = tkey
            st.selected_idx = 0
        if active:
            end_primary_button_style()
        imgui.same_line(spacing=6.0)

    q_cycles = ("all", "1080p+", "720p+")
    if imgui.button(f"{tr('bind_quality')}: {st.quality_filter.upper()}"):
        st.quality_filter = q_cycles[(q_cycles.index(st.quality_filter) + 1) % len(q_cycles)]
        st.selected_idx = 0
    imgui.same_line(spacing=6.0)

    l_cycles = ("all", "pl", "en")
    if imgui.button(f"{tr('bind_lang')}: {st.lang_filter.upper()}"):
        st.lang_filter = l_cycles[(l_cycles.index(st.lang_filter) + 1) % len(l_cycles)]
        st.selected_idx = 0
    imgui.same_line(spacing=6.0)

    if st.type_filter == "torrents":
        s_cycles = ("default", "seeds", "size")
        s_lbl = {"default": tr("sort_recommended"), "seeds": tr("sort_seeds"), "size": tr("sort_size")}[st.sort_mode]
        if imgui.button(s_lbl):
            st.sort_mode = s_cycles[(s_cycles.index(st.sort_mode) + 1) % len(s_cycles)]
        imgui.same_line(spacing=6.0)

    if st.statuses and imgui.button(tr("scraper_diag_btn")):
        st.show_diag = not st.show_diag

    imgui.separator()

    filtered = ctrl.get_filtered_sources()
    avail = imgui.get_content_region_avail()
    left_w = avail.x * 0.65

    if st.show_diag:
        _render_scraper_status_table(st.statuses, pal, avail.y - 44.0)
        if imgui.button(tr("btn_back")):
            st.show_diag = False
        imgui.end_popup()
        return

    if imgui.begin_child("##sources_list_col", imgui.ImVec2(left_w, avail.y), imgui.ChildFlags_.borders):
        flags = imgui.TableFlags_.row_bg | imgui.TableFlags_.borders_inner_h | imgui.TableFlags_.sizing_stretch_prop
        if imgui.begin_table("##sources_tbl", 4, flags):
            imgui.table_setup_column(tr("col_provider_type"), imgui.TableColumnFlags_.width_stretch, 0.30)
            imgui.table_setup_column(tr("col_quality"), imgui.TableColumnFlags_.width_fixed, 74.0)
            imgui.table_setup_column(tr("col_lang"), imgui.TableColumnFlags_.width_fixed, 54.0)
            imgui.table_setup_column(tr("col_info"), imgui.TableColumnFlags_.width_stretch, 0.50)
            imgui.table_headers_row()

            for idx, s in enumerate(filtered):
                imgui.table_next_row()
                imgui.table_set_column_index(0)
                is_tor = bool(s.meta.get("local") or "magnet:" in s.url.lower() or "torrentio" in s.provider.lower())
                tag = "[P2P] " if is_tor else "[WEB] "
                sel = idx == st.selected_idx
                clicked, _ = imgui.selectable(
                    f"{tag}{s.provider}##src_{idx}",
                    sel,
                    imgui.SelectableFlags_.span_all_columns | imgui.SelectableFlags_.allow_double_click,
                )
                if clicked:
                    st.selected_idx = idx
                    if imgui.is_mouse_double_clicked(imgui.MouseButton_.left):
                        ctrl.start_stream(s)
                imgui.table_set_column_index(1)
                imgui.text_colored(vec4(pal.green if is_tor else pal.secondary), s.meta.get("quality", "UNK"))
                imgui.table_set_column_index(2)
                imgui.text(s.meta.get("language", "en").upper())
                imgui.table_set_column_index(3)
                imgui.text_colored(vec4(pal.text_muted), s.meta.get("info", ""))
            imgui.end_table()
    imgui.end_child()

    imgui.same_line()
    if imgui.begin_child("##sources_detail_col", imgui.ImVec2(0.0, avail.y), imgui.ChildFlags_.borders):
        if not filtered:
            imgui.text_colored(vec4(pal.text_muted), tr("no_matching_sources"))
        else:
            st.selected_idx = min(st.selected_idx, len(filtered) - 1)
            cur = filtered[st.selected_idx]
            if fonts.bold:
                imgui.push_font(fonts.bold, 0.0)
            imgui.text_colored(vec4(pal.secondary), tr("detail_title"))
            if fonts.bold:
                imgui.pop_font()
            imgui.separator()
            imgui.spacing()

            fn = cur.meta.get("filename") or cur.meta.get("info") or tr("no_filename")
            imgui.text_colored(vec4(pal.text_muted), tr("detail_filename_label"))
            imgui.push_text_wrap_pos(0.0)
            imgui.text(fn)
            imgui.pop_text_wrap_pos()
            imgui.spacing()

            imgui.text(f"{tr('detail_quality_label')}  {cur.meta.get('quality', 'UNK')}")
            imgui.text(f"{tr('detail_lang_label')}  {cur.meta.get('language', 'EN').upper()}")
            imgui.text(f"{tr('detail_provider_label')}  {cur.provider}")
            imgui.text(f"{tr('detail_hosting_label')}  {cur.hosting.upper()}")
            imgui.spacing()

            begin_primary_button_style(pal)
            if imgui.button(f"{fa.ICON_FA_PLAY}  {tr('bind_stream_mpv')}", imgui.ImVec2(-1.0, 38.0)):
                ctrl.start_stream(cur)
            end_primary_button_style()
            imgui.spacing()
            if imgui.button(f"{fa.ICON_FA_DOWNLOAD}  {tr('bind_download')}", imgui.ImVec2(-1.0, 34.0)):
                cands = [cur] + [x for x in filtered if x != cur]
                ctrl.start_download(cands, st.queue or [cur.ffitem])
    imgui.end_child()
    imgui.end_popup()


def _render_scraper_status_table(statuses: dict[str, Any], pal: ThemePalette, height: float) -> None:
    if imgui.begin_child("##diag_child", imgui.ImVec2(0.0, height), imgui.ChildFlags_.borders):
        if imgui.begin_table("##diag_tbl", 2, imgui.TableFlags_.row_bg | imgui.TableFlags_.borders_inner_h | imgui.TableFlags_.sizing_stretch_prop):
            imgui.table_setup_column(tr("col_scraper"), imgui.TableColumnFlags_.width_stretch, 0.35)
            imgui.table_setup_column(tr("col_status_err"), imgui.TableColumnFlags_.width_stretch, 0.65)
            imgui.table_headers_row()
            for name, status in sorted(statuses.items()):
                s_str = str(status)
                imgui.table_next_row()
                imgui.table_set_column_index(0)
                imgui.text(name)
                imgui.table_set_column_index(1)
                col = pal.green if "OK" in s_str else (pal.red if any(w in s_str.lower() for w in ("error", "błąd", "exception", "failed")) else pal.text_muted)
                imgui.text_colored(vec4(col), s_str)
            imgui.end_table()
    imgui.end_child()


def _render_stream_modal(ctrl: GuiController, pal: ThemePalette, fonts: FontPack) -> None:
    st = ctrl.stream
    _center_next_modal(540.0, 195.0)
    opened, _ = imgui.begin_popup_modal("##stream_modal", st.open, imgui.WindowFlags_.no_title_bar | imgui.WindowFlags_.no_resize)
    if not opened:
        return
    if not st.open:
        imgui.close_current_popup()
        imgui.end_popup()
        return

    if fonts.bold:
        imgui.push_font(fonts.bold, 0.0)
    imgui.text(f"{fa.ICON_FA_PLAY}  {st.status_text}")
    if fonts.bold:
        imgui.pop_font()
    imgui.spacing()
    imgui.progress_bar(st.progress, imgui.ImVec2(-1.0, 26.0))
    imgui.spacing()
    if not st.playing_in_mpv and imgui.button(tr("btn_cancel"), imgui.ImVec2(140.0, 32.0)):
        ctrl.cancel_stream()
        imgui.close_current_popup()
    imgui.end_popup()


def _render_download_progress_modal(ctrl: GuiController, pal: ThemePalette, fonts: FontPack) -> None:
    dm = ctrl.dl_modal
    _center_next_modal(560.0, 210.0)
    opened, _ = imgui.begin_popup_modal("##download_progress_modal", dm.open, imgui.WindowFlags_.no_title_bar | imgui.WindowFlags_.no_resize)
    if not opened:
        return
    if not dm.open:
        imgui.close_current_popup()
        imgui.end_popup()
        return

    if fonts.bold:
        imgui.push_font(fonts.bold, 0.0)
    imgui.text(tr("dl_file_label", filename=dl_tracker.filename))
    if fonts.bold:
        imgui.pop_font()
    imgui.spacing()
    imgui.progress_bar(dl_tracker.percent / 100.0, imgui.ImVec2(-1.0, 26.0), f"{dl_tracker.percent}%")
    speed_str = tr("dl_speed", speed=dl_tracker.speed) if dl_tracker.state == "running" else ""
    imgui.text(tr("dl_state_label", state=dl_tracker.state, speed_str=speed_str))
    if dm.total_queue > 1:
        imgui.text_colored(vec4(pal.secondary), tr("dl_queue_ep", current=dm.current_idx + 1, total=dm.total_queue))
    imgui.end_popup()


def _render_downloads_modal(ctrl: GuiController, pal: ThemePalette, fonts: FontPack) -> None:
    _center_next_modal(760.0, 480.0)
    opened, p_open = imgui.begin_popup_modal("##downloads_modal", ctrl.downloads_open, imgui.WindowFlags_.no_title_bar)
    if not opened:
        return
    if not p_open or imgui.is_key_pressed(imgui.Key.escape):
        ctrl.downloads_open = False
        imgui.close_current_popup()
        imgui.end_popup()
        return

    if fonts.title:
        imgui.push_font(fonts.title, 0.0)
    imgui.text(f"{fa.ICON_FA_DOWNLOAD}  {tr('downloads_title')}")
    if fonts.title:
        imgui.pop_font()
    imgui.same_line(imgui.get_window_width() - imgui.get_style().window_padding.x - 90.0)
    if imgui.button(tr("btn_close"), imgui.ImVec2(86.0, 0.0)):
        ctrl.downloads_open = False
        imgui.close_current_popup()
        imgui.end_popup()
        return
    imgui.separator()

    if imgui.begin_table("##dl_hist_tbl", 4, imgui.TableFlags_.row_bg | imgui.TableFlags_.borders_inner_h | imgui.TableFlags_.sizing_stretch_prop):
        imgui.table_setup_column(tr("col_file"), imgui.TableColumnFlags_.width_stretch, 0.50)
        imgui.table_setup_column(tr("col_status"), imgui.TableColumnFlags_.width_fixed, 120.0)
        imgui.table_setup_column(tr("col_progress"), imgui.TableColumnFlags_.width_fixed, 80.0)
        imgui.table_setup_column(tr("col_speed"), imgui.TableColumnFlags_.width_fixed, 100.0)
        imgui.table_headers_row()

        if dl_tracker.state not in ("finished", "broken", "stopped", "") and dl_tracker.filename:
            imgui.table_next_row()
            imgui.table_set_column_index(0); imgui.text(dl_tracker.filename)
            imgui.table_set_column_index(1); imgui.text_colored(vec4(pal.gold), dl_tracker.state)
            imgui.table_set_column_index(2); imgui.text(f"{dl_tracker.percent}%")
            imgui.table_set_column_index(3); imgui.text(f"{dl_tracker.speed} MB/s")

        for item in dl_tracker.history:
            imgui.table_next_row()
            st = item.get("state", "")
            col = pal.green if st == "finished" else (pal.red if st in ("broken", "error") else pal.text)
            imgui.table_set_column_index(0); imgui.text(str(item.get("filename", "")))
            imgui.table_set_column_index(1); imgui.text_colored(vec4(col), st)
            imgui.table_set_column_index(2); imgui.text(f"{item.get('percent', 0)}%")
            imgui.table_set_column_index(3); imgui.text(f"{item.get('speed', '0')} MB/s")
        imgui.end_table()

    imgui.end_popup()


def _render_settings_modal(ctrl: GuiController, pal: ThemePalette, fonts: FontPack) -> None:
    s = ctrl.settings_draft
    _center_next_modal(720.0, 560.0)
    opened, p_open = imgui.begin_popup_modal("##settings_modal", s.open, imgui.WindowFlags_.no_title_bar)
    if not opened:
        return
    if not p_open or imgui.is_key_pressed(imgui.Key.escape):
        s.open = False
        imgui.close_current_popup()
        imgui.end_popup()
        return

    if fonts.title:
        imgui.push_font(fonts.title, 0.0)
    imgui.text(f"{fa.ICON_FA_GEAR}  {tr('settings_title')}")
    if fonts.title:
        imgui.pop_font()
    imgui.text_colored(vec4(pal.text_muted), tr("settings_hint"))
    imgui.separator()

    body_h = imgui.get_content_region_avail().y - 48.0
    if imgui.begin_child("##settings_tabs_area", imgui.ImVec2(0.0, body_h), imgui.ChildFlags_.none):
        if imgui.begin_tab_bar("##settings_tabs"):
            # General
            if imgui.begin_tab_item(tr("tab_general"))[0]:
                imgui.spacing()
                lang_opts = [("en", "English"), ("pl", "Polski")]
                s.ui_lang = _combo_val(tr("set_ui_lang"), s.ui_lang, lang_opts)

                plang_opts = [("Polish", tr("opt_lang_pl")), ("English", tr("opt_lang_en")), ("Polish+English", tr("opt_lang_both"))]
                s.providers_lang = _combo_val(tr("set_sources_lang"), s.providers_lang, plang_opts)

                theme_opts = [
                    ("fanfilm-crimson", tr("gui_theme_crimson")),
                    ("fanfilm-blue", tr("gui_theme_blue")),
                    ("fanfilm-purple", tr("gui_theme_purple")),
                ]
                s.theme = _combo_val(tr("set_theme"), s.theme, theme_opts)

                anime_opts = [("romaji", tr("opt_anime_romaji")), ("english", tr("opt_anime_english"))]
                s.anime_title_lang = _combo_val(tr("set_anime_title"), s.anime_title_lang, anime_opts)

                _, s.advanced_mode = imgui.checkbox(tr("set_adv_mode"), s.advanced_mode)
                imgui.end_tab_item()

            # Paths
            if imgui.begin_tab_item(tr("tab_paths"))[0]:
                imgui.spacing()
                _, s.movie_path = imgui.input_text(tr("set_movie_path"), s.movie_path)
                _, s.tv_path = imgui.input_text(tr("set_tv_path"), s.tv_path)
                imgui.end_tab_item()

            # Torrents
            if imgui.begin_tab_item(tr("tab_torrents"))[0]:
                imgui.spacing()
                eng_opts = [("qbittorrent", tr("opt_engine_qb")), ("webtorrent", tr("opt_engine_wt"))]
                s.torrent_engine = _combo_val(tr("set_torrent_engine"), s.torrent_engine, eng_opts)
                _, s.torrentio_url = imgui.input_text(tr("set_torrentio_url"), s.torrentio_url)
                _, s.qb_url = imgui.input_text(tr("set_qb_url"), s.qb_url)
                _, s.qb_user = imgui.input_text(tr("set_qb_user"), s.qb_user)
                _, s.qb_pass = imgui.input_text(tr("set_qb_pass"), s.qb_pass, imgui.InputTextFlags_.password)
                _, s.buf_threshold = imgui.input_text(tr("set_buf_threshold"), s.buf_threshold)
                imgui.separator()
                _, s.seeding_limits = imgui.checkbox(tr("set_seeding_limits"), s.seeding_limits)
                _, s.ratio_limit = imgui.input_text(tr("set_ratio_limit"), s.ratio_limit)
                _, s.time_limit = imgui.input_text(tr("set_time_limit"), s.time_limit)
                act_opts = [("stop", tr("opt_seed_stop")), ("delete", tr("opt_seed_delete"))]
                s.seed_action = _combo_val(tr("set_seed_action"), s.seed_action, act_opts)
                imgui.end_tab_item()

            # Discord
            if imgui.begin_tab_item(tr("tab_discord"))[0]:
                imgui.spacing()
                _, s.discord_enabled = imgui.checkbox(tr("set_rpc_enable"), s.discord_enabled)
                _, s.discord_client_id = imgui.input_text(tr("set_rpc_client_id"), s.discord_client_id)
                _, s.rpc_menu = imgui.checkbox(tr("set_rpc_menu"), s.rpc_menu)
                _, s.rpc_scraping = imgui.checkbox(tr("set_rpc_scraping"), s.rpc_scraping)
                _, s.rpc_watching = imgui.checkbox(tr("set_rpc_watching"), s.rpc_watching)
                _, s.rpc_time = imgui.checkbox(tr("set_rpc_time"), s.rpc_time)
                _, s.rpc_images = imgui.checkbox(tr("set_rpc_images"), s.rpc_images)
                imgui.end_tab_item()

            # Updates
            if imgui.begin_tab_item(tr("tab_updates"))[0]:
                imgui.spacing()
                imgui.text(tr("set_current_version", version=__version__))
                _, s.update_check = imgui.checkbox(tr("set_update_check"), s.update_check)
                imgui.spacing()
                if ctrl.update_status_msg:
                    imgui.text_colored(vec4(pal.secondary), ctrl.update_status_msg)
                imgui.spacing()
                if imgui.button(tr("btn_check_updates")):
                    ctrl.check_updates_async(manual=True)
                if ctrl.available_update and not ctrl.update_installed and not ctrl.update_installing:
                    imgui.same_line()
                    begin_primary_button_style(pal)
                    if imgui.button(tr("btn_install_update")):
                        ctrl.install_update_async()
                    end_primary_button_style()
                imgui.end_tab_item()

            imgui.end_tab_bar()
    imgui.end_child()

    imgui.separator()
    begin_primary_button_style(pal)
    if imgui.button(tr("btn_save"), imgui.ImVec2(120.0, 34.0)):
        ctrl.save_settings()
        imgui.close_current_popup()
    end_primary_button_style()
    imgui.same_line()
    if imgui.button(tr("btn_cancel"), imgui.ImVec2(120.0, 34.0)):
        s.open = False
        imgui.close_current_popup()
    imgui.end_popup()


def _combo_val(label: str, current_key: str, options: list[tuple[str, str]]) -> str:
    keys = [k for k, _ in options]
    labels = [lbl for _, lbl in options]
    idx = keys.index(current_key) if current_key in keys else 0
    changed, new_idx = imgui.combo(label, idx, labels)
    return keys[new_idx] if changed else keys[idx]


def _render_confirm_modal(ctrl: GuiController, pal: ThemePalette) -> None:
    cm = ctrl.confirm
    _center_next_modal(460.0, 170.0)
    opened, p_open = imgui.begin_popup_modal("##confirm_modal", cm.open, imgui.WindowFlags_.no_title_bar | imgui.WindowFlags_.no_resize)
    if not opened:
        return
    if not p_open:
        cm.open = False
        imgui.close_current_popup()
        imgui.end_popup()
        return

    imgui.text_colored(vec4(pal.secondary), cm.title)
    imgui.separator()
    imgui.push_text_wrap_pos(0.0)
    imgui.text(cm.message)
    imgui.pop_text_wrap_pos()
    imgui.spacing()

    begin_primary_button_style(pal)
    if imgui.button(tr("btn_yes"), imgui.ImVec2(100.0, 32.0)):
        cb = cm.on_confirm
        cm.open = False
        imgui.close_current_popup()
        if cb:
            cb()
    end_primary_button_style()
    imgui.same_line()
    if imgui.button(tr("btn_no"), imgui.ImVec2(100.0, 32.0)):
        cb = cm.on_cancel
        cm.open = False
        imgui.close_current_popup()
        if cb:
            cb()
    imgui.end_popup()


def _render_alert_modal(ctrl: GuiController, pal: ThemePalette) -> None:
    has_alert = bool(ctrl.alert_message)
    _center_next_modal(520.0, 200.0)
    opened, _ = imgui.begin_popup_modal("##alert_modal", has_alert, imgui.WindowFlags_.no_title_bar | imgui.WindowFlags_.no_resize)
    if not opened:
        return
    imgui.text_colored(vec4(pal.red), f"{fa.ICON_FA_TRIANGLE_EXCLAMATION}  {tr('error_prefix')}")
    imgui.separator()
    imgui.push_text_wrap_pos(0.0)
    imgui.text(ctrl.alert_message)
    imgui.pop_text_wrap_pos()
    imgui.spacing()
    if imgui.button("OK", imgui.ImVec2(100.0, 32.0)):
        ctrl.alert_message = ""
        imgui.close_current_popup()
    imgui.end_popup()


def _render_toasts(ctrl: GuiController, pal: ThemePalette) -> None:
    if not ctrl.toasts:
        return
    vp = imgui.get_main_viewport()
    dl = imgui.get_foreground_draw_list()
    y = vp.work_pos.y + vp.work_size.y - 24.0
    right = vp.work_pos.x + vp.work_size.x - 20.0

    for toast in reversed(ctrl.toasts):
        sz = imgui.calc_text_size(toast.message)
        bw = max(240.0, min(460.0, sz.x + 30.0))
        bh = 36.0
        y -= bh
        p0 = imgui.ImVec2(right - bw, y)
        p1 = imgui.ImVec2(right, y + bh)
        accent = {
            "success": pal.green,
            "warning": pal.gold,
            "error": pal.red,
        }.get(toast.severity, pal.secondary)
        dl.add_rect_filled(p0, p1, u32(pal.card), 8.0)
        dl.add_rect(p0, p1, u32(accent), 8.0, 1.5)
        dl.add_text(imgui.ImVec2(p0.x + 12.0, p0.y + 9.0), u32(pal.text), _fit_text(toast.message, bw - 24.0))
        y -= 8.0
