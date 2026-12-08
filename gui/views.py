"""Cinema Hero Stage, Slim Icon Rail, Shelf Carousels, and Custom Modals for FanFilm Desktop."""

from __future__ import annotations

import re
from typing import Any, Optional

from imgui_bundle import icons_fontawesome_6 as fa, imgui

from gui import __version__
from gui.controller import GuiController
from gui.textures import PosterTextureCache
from gui.theme import (
    FontPack,
    ThemePalette,
    begin_primary_button_style,
    center_crop_uv,
    draw_backdrop_cover,
    draw_pill,
    end_primary_button_style,
    pop_font_if,
    push_font_sized,
    segmented_control,
    setting_card,
    styled_dropdown,
    toggle_switch,
    u32,
    vec4,
)
from tui.helpers import is_torrent_source, sanitize_title
from tui.i18n import tr
from tui.trackers import dl_tracker


_LOCKED_CHILD_FLAGS = imgui.WindowFlags_.no_scrollbar | imgui.WindowFlags_.no_scroll_with_mouse
_MODAL_STATIC_FLAGS = (
    imgui.WindowFlags_.no_title_bar
    | imgui.WindowFlags_.no_resize
    | imgui.WindowFlags_.no_scrollbar
    | imgui.WindowFlags_.no_scroll_with_mouse
)


def render_main_window(
    ctrl: GuiController,
    textures: PosterTextureCache,
    pal: ThemePalette,
    fonts: FontPack,
) -> None:
    """Render the locked left icon rail, Hero Stage + shelves/grid, and modals."""
    if ctrl.alert_message:
        imgui.open_popup("##alert_modal")
    elif ctrl.confirm.open:
        imgui.open_popup("##confirm_modal")
    elif ctrl.settings_draft.open:
        imgui.open_popup("##settings_modal")
    elif ctrl.logs.open:
        imgui.open_popup("##logs_modal")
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

    rail_w = 64.0
    imgui.push_style_var(imgui.StyleVar_.window_padding, imgui.ImVec2(0.0, 0.0))
    _render_icon_rail(ctrl, pal, rail_w)
    imgui.same_line(spacing=0.0)

    imgui.push_style_color(imgui.Col_.child_bg, vec4(pal.bg))
    if imgui.begin_child("##main_canvas", imgui.ImVec2(0.0, 0.0), imgui.ChildFlags_.none):
        if ctrl.available_update and not ctrl.update_dismissed:
            _render_update_banner(ctrl, pal)

        if ctrl.section == "menu-trending":
            _render_home_cinema(ctrl, textures, pal, fonts)
        elif ctrl.section == "menu-genres":
            _render_subview_header(ctrl, pal, fonts, show_filters=True, show_view_toggle=False)
            _render_genres_grid(ctrl, pal, fonts)
        elif ctrl.section == "menu-seasonal":
            _render_subview_header(ctrl, pal, fonts, show_filters=False, show_view_toggle=False)
            _render_seasonal_grid(ctrl, pal, fonts)
        else:
            _render_catalog_subview(ctrl, textures, pal, fonts)
    imgui.end_child()
    imgui.pop_style_color()
    imgui.pop_style_var()

    # Modals & Notifications
    _render_drilldown_modal(ctrl, pal, fonts)
    _render_scraping_modal(ctrl, pal, fonts)
    _render_sources_modal(ctrl, pal, fonts)
    _render_stream_modal(ctrl, pal, fonts)
    _render_download_progress_modal(ctrl, pal, fonts)
    _render_downloads_modal(ctrl, pal, fonts)
    _render_logs_modal(ctrl, pal, fonts)
    _render_settings_modal(ctrl, pal, fonts)
    _render_confirm_modal(ctrl, pal, fonts)
    _render_alert_modal(ctrl, pal, fonts)
    _render_toasts(ctrl, pal)


# ------------------------------------------------------------------
# Slim Locked Left Icon Rail (64px, non-scrollable)
# ------------------------------------------------------------------


def _render_icon_rail(ctrl: GuiController, pal: ThemePalette, width: float) -> None:
    imgui.push_style_color(imgui.Col_.child_bg, vec4(pal.rail))
    if imgui.begin_child("##icon_rail", imgui.ImVec2(width, 0.0), imgui.ChildFlags_.none, _LOCKED_CHILD_FLAGS):
        dl = imgui.get_window_draw_list()
        win_pos = imgui.get_window_pos()
        win_h = imgui.get_window_height()
        dl.add_line(
            imgui.ImVec2(win_pos.x + width - 1.0, win_pos.y),
            imgui.ImVec2(win_pos.x + width - 1.0, win_pos.y + win_h),
            u32((1.0, 1.0, 1.0, 0.06)),
            1.0,
        )

        # Circular Logo Mark at top
        imgui.set_cursor_pos(imgui.ImVec2((width - 36.0) * 0.5, 16.0))
        c_pos = imgui.get_cursor_screen_pos()
        center = imgui.ImVec2(c_pos.x + 18.0, c_pos.y + 18.0)
        dl.add_circle_filled(center, 18.0, u32((0.97, 0.98, 1.0, 1.0)), 28)
        logo_icon = fa.ICON_FA_PLAY
        lsz = imgui.calc_text_size(logo_icon)
        dl.add_text(imgui.ImVec2(center.x - lsz.x * 0.42, center.y - lsz.y * 0.5), u32(pal.rail), logo_icon)
        if imgui.invisible_button("##rail_logo", imgui.ImVec2(36.0, 36.0)):
            ctrl.select_section("menu-trending")
        if imgui.is_item_hovered():
            imgui.set_tooltip(f"FanFilm v{__version__}")

        imgui.set_cursor_pos_y(76.0)
        imgui.push_style_var(imgui.StyleVar_.item_spacing, imgui.ImVec2(0.0, 6.0))

        nav_items = [
            ("menu-search", fa.ICON_FA_MAGNIFYING_GLASS, tr("rpc_search")),
            ("menu-trending", fa.ICON_FA_HOUSE, tr("rpc_home")),
            ("menu-popular", fa.ICON_FA_CLAPPERBOARD, tr("rpc_popular")),
            ("menu-top-rated", fa.ICON_FA_FIRE, tr("rpc_top_rated")),
        ]
        if ctrl.anime_mode:
            nav_items.append(("menu-seasonal", fa.ICON_FA_CALENDAR, tr("rpc_seasonal")))
        nav_items.extend([
            ("menu-genres", fa.ICON_FA_LAYER_GROUP, tr("rpc_genres")),
            ("menu-progress", fa.ICON_FA_HEART, tr("rpc_progress")),
        ])

        for sec_id, icon, tooltip in nav_items:
            active = (
                ctrl.section == sec_id
                or (sec_id == "menu-genres" and ctrl.section.startswith("genre-"))
                or (sec_id == "menu-seasonal" and ctrl.section.startswith("seasonal-results:"))
            )
            _rail_icon_btn(icon, sec_id, tooltip, active, pal, width, lambda s=sec_id: ctrl.select_section(s))

        # Bottom pinned actions placed cleanly above window edge (never overflows)
        bottom_block_h = 4 * 44.0 + 16.0
        target_y = max(imgui.get_cursor_pos_y() + 8.0, win_h - bottom_block_h)
        imgui.set_cursor_pos_y(target_y)

        mode_icon = fa.ICON_FA_DRAGON if ctrl.anime_mode else fa.ICON_FA_TV
        mode_tip = tr("menu_mode_anime") if ctrl.anime_mode else tr("menu_mode_normal")
        _rail_icon_btn(mode_icon, "rail-mode", mode_tip, ctrl.anime_mode, pal, width, ctrl.toggle_anime_mode)

        _rail_icon_btn(fa.ICON_FA_FILE_LINES, "rail-logs", tr("logs_title"), ctrl.logs.open, pal, width, ctrl.open_logs)

        has_live_dl = bool(dl_tracker.filename) and dl_tracker.state not in ("", "finished", "broken", "stopped")
        dl_active = ctrl.downloads_open or ctrl.dl_modal.open or has_live_dl
        dl_tip = tr("downloads_title") + (f" ({dl_tracker.percent}%)" if has_live_dl else "")
        _rail_icon_btn(fa.ICON_FA_DOWNLOAD, "rail-dl", dl_tip, dl_active, pal, width, lambda: setattr(ctrl, "downloads_open", True))

        _rail_icon_btn(fa.ICON_FA_GEAR, "rail-set", tr("settings_title"), ctrl.settings_draft.open, pal, width, ctrl.open_settings)
        imgui.pop_style_var()
    imgui.end_child()
    imgui.pop_style_color()


def _rail_icon_btn(
    icon: str,
    uid: str,
    tooltip: str,
    active: bool,
    pal: ThemePalette,
    rail_w: float,
    on_click,
) -> None:
    btn_s = 38.0
    pad_x = (rail_w - btn_s) * 0.5
    cur = imgui.get_cursor_screen_pos()
    imgui.set_cursor_screen_pos(imgui.ImVec2(cur.x + pad_x, cur.y))
    clicked = imgui.invisible_button(f"##{uid}", imgui.ImVec2(btn_s, btn_s))
    hovered = imgui.is_item_hovered()
    if hovered:
        imgui.set_tooltip(tooltip)

    dl = imgui.get_window_draw_list()
    center = imgui.ImVec2(cur.x + rail_w * 0.5, cur.y + btn_s * 0.5)
    if active:
        dl.add_rect_filled(imgui.ImVec2(cur.x + 2.0, cur.y + 8.0), imgui.ImVec2(cur.x + 5.5, cur.y + btn_s - 8.0), u32(pal.primary), 2.0)
        dl.add_circle_filled(center, 17.5, u32((pal.primary[0], pal.primary[1], pal.primary[2], 0.24)), 24)
    elif hovered:
        dl.add_circle_filled(center, 17.5, u32((1.0, 1.0, 1.0, 0.08)), 24)

    icon_col = pal.text if (active or hovered) else pal.text_muted
    isz = imgui.calc_text_size(icon)
    dl.add_text(imgui.ImVec2(center.x - isz.x * 0.5, center.y - isz.y * 0.5), u32(icon_col), icon)

    if clicked:
        on_click()


# ------------------------------------------------------------------
# Home Screen: Full-Bleed Hero Stage + Non-Scrollable-Track Shelves
# ------------------------------------------------------------------


def _render_home_cinema(
    ctrl: GuiController,
    textures: PosterTextureCache,
    pal: ThemePalette,
    fonts: FontPack,
) -> None:
    avail_w = imgui.get_content_region_avail().x
    margin_x = 20.0
    right_pad = 12.0 if imgui.get_scroll_max_y() > 0.0 else margin_x
    inner_w = max(380.0, avail_w - margin_x - right_pad)
    win_h = imgui.get_window_height()
    hero_h = max(370.0, min(465.0, win_h * 0.54))

    imgui.dummy(imgui.ImVec2(0.0, 16.0))
    imgui.set_cursor_pos_x(margin_x)
    _render_hero_stage(ctrl, textures, pal, fonts, inner_w, hero_h, show_side_cards=True)

    imgui.dummy(imgui.ImVec2(0.0, 18.0))

    if ctrl.last_watched_entries:
        _render_continue_shelf(ctrl, textures, pal, fonts, margin_x, inner_w)
        imgui.dummy(imgui.ImVec2(0.0, 18.0))

    filtered_trending = [it for _, it in ctrl.filtered_items()]
    _render_poster_shelf(
        ctrl,
        textures,
        pal,
        fonts,
        shelf_id="shelf_trending",
        title=tr("trending_now"),
        items=filtered_trending,
        x_pad=margin_x,
        avail_w=inner_w,
        on_header_click=lambda: ctrl.select_section("menu-popular"),
    )
    imgui.dummy(imgui.ImVec2(0.0, 18.0))

    if ctrl.shelf_popular:
        _render_poster_shelf(
            ctrl,
            textures,
            pal,
            fonts,
            shelf_id="shelf_popular",
            title=tr("new_noteworthy"),
            items=_filter_item_list(ctrl.shelf_popular, ctrl.media_filter),
            x_pad=margin_x,
            avail_w=inner_w,
            on_header_click=lambda: ctrl.select_section("menu-popular"),
        )
        imgui.dummy(imgui.ImVec2(0.0, 18.0))

    if ctrl.shelf_top_rated:
        _render_poster_shelf(
            ctrl,
            textures,
            pal,
            fonts,
            shelf_id="shelf_top",
            title=tr("top_rated_now"),
            items=_filter_item_list(ctrl.shelf_top_rated, ctrl.media_filter),
            x_pad=margin_x,
            avail_w=inner_w,
            on_header_click=lambda: ctrl.select_section("menu-top-rated"),
        )
    imgui.dummy(imgui.ImVec2(0.0, 20.0))


def _filter_item_list(items: list[Any], media_filter: str) -> list[Any]:
    if media_filter == "all":
        return list(items)
    out = []
    for it in items:
        if hasattr(it, "ref"):
            if media_filter == "movie" and not it.ref.is_movie:
                continue
            if media_filter == "show" and it.ref.is_movie:
                continue
        out.append(it)
    return out


def _render_hero_stage(
    ctrl: GuiController,
    textures: PosterTextureCache,
    pal: ThemePalette,
    fonts: FontPack,
    width: float,
    height: float,
    show_side_cards: bool = True,
    show_top_bar: bool = True,
) -> None:
    hero_item = ctrl.selected_item or (ctrl.items[0] if ctrl.items else None)
    backdrop_url = ""
    if hero_item and hasattr(hero_item, "getArt"):
        backdrop_url = hero_item.getArt("fanart") or hero_item.getArt("landscape") or hero_item.getArt("poster") or ""
    tex = textures.get(backdrop_url) if backdrop_url else None

    # Use transparent child_bg so backdrop artwork & gradients drawn inside hero show through!
    imgui.push_style_color(imgui.Col_.child_bg, vec4((0.0, 0.0, 0.0, 0.0)))
    if imgui.begin_child("##hero_stage_inner", imgui.ImVec2(width, height), imgui.ChildFlags_.none, _LOCKED_CHILD_FLAGS):
        p0 = imgui.get_window_pos()
        p1 = imgui.ImVec2(p0.x + width, p0.y + height)
        dl = imgui.get_window_draw_list()
        draw_backdrop_cover(dl, p0, p1, tex, pal, rounding=16.0)
        dl.add_rect(p0, p1, u32((1.0, 1.0, 1.0, 0.08)), 16.0, 1.0)
        if show_top_bar:
            # Measure top controls row width so Search + Filter Pills NEVER clip in narrow windows
            mode_txt = tr("badge_mode_anime") if ctrl.anime_mode else tr("badge_mode_normal")
            filter_defs = (("all", tr("bind_all")), ("movie", tr("bind_movies")), ("show", tr("bind_shows")))
            ctrl_est_w = sum(imgui.calc_text_size(lbl).x + 24.0 + 4.0 for _, lbl in filter_defs)
            ctrl_est_w += imgui.calc_text_size(mode_txt).x + 24.0 + 6.0 + 34.0

            compact_top = width < (ctrl_est_w + 320.0)
            search_w = min(290.0, max(180.0, width - 48.0)) if compact_top else min(300.0, max(240.0, width - ctrl_est_w - 64.0))

            imgui.set_cursor_pos(imgui.ImVec2(24.0, 18.0))
            _render_hero_search_pill(ctrl, pal, search_w)

            if compact_top:
                imgui.set_cursor_pos(imgui.ImVec2(24.0, 58.0))
                _render_hero_top_controls(ctrl, pal, show_settings=True)
                top_reserve = 104.0
            else:
                imgui.same_line()
                imgui.set_cursor_pos(imgui.ImVec2(width - ctrl_est_w - 22.0, 18.0))
                _render_hero_top_controls(ctrl, pal, show_settings=True)
                top_reserve = 74.0
        else:
            top_reserve = 14.0

        # Right Floating "Last Watched" Stack (only when width gives plenty of room)
        side_cards_w = 220.0 if (show_side_cards and width >= 860.0) else 0.0
        if side_cards_w > 0:
            _render_hero_side_cards(ctrl, textures, pal, fonts, width - side_cards_w - 24.0, top_reserve, side_cards_w)

        meta_w = max(240.0, width - (side_cards_w + 40.0 if side_cards_w > 0 else 0.0) - 52.0)
        if hero_item:
            _render_hero_metadata(ctrl, pal, fonts, hero_item, 24.0, height, meta_w, min_top=top_reserve)
        else:
            msg = tr("loading") if ctrl.is_loading else tr("meta_empty_hint")
            imgui.set_cursor_pos(imgui.ImVec2(28.0, height * 0.54))
            pushed = push_font_sized(fonts.title, fonts.size_title)
            imgui.text_colored(vec4(pal.text_muted), msg)
            pop_font_if(pushed)
    imgui.end_child()
    imgui.pop_style_color()


def _render_hero_search_pill(ctrl: GuiController, pal: ThemePalette, width: float) -> None:
    imgui.push_style_color(imgui.Col_.frame_bg, vec4((0.055, 0.066, 0.106, 0.84)))
    imgui.push_style_color(imgui.Col_.frame_bg_hovered, vec4((0.090, 0.106, 0.168, 0.92)))
    imgui.push_style_color(imgui.Col_.frame_bg_active, vec4((0.106, 0.125, 0.196, 0.96)))
    imgui.push_style_color(imgui.Col_.border, vec4((1.0, 1.0, 1.0, 0.16)))
    imgui.push_style_var(imgui.StyleVar_.frame_rounding, 18.0)
    imgui.push_style_var(imgui.StyleVar_.frame_border_size, 1.0)
    imgui.push_style_var(imgui.StyleVar_.frame_padding, imgui.ImVec2(14.0, 8.0))
    imgui.set_next_item_width(width)
    if imgui.is_key_chord_pressed(imgui.Key.mod_ctrl | imgui.Key.f):
        imgui.set_keyboard_focus_here()
    submitted, new_q = imgui.input_text_with_hint(
        "##hero_search_pill",
        f"{fa.ICON_FA_MAGNIFYING_GLASS}  {tr('search_placeholder')}",
        ctrl.search_input,
        imgui.InputTextFlags_.enter_returns_true,
    )
    ctrl.search_input = new_q
    imgui.pop_style_var(3)
    imgui.pop_style_color(4)
    if submitted and ctrl.search_input.strip():
        ctrl.submit_search(ctrl.search_input)


def _render_hero_top_controls(ctrl: GuiController, pal: ThemePalette, show_settings: bool = True) -> None:
    imgui.push_style_var(imgui.StyleVar_.frame_rounding, 16.0)
    imgui.push_style_var(imgui.StyleVar_.frame_border_size, 1.0)
    imgui.push_style_color(imgui.Col_.border, vec4((1.0, 1.0, 1.0, 0.16)))
    imgui.push_style_color(imgui.Col_.button, vec4((0.055, 0.066, 0.106, 0.82)))
    imgui.push_style_color(imgui.Col_.button_hovered, vec4((0.110, 0.130, 0.200, 0.92)))

    for fkey, flbl in (("all", tr("bind_all")), ("movie", tr("bind_movies")), ("show", tr("bind_shows"))):
        active = ctrl.media_filter == fkey
        if active:
            begin_primary_button_style(pal)
        if imgui.button(f"{flbl}##htop_{fkey}"):
            ctrl.media_filter = fkey
        if active:
            end_primary_button_style()
        imgui.same_line(spacing=4.0)

    mode_txt = tr("badge_mode_anime") if ctrl.anime_mode else tr("badge_mode_normal")
    if imgui.button(f"{mode_txt}##htop_mode"):
        ctrl.toggle_anime_mode()

    if show_settings:
        imgui.same_line(spacing=6.0)
        if imgui.button(f"{fa.ICON_FA_GEAR}##htop_set", imgui.ImVec2(32.0, 32.0)):
            ctrl.open_settings()

    imgui.pop_style_color(3)
    imgui.pop_style_var(2)


def _render_hero_metadata(
    ctrl: GuiController,
    pal: ThemePalette,
    fonts: FontPack,
    item: Any,
    x: float,
    hero_h: float,
    max_w: float,
    min_top: float = 78.0,
) -> None:
    vtag = item.getVideoInfoTag()
    rating = vtag.getRating() if hasattr(vtag, "getRating") else 0.0
    year = str(item.year or (vtag.getYear() if hasattr(vtag, "getYear") else "") or "")
    genres = ctrl.get_genre_list(item, limit=3)
    plot = (vtag.getPlot() if hasattr(vtag, "getPlot") else "") or tr("no_description")
    if len(plot) > 195:
        plot = plot[:192].rsplit(" ", 1)[0] + "..."

    title = sanitize_title(item.title).upper()
    if len(title) > 54:
        title = title[:51].rsplit(" ", 1)[0] + "..."
    is_movie = hasattr(item, "ref") and item.ref.is_movie
    is_ep = hasattr(item, "ref") and item.ref.is_episode

    wrap_w = min(640.0, max_w)
    plot_wrap_w = min(580.0, max_w)
    p_hero = push_font_sized(fonts.hero, fonts.size_hero)
    title_h = imgui.calc_text_size(title, False, wrap_w).y
    pop_font_if(p_hero)
    plot_h = imgui.calc_text_size(plot, False, plot_wrap_w).y
    max_block_h = max(140.0, hero_h - (min_top + 10.0) - 22.0)
    fixed_h = 28.0 + title_h + 6.0 + 14.0 + 40.0
    if fixed_h + plot_h > max_block_h and len(plot) > 70:
        avail_plot_h = max(24.0, max_block_h - fixed_h)
        ratio = max(0.35, min(0.95, avail_plot_h / max(1.0, plot_h)))
        cut = max(48, int(len(plot) * ratio))
        plot = plot[:cut].rsplit(" ", 1)[0] + "..."
        plot_h = imgui.calc_text_size(plot, False, plot_wrap_w).y
    block_h = fixed_h + plot_h
    content_top = max(min_top + 10.0, hero_h - block_h - 22.0)
    imgui.set_cursor_pos(imgui.ImVec2(x, content_top))

    # Row 1: Year + Gold Star Rating + Frosted Genre Pills
    dl = imgui.get_window_draw_list()
    row_p = imgui.get_cursor_screen_pos()
    cx = row_p.x
    p_bold = push_font_sized(fonts.bold, fonts.size_bold)
    if year:
        dl.add_text(imgui.ImVec2(cx, row_p.y + 3.0), u32(pal.text_muted), year)
        cx += imgui.calc_text_size(year).x + 12.0
    if rating:
        star_txt = fa.ICON_FA_STAR
        dl.add_text(imgui.ImVec2(cx, row_p.y + 3.0), u32(pal.gold), star_txt)
        cx += imgui.calc_text_size(star_txt).x + 5.0
        r_txt = f"{rating:.1f}"
        dl.add_text(imgui.ImVec2(cx, row_p.y + 3.0), u32(pal.text), r_txt)
        cx += imgui.calc_text_size(r_txt).x + 14.0
    pop_font_if(p_bold)

    p_sm = push_font_sized(fonts.small, fonts.size_small)
    for gname in genres:
        if cx + 70.0 > row_p.x + wrap_w:
            break
        cx += draw_pill(
            dl,
            imgui.ImVec2(cx, row_p.y),
            gname,
            (1.0, 1.0, 1.0, 0.14),
            pal.text,
            pad_x=10.0,
            pad_y=3.0,
            rounding=12.0,
            border_color=(1.0, 1.0, 1.0, 0.14),
        ) + 6.0
    pop_font_if(p_sm)
    imgui.dummy(imgui.ImVec2(0.0, 26.0))

    # Row 2: Huge Bold Display Headline
    imgui.set_cursor_pos_x(x)
    p_hero = push_font_sized(fonts.hero, fonts.size_hero)
    imgui.push_text_wrap_pos(x + wrap_w)
    imgui.text(title)
    imgui.pop_text_wrap_pos()
    pop_font_if(p_hero)

    # Row 3: Readable Synopsis
    imgui.set_cursor_pos_x(x)
    imgui.push_text_wrap_pos(x + min(580.0, max_w))
    imgui.text_colored(vec4((0.86, 0.88, 0.94, 0.90)), plot)
    imgui.pop_text_wrap_pos()
    imgui.dummy(imgui.ImVec2(0.0, 12.0))

    # Row 4: Pill CTA + Secondary Action Buttons
    imgui.set_cursor_pos_x(x)
    imgui.push_style_var(imgui.StyleVar_.frame_rounding, 20.0)
    cta_lbl = (
        f"{fa.ICON_FA_PLAY}   {tr('watch_now')}"
        if (is_movie or is_ep)
        else f"{fa.ICON_FA_PLAY}   {tr('seasons_action')}"
    )
    p_b = push_font_sized(fonts.bold, fonts.size_bold)
    cta_w = max(200.0, imgui.calc_text_size(cta_lbl).x + 42.0)
    begin_primary_button_style(pal)
    if imgui.button(f"{cta_lbl}##hero_cta", imgui.ImVec2(cta_w, 40.0)):
        ctrl.open_item(item)
    end_primary_button_style()
    pop_font_if(p_b)

    imgui.same_line(spacing=10.0)
    imgui.push_style_color(imgui.Col_.button, vec4(pal.glass))
    imgui.push_style_color(imgui.Col_.button_hovered, vec4((1.0, 1.0, 1.0, 0.26)))
    if imgui.button(f"{fa.ICON_FA_PLUS}##hero_more", imgui.ImVec2(40.0, 40.0)):
        ctrl.open_item(item)
    if imgui.is_item_hovered():
        imgui.set_tooltip(tr("more_info"))

    in_progress = any(getattr(pi, "ref", None) and str(pi.ref) == str(getattr(item, "ref", "")) for pi, _ in ctrl.last_watched_entries)
    if in_progress or ctrl.section == "menu-progress":
        imgui.same_line(spacing=8.0)
        if imgui.button(f"{fa.ICON_FA_TRASH}##hero_del", imgui.ImVec2(40.0, 40.0)):
            ctrl.request_delete_progress(item)
        if imgui.is_item_hovered():
            imgui.set_tooltip(tr("bind_delete"))
    imgui.pop_style_color(2)
    imgui.pop_style_var()


def _render_hero_side_cards(
    ctrl: GuiController,
    textures: PosterTextureCache,
    pal: ThemePalette,
    fonts: FontPack,
    x: float,
    y: float,
    card_w: float,
) -> None:
    if ctrl.last_watched_entries:
        header = tr("last_watched")
        entries: list[tuple[Any, Optional[float]]] = [(it, pct) for it, pct in ctrl.last_watched_entries[:3]]
    else:
        header = tr("trending_now")
        picks = [it for it in ctrl.items if it is not None and it is not ctrl.selected_item][:3]
        entries = [(it, None) for it in picks]

    if not entries:
        return

    imgui.set_cursor_pos(imgui.ImVec2(x, y))
    p_sm = push_font_sized(fonts.small, fonts.size_small)
    imgui.text_colored(vec4((0.92, 0.94, 0.98, 0.90)), header)
    pop_font_if(p_sm)

    dl = imgui.get_window_draw_list()
    card_h = 80.0
    gap = 10.0

    for idx, (it, prog_frac) in enumerate(entries):
        cy = y + 22.0 + idx * (card_h + gap)
        imgui.set_cursor_pos(imgui.ImVec2(x, cy))
        p0 = imgui.get_cursor_screen_pos()
        p1 = imgui.ImVec2(p0.x + card_w, p0.y + card_h)

        clicked = imgui.invisible_button(f"##hero_side_{idx}", imgui.ImVec2(card_w, card_h))
        hovered = imgui.is_item_hovered()
        dbl = hovered and imgui.is_mouse_double_clicked(imgui.MouseButton_.left)
        if clicked:
            ctrl.selected_item = it
        if dbl:
            ctrl.open_item(it)

        art_url = (it.getArt("landscape") or it.getArt("fanart") or it.getArt("poster")) if hasattr(it, "getArt") else ""
        tex = textures.get(art_url) if art_url else None
        if tex and tex.texture_id:
            uv0, uv1 = center_crop_uv(float(tex.size.x), float(tex.size.y), card_w, card_h, focus_y=0.25)
            dl.add_image_rounded(imgui.ImTextureRef(tex.texture_id), p0, p1, uv0, uv1, 0xFFFFFFFF, 10.0)
        else:
            dl.add_rect_filled(p0, p1, u32(pal.card), 10.0)

        dl.add_rect_filled_multi_color(
            imgui.ImVec2(p0.x, p0.y + card_h * 0.32),
            p1,
            u32((0.03, 0.04, 0.06, 0.0)),
            u32((0.03, 0.04, 0.06, 0.0)),
            u32((0.03, 0.04, 0.06, 0.92)),
            u32((0.03, 0.04, 0.06, 0.92)),
        )

        bcol = pal.primary if (hovered or ctrl.selected_item is it) else (1.0, 1.0, 1.0, 0.16)
        dl.add_rect(p0, p1, u32(bcol), 10.0, 1.6 if hovered else 1.0)

        p_sm = push_font_sized(fonts.small, fonts.size_small)
        ttl = _fit_text(sanitize_title(it.title), card_w - 20.0)
        title_y = p1.y - (30.0 if prog_frac is not None else 24.0)
        dl.add_text(imgui.ImVec2(p0.x + 10.0, title_y), u32(pal.text), ttl)
        pop_font_if(p_sm)

        if prog_frac is not None:
            bar_y0 = p1.y - 8.0
            bar_y1 = p1.y - 5.0
            dl.add_rect_filled(imgui.ImVec2(p0.x + 10.0, bar_y0), imgui.ImVec2(p1.x - 10.0, bar_y1), u32((1.0, 1.0, 1.0, 0.24)), 2.0)
            fill_w = max(8.0, (card_w - 20.0) * max(0.08, prog_frac))
            dl.add_rect_filled(imgui.ImVec2(p0.x + 10.0, bar_y0), imgui.ImVec2(p0.x + 10.0 + fill_w, bar_y1), u32(pal.primary), 2.0)


# ------------------------------------------------------------------
# Horizontal Shelves (Scrollbars Hidden, Smooth Button + Wheel Scroll)
# ------------------------------------------------------------------


def _render_shelf_header(
    title: str,
    shelf_id: str,
    pal: ThemePalette,
    fonts: FontPack,
    avail_w: float,
    on_header_click=None,
) -> tuple[bool, bool]:
    x0 = imgui.get_cursor_pos_x()
    p_t = push_font_sized(fonts.title, fonts.size_title)
    lbl = f"{title}  {fa.ICON_FA_CHEVRON_RIGHT}" if on_header_click else title
    imgui.push_style_color(imgui.Col_.button, vec4((0.0, 0.0, 0.0, 0.0)))
    imgui.push_style_color(imgui.Col_.button_hovered, vec4((1.0, 1.0, 1.0, 0.08)))
    imgui.push_style_var(imgui.StyleVar_.frame_padding, imgui.ImVec2(4.0, 2.0))
    if imgui.button(f"{lbl}##hdr_{shelf_id}") and on_header_click:
        on_header_click()
    imgui.pop_style_var()
    imgui.pop_style_color(2)
    pop_font_if(p_t)

    imgui.same_line()
    imgui.set_cursor_pos_x(x0 + max(160.0, avail_w - 68.0))
    imgui.push_style_var(imgui.StyleVar_.frame_rounding, 14.0)
    imgui.push_style_color(imgui.Col_.button, vec4(pal.card))
    imgui.push_style_color(imgui.Col_.button_hovered, vec4(pal.card_hover))
    scroll_l = imgui.button(f"{fa.ICON_FA_CHEVRON_LEFT}##sl_{shelf_id}", imgui.ImVec2(28.0, 28.0))
    imgui.same_line(spacing=6.0)
    scroll_r = imgui.button(f"{fa.ICON_FA_CHEVRON_RIGHT}##sr_{shelf_id}", imgui.ImVec2(28.0, 28.0))
    imgui.pop_style_color(2)
    imgui.pop_style_var()
    return scroll_l, scroll_r


def _apply_horizontal_scroll(ctrl: GuiController, shelf_id: str, go_left: bool, go_right: bool, step_px: float = 520.0) -> None:
    cur = imgui.get_scroll_x()
    mx = imgui.get_scroll_max_x()
    wheel_h = imgui.get_io().mouse_wheel_h if imgui.is_window_hovered(imgui.HoveredFlags_.child_windows) else 0.0
    if go_left:
        target = max(0.0, cur - step_px)
    elif go_right:
        target = min(mx, cur + step_px)
    elif abs(wheel_h) > 0.01:
        target = max(0.0, min(mx, cur - wheel_h * 80.0))
    else:
        return
    ctrl.shelf_scroll_targets[shelf_id] = target
    imgui.set_scroll_x(target)


def _render_continue_shelf(
    ctrl: GuiController,
    textures: PosterTextureCache,
    pal: ThemePalette,
    fonts: FontPack,
    x_pad: float,
    avail_w: float,
) -> None:
    imgui.set_cursor_pos_x(x_pad)
    go_l, go_r = _render_shelf_header(tr("continue_watching"), "continue", pal, fonts, avail_w, on_header_click=lambda: ctrl.select_section("menu-progress"))
    imgui.dummy(imgui.ImVec2(0.0, 6.0))
    card_w, card_h = 228.0, 128.0

    imgui.set_cursor_pos_x(x_pad)
    if imgui.begin_child("##shelf_row_continue", imgui.ImVec2(avail_w, card_h + 6.0), imgui.ChildFlags_.none, _LOCKED_CHILD_FLAGS):
        _apply_horizontal_scroll(ctrl, "continue", go_l, go_r, step_px=480.0)
        dl = imgui.get_window_draw_list()
        for idx, (it, frac) in enumerate(ctrl.last_watched_entries):
            if idx > 0:
                imgui.same_line(spacing=14.0)
            p0 = imgui.get_cursor_screen_pos()
            p1 = imgui.ImVec2(p0.x + card_w, p0.y + card_h)
            clicked = imgui.invisible_button(f"##cont_{idx}", imgui.ImVec2(card_w, card_h))
            hovered = imgui.is_item_hovered()
            dbl = hovered and imgui.is_mouse_double_clicked(imgui.MouseButton_.left)
            if clicked:
                ctrl.selected_item = it
            if dbl:
                ctrl.open_item(it)

            art = (it.getArt("landscape") or it.getArt("fanart") or it.getArt("poster")) if hasattr(it, "getArt") else ""
            tex = textures.get(art) if art else None
            if tex and tex.texture_id:
                uv0, uv1 = center_crop_uv(float(tex.size.x), float(tex.size.y), card_w, card_h, focus_y=0.25)
                dl.add_image_rounded(imgui.ImTextureRef(tex.texture_id), p0, p1, uv0, uv1, 0xFFFFFFFF, 10.0)
            else:
                dl.add_rect_filled(p0, p1, u32(pal.card), 10.0)

            dl.add_rect_filled_multi_color(
                imgui.ImVec2(p0.x, p0.y + card_h * 0.36),
                p1,
                u32((0.03, 0.04, 0.06, 0.0)),
                u32((0.03, 0.04, 0.06, 0.0)),
                u32((0.03, 0.04, 0.06, 0.94)),
                u32((0.03, 0.04, 0.06, 0.94)),
            )
            dl.add_rect(p0, p1, u32(pal.primary if (hovered or ctrl.selected_item is it) else (1.0, 1.0, 1.0, 0.14)), 10.0, 1.8 if hovered else 1.0)

            # Title clearly positioned above progress track
            p_b = push_font_sized(fonts.bold, fonts.size_bold)
            dl.add_text(imgui.ImVec2(p0.x + 12.0, p1.y - 34.0), u32(pal.text), _fit_text(sanitize_title(it.title), card_w - 24.0))
            pop_font_if(p_b)

            bar_y0 = p1.y - 9.0
            bar_y1 = p1.y - 5.0
            dl.add_rect_filled(imgui.ImVec2(p0.x + 12.0, bar_y0), imgui.ImVec2(p1.x - 12.0, bar_y1), u32((1.0, 1.0, 1.0, 0.24)), 2.0)
            dl.add_rect_filled(imgui.ImVec2(p0.x + 12.0, bar_y0), imgui.ImVec2(p0.x + 12.0 + max(10.0, (card_w - 24.0) * frac), bar_y1), u32(pal.primary), 2.0)
    imgui.end_child()


def _render_poster_shelf(
    ctrl: GuiController,
    textures: PosterTextureCache,
    pal: ThemePalette,
    fonts: FontPack,
    shelf_id: str,
    title: str,
    items: list[Any],
    x_pad: float,
    avail_w: float,
    on_header_click=None,
) -> None:
    imgui.set_cursor_pos_x(x_pad)
    go_l, go_r = _render_shelf_header(title, shelf_id, pal, fonts, avail_w, on_header_click=on_header_click)
    imgui.dummy(imgui.ImVec2(0.0, 6.0))
    card_w, poster_h = 154.0, 228.0
    total_h = poster_h + 44.0

    imgui.set_cursor_pos_x(x_pad)
    if imgui.begin_child(f"##row_{shelf_id}", imgui.ImVec2(avail_w, total_h), imgui.ChildFlags_.none, _LOCKED_CHILD_FLAGS):
        _apply_horizontal_scroll(ctrl, shelf_id, go_l, go_r)
        if not items:
            imgui.text_colored(vec4(pal.text_muted), tr("loading") if ctrl.is_loading else tr("no_results"))
        else:
            dl = imgui.get_window_draw_list()
            for idx, item in enumerate(items):
                if idx > 0:
                    imgui.same_line(spacing=14.0)
                _draw_poster_card(ctrl, textures, pal, fonts, dl, item, f"{shelf_id}_{idx}", card_w, poster_h, display_idx=idx)
    imgui.end_child()


def _draw_poster_card(
    ctrl: GuiController,
    textures: PosterTextureCache,
    pal: ThemePalette,
    fonts: FontPack,
    dl: imgui.ImDrawList,
    item: Any,
    uid: str,
    card_w: float,
    poster_h: float,
    display_idx: int = -1,
) -> None:
    card_h = poster_h + 42.0
    p0 = imgui.get_cursor_screen_pos()
    is_sel = ctrl.selected_item is item

    clicked = imgui.invisible_button(f"##pcard_{uid}", imgui.ImVec2(card_w, card_h))
    hovered = imgui.is_item_hovered()
    dbl = hovered and imgui.is_mouse_double_clicked(imgui.MouseButton_.left)
    if clicked:
        ctrl.selected_item = item
        if display_idx >= 0:
            ctrl.selected_idx = display_idx
    if dbl:
        ctrl.open_item(item)

    img_max = imgui.ImVec2(p0.x + card_w, p0.y + poster_h)
    poster_url = item.getArt("poster") if hasattr(item, "getArt") else ""
    tex = textures.get(poster_url) if poster_url else None
    if tex and tex.texture_id:
        uv0, uv1 = center_crop_uv(float(tex.size.x), float(tex.size.y), card_w, poster_h, focus_y=0.20)
        dl.add_image_rounded(imgui.ImTextureRef(tex.texture_id), p0, img_max, uv0, uv1, 0xFFFFFFFF, 10.0)
    else:
        dl.add_rect_filled(p0, img_max, u32(pal.card), 10.0)
        isz = imgui.calc_text_size(fa.ICON_FA_FILM)
        dl.add_text(imgui.ImVec2(p0.x + (card_w - isz.x) * 0.5, p0.y + (poster_h - isz.y) * 0.5), u32(pal.text_muted), fa.ICON_FA_FILM)

    if hovered or is_sel:
        dl.add_rect(p0, img_max, u32(pal.primary if is_sel else (1.0, 1.0, 1.0, 0.72)), 10.0, 2.2 if is_sel else 1.6)
    if hovered:
        c_mid = imgui.ImVec2(p0.x + card_w * 0.5, p0.y + poster_h * 0.5)
        dl.add_circle_filled(c_mid, 20.0, u32((0.03, 0.04, 0.06, 0.78)), 24)
        dl.add_circle(c_mid, 20.0, u32(pal.primary), 24, 1.5)
        psz = imgui.calc_text_size(fa.ICON_FA_PLAY)
        dl.add_text(imgui.ImVec2(c_mid.x - psz.x * 0.42, c_mid.y - psz.y * 0.5), u32(pal.text), fa.ICON_FA_PLAY)

    vtag = item.getVideoInfoTag()
    rval = vtag.getRating() if hasattr(vtag, "getRating") else 0.0
    if rval:
        p_sm = push_font_sized(fonts.small, fonts.size_small)
        rtxt = f"{fa.ICON_FA_STAR} {rval:.1f}"
        rw = imgui.calc_text_size(rtxt).x + 12.0
        draw_pill(dl, imgui.ImVec2(p0.x + card_w - rw - 6.0, p0.y + 6.0), rtxt, (0.04, 0.05, 0.08, 0.84), pal.gold, pad_x=6.0, pad_y=2.0, rounding=6.0)
        pop_font_if(p_sm)

    title = sanitize_title(item.title)
    p_b = push_font_sized(fonts.bold, fonts.size_bold)
    dl.add_text(imgui.ImVec2(p0.x + 2.0, p0.y + poster_h + 7.0), u32(pal.text), _fit_text(title, card_w - 4.0))
    pop_font_if(p_b)

    p_sm = push_font_sized(fonts.small, fonts.size_small)
    genre_str = ctrl.get_genre_string(item)
    sub = f"{item.year or ''}  {genre_str}".strip() if genre_str != tr("unknown") else str(item.year or "")
    dl.add_text(imgui.ImVec2(p0.x + 2.0, p0.y + poster_h + 26.0), u32(pal.text_muted), _fit_text(sub, card_w - 4.0))
    pop_font_if(p_sm)


# ------------------------------------------------------------------
# Subviews (Catalog Grid, List, Genres, Seasonal)
# ------------------------------------------------------------------


def _render_subview_header(
    ctrl: GuiController,
    pal: ThemePalette,
    fonts: FontPack,
    show_filters: bool = True,
    show_view_toggle: bool = True,
) -> None:
    margin_x = 20.0
    avail_w = max(320.0, imgui.get_content_region_avail().x - margin_x * 2.0)
    has_back = ctrl.section.startswith("genre-") or ctrl.section.startswith("seasonal-results:")
    target = "menu-genres" if ctrl.section.startswith("genre-") else "menu-seasonal"
    back_lbl = tr("back_to_genres") if target == "menu-genres" else tr("back_to_seasons")

    sec_map = {
        "menu-popular": tr("rpc_popular"),
        "menu-top-rated": tr("rpc_top_rated"),
        "menu-genres": tr("rpc_genres"),
        "menu-seasonal": tr("rpc_seasonal"),
        "menu-progress": tr("rpc_progress"),
        "menu-search": tr("rpc_search"),
    }
    sec_title = ctrl.active_sub_title or sec_map.get(ctrl.section, tr("catalog_title"))

    back_est = (imgui.calc_text_size(f"{fa.ICON_FA_ARROW_LEFT}  {back_lbl}").x + 28.0) if has_back else 0.0
    p_t = push_font_sized(fonts.title, fonts.size_title)
    title_est = imgui.calc_text_size(sec_title).x + 14.0
    pop_font_if(p_t)
    ctrl_est = 0.0
    if show_filters:
        ctrl_est += sum(imgui.calc_text_size(lbl).x + 26.0 + 4.0 for lbl in (tr("bind_all"), tr("bind_movies"), tr("bind_shows")))
    if show_view_toggle:
        ctrl_est += 42.0
    min_search_w = min(295.0, max(230.0, imgui.calc_text_size(tr("search_placeholder")).x + 56.0))
    two_rows = (back_est + title_est + min_search_w + ctrl_est + 42.0) > avail_w
    search_w = min(310.0, max(220.0, avail_w - back_est - title_est - ctrl_est - 46.0))
    hdr_h = 92.0 if two_rows else 46.0

    imgui.dummy(imgui.ImVec2(0.0, 14.0))
    imgui.set_cursor_pos_x(margin_x)
    if imgui.begin_child("##subview_hdr", imgui.ImVec2(avail_w, hdr_h), imgui.ChildFlags_.none, _LOCKED_CHILD_FLAGS):
        if has_back:
            if imgui.button(f"{fa.ICON_FA_ARROW_LEFT}  {back_lbl}"):
                ctrl.select_section(target)
                imgui.end_child()
                return
            imgui.same_line(spacing=12.0)

        p_t = push_font_sized(fonts.title, fonts.size_title)
        imgui.align_text_to_frame_padding()
        imgui.text(_fit_text(sec_title, max(120.0, avail_w - back_est - 20.0)))
        pop_font_if(p_t)

        if two_rows:
            imgui.dummy(imgui.ImVec2(0.0, 4.0))
            row2_search_w = min(260.0, max(140.0, avail_w - ctrl_est - 20.0))
            _render_hero_search_pill(ctrl, pal, row2_search_w)
        else:
            imgui.same_line(spacing=14.0)
            _render_hero_search_pill(ctrl, pal, search_w)

        if show_filters or show_view_toggle:
            imgui.same_line(spacing=12.0)
            imgui.push_style_var(imgui.StyleVar_.frame_rounding, 14.0)
            if show_filters:
                for fkey, flbl in (("all", tr("bind_all")), ("movie", tr("bind_movies")), ("show", tr("bind_shows"))):
                    active = ctrl.media_filter == fkey
                    if active:
                        begin_primary_button_style(pal)
                    if imgui.button(f"{flbl}##sv_{fkey}"):
                        ctrl.media_filter = fkey
                    if active:
                        end_primary_button_style()
                    imgui.same_line(spacing=4.0)
            if show_view_toggle:
                is_grid = ctrl.view_mode == "grid"
                if imgui.button(f"{fa.ICON_FA_GRIP if is_grid else fa.ICON_FA_LIST}##sv_vmode", imgui.ImVec2(34.0, 30.0)):
                    ctrl.view_mode = "list" if is_grid else "grid"
            imgui.pop_style_var()
    imgui.end_child()


def _render_catalog_subview(
    ctrl: GuiController,
    textures: PosterTextureCache,
    pal: ThemePalette,
    fonts: FontPack,
) -> None:
    margin_x = 20.0
    avail_w = max(380.0, imgui.get_content_region_avail().x - margin_x * 2.0)

    _render_subview_header(ctrl, pal, fonts, show_filters=True, show_view_toggle=True)
    imgui.dummy(imgui.ImVec2(0.0, 8.0))

    filtered = ctrl.filtered_items()
    if filtered and ctrl.selected_item:
        imgui.set_cursor_pos_x(margin_x)
        _render_hero_stage(ctrl, textures, pal, fonts, avail_w, 300.0, show_side_cards=False, show_top_bar=False)
        imgui.dummy(imgui.ImVec2(0.0, 14.0))

    imgui.set_cursor_pos_x(margin_x)
    if imgui.begin_child("##subview_grid_wrap", imgui.ImVec2(avail_w, 0.0), imgui.ChildFlags_.none):
        if ctrl.is_loading:
            _render_centered_message(f"{fa.ICON_FA_SPINNER}  {tr('loading')}", pal, fonts)
        elif not filtered:
            hint = tr("no_results") if (ctrl.section == "menu-search" and ctrl.current_search_query) else tr("meta_empty_hint")
            _render_centered_message(hint, pal, fonts)
        elif ctrl.view_mode == "list":
            _render_list_table(ctrl, filtered, pal)
        else:
            inner_w = max(220.0, imgui.get_content_region_avail().x - 12.0)
            cols = max(2, int((inner_w + 14.0) // 170.0))
            spacing = 14.0
            card_w = (inner_w - spacing * (cols - 1)) / cols
            poster_h = card_w * 1.48
            dl = imgui.get_window_draw_list()
            for gpos, (orig_idx, it) in enumerate(filtered):
                if gpos % cols != 0:
                    imgui.same_line(spacing=spacing)
                _draw_poster_card(ctrl, textures, pal, fonts, dl, it, f"grid_{orig_idx}", card_w, poster_h, display_idx=orig_idx)

            imgui.spacing()
            if ctrl.has_more:
                if ctrl.is_loading_more:
                    imgui.text_colored(vec4(pal.text_muted), f"{fa.ICON_FA_SPINNER}  {tr('loading')}")
                elif imgui.button(f"{fa.ICON_FA_PLUS}  {tr('load_more')}", imgui.ImVec2(inner_w, 36.0)):
                    ctrl.load_next_page()
    imgui.end_child()


def _render_genres_grid(ctrl: GuiController, pal: ThemePalette, fonts: FontPack) -> None:
    margin_x = 20.0
    avail_w = max(320.0, imgui.get_content_region_avail().x - margin_x * 2.0)
    imgui.dummy(imgui.ImVec2(0.0, 10.0))
    imgui.set_cursor_pos_x(margin_x)
    if imgui.begin_child("##genres_wrap", imgui.ImVec2(avail_w, 0.0), imgui.ChildFlags_.none):
        if ctrl.is_loading:
            _render_centered_message(f"{fa.ICON_FA_SPINNER}  {tr('loading')}", pal, fonts)
        else:
            genres = ctrl.filtered_genres()
            inner_w = max(220.0, imgui.get_content_region_avail().x - 12.0)
            cols = max(2, int(inner_w // 215.0))
            spacing = 14.0
            card_w = (inner_w - spacing * (cols - 1)) / cols
            card_h = 84.0
            dl = imgui.get_window_draw_list()
            for i, g in enumerate(genres):
                if i % cols != 0:
                    imgui.same_line(spacing=spacing)
                pos = imgui.get_cursor_screen_pos()
                if imgui.invisible_button(f"##genre_{i}", imgui.ImVec2(card_w, card_h)):
                    ctrl.open_genre(g)
                hov = imgui.is_item_hovered()
                p1 = imgui.ImVec2(pos.x + card_w, pos.y + card_h)
                dl.add_rect_filled(pos, p1, u32(pal.card_hover if hov else pal.card), 12.0)
                dl.add_rect(pos, p1, u32(pal.primary if hov else pal.border), 12.0, 1.8 if hov else 1.0)
                p_b = push_font_sized(fonts.bold, fonts.size_bold)
                dl.add_text(imgui.ImVec2(pos.x + 16.0, pos.y + 18.0), u32(pal.text), sanitize_title(g.get("name", ""))[:26])
                pop_font_if(p_b)
                types = []
                if g.get("movie_id"):
                    types.append(tr("type_movies"))
                if g.get("show_id"):
                    types.append(tr("type_shows"))
                sub = " + ".join(types) if types else "Anime"
                p_sm = push_font_sized(fonts.small, fonts.size_small)
                dl.add_text(imgui.ImVec2(pos.x + 16.0, pos.y + 48.0), u32(pal.text_muted), sub)
                pop_font_if(p_sm)
    imgui.end_child()


def _render_seasonal_grid(ctrl: GuiController, pal: ThemePalette, fonts: FontPack) -> None:
    margin_x = 20.0
    avail_w = max(320.0, imgui.get_content_region_avail().x - margin_x * 2.0)
    imgui.dummy(imgui.ImVec2(0.0, 10.0))
    imgui.set_cursor_pos_x(margin_x)
    if imgui.begin_child("##seasonal_wrap", imgui.ImVec2(avail_w, 0.0), imgui.ChildFlags_.none):
        if imgui.button(f"{fa.ICON_FA_CHEVRON_LEFT}  {ctrl.seasonal_year - 1}"):
            ctrl.change_seasonal_year(-1)
        imgui.same_line()
        p_t = push_font_sized(fonts.title, fonts.size_title)
        imgui.text(str(ctrl.seasonal_year))
        pop_font_if(p_t)
        imgui.same_line()
        if imgui.button(f"{ctrl.seasonal_year + 1}  {fa.ICON_FA_CHEVRON_RIGHT}"):
            ctrl.change_seasonal_year(1)

        imgui.dummy(imgui.ImVec2(0.0, 14.0))
        inner_w = max(220.0, imgui.get_content_region_avail().x - 12.0)
        cols = min(4, max(2, int(inner_w // 210.0)))
        spacing = 14.0
        card_w = (inner_w - spacing * (cols - 1)) / cols
        card_h = 116.0
        dl = imgui.get_window_draw_list()
        for i, sc in enumerate(ctrl.seasons_list):
            if i % cols != 0:
                imgui.same_line(spacing=spacing)
            pos = imgui.get_cursor_screen_pos()
            if imgui.invisible_button(f"##season_{i}", imgui.ImVec2(card_w, card_h)):
                ctrl.open_seasonal_results(sc["code"], sc["year"])
            hov = imgui.is_item_hovered()
            p1 = imgui.ImVec2(pos.x + card_w, pos.y + card_h)
            dl.add_rect_filled(pos, p1, u32(pal.card_hover if hov else pal.card), 12.0)
            dl.add_rect(pos, p1, u32(pal.primary if hov else pal.border), 12.0, 1.8 if hov else 1.0)
            p_t = push_font_sized(fonts.title, fonts.size_title)
            dl.add_text(imgui.ImVec2(pos.x + 18.0, pos.y + 26.0), u32(pal.text), sc["name"])
            pop_font_if(p_t)
            dl.add_text(imgui.ImVec2(pos.x + 18.0, pos.y + 66.0), u32(pal.secondary), str(sc["year"]))
    imgui.end_child()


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
            selected = ctrl.selected_item is item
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


def _render_centered_message(text: str, pal: ThemePalette, fonts: FontPack) -> None:
    avail = imgui.get_content_region_avail()
    sz = imgui.calc_text_size(text)
    imgui.set_cursor_pos(imgui.ImVec2(max(12.0, (avail.x - sz.x) * 0.5), max(40.0, avail.y * 0.42)))
    p_b = push_font_sized(fonts.bold, fonts.size_bold)
    imgui.text_colored(vec4(pal.text_muted), text)
    pop_font_if(p_b)


def _render_update_banner(ctrl: GuiController, pal: ThemePalette) -> None:
    info = ctrl.available_update
    imgui.push_style_color(imgui.Col_.child_bg, vec4((0.06, 0.25, 0.17, 0.92)))
    imgui.push_style_var(imgui.StyleVar_.window_padding, imgui.ImVec2(16.0, 8.0))
    if imgui.begin_child("##update_banner", imgui.ImVec2(0.0, 42.0), imgui.ChildFlags_.none, _LOCKED_CHILD_FLAGS):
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
    imgui.pop_style_var()
    imgui.pop_style_color()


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
# Modals (Custom Non-Default UI: No Resize Triangle, Custom Switches)
# ------------------------------------------------------------------


def _center_next_modal(w: float, h: float) -> None:
    vp = imgui.get_main_viewport()
    mw = min(w, max(360.0, vp.work_size.x - 40.0))
    mh = min(h, max(280.0, vp.work_size.y - 40.0))
    imgui.set_next_window_pos(
        imgui.ImVec2(vp.work_pos.x + vp.work_size.x * 0.5, vp.work_pos.y + vp.work_size.y * 0.5),
        imgui.Cond_.always,
        imgui.ImVec2(0.5, 0.5),
    )
    imgui.set_next_window_size(imgui.ImVec2(mw, mh), imgui.Cond_.always)


def _modal_header(title: str, icon: str, pal: ThemePalette, fonts: FontPack, uid: str) -> bool:
    """Draw a sleek modal title bar + circular close button. Returns True if close clicked."""
    pad_x = imgui.get_style().window_padding.x
    max_title_w = max(140.0, imgui.get_window_width() - pad_x * 2.0 - 46.0)
    p_t = push_font_sized(fonts.title, fonts.size_title)
    imgui.align_text_to_frame_padding()
    imgui.text(_fit_text(f"{icon}   {title}", max_title_w))
    pop_font_if(p_t)

    btn_x = imgui.get_window_width() - pad_x - 32.0
    imgui.same_line(btn_x)
    imgui.push_style_var(imgui.StyleVar_.frame_rounding, 16.0)
    imgui.push_style_color(imgui.Col_.button, vec4(pal.card))
    imgui.push_style_color(imgui.Col_.button_hovered, vec4(pal.card_hover))
    closed = imgui.button(f"{fa.ICON_FA_XMARK}##close_{uid}", imgui.ImVec2(32.0, 32.0))
    imgui.pop_style_color(2)
    imgui.pop_style_var()
    return closed


def _render_drilldown_modal(ctrl: GuiController, pal: ThemePalette, fonts: FontPack) -> None:
    dd = ctrl.drilldown
    _center_next_modal(840.0, 560.0)
    opened, p_open = imgui.begin_popup_modal("##drilldown_modal", dd.open, _MODAL_STATIC_FLAGS)
    if not opened:
        return
    if not p_open or imgui.is_key_pressed(imgui.Key.escape):
        dd.open = False
        imgui.close_current_popup()
        imgui.end_popup()
        return

    title = sanitize_title(dd.show_item.title) if dd.show_item else ""
    if _modal_header(title, fa.ICON_FA_TV, pal, fonts, "dd"):
        dd.open = False
        imgui.close_current_popup()
        imgui.end_popup()
        return
    imgui.dummy(imgui.ImVec2(0.0, 4.0))
    imgui.separator()
    imgui.dummy(imgui.ImVec2(0.0, 6.0))

    if dd.error:
        imgui.text_colored(vec4(pal.red), dd.error)
    elif dd.loading_seasons:
        imgui.text_colored(vec4(pal.text_muted), f"{fa.ICON_FA_SPINNER}  {tr('loading')}")
    else:
        avail_h = imgui.get_content_region_avail().y
        panel_flags = imgui.ChildFlags_.borders | imgui.ChildFlags_.always_use_window_padding
        imgui.push_style_color(imgui.Col_.child_bg, vec4(pal.card))
        imgui.push_style_color(imgui.Col_.border, vec4(pal.border))
        imgui.push_style_var(imgui.StyleVar_.child_rounding, 10.0)
        imgui.push_style_var(imgui.StyleVar_.child_border_size, 1.0)
        imgui.push_style_var(imgui.StyleVar_.window_padding, imgui.ImVec2(12.0, 12.0))

        if not dd.is_anilist and dd.seasons:
            if imgui.begin_child("##seasons_col", imgui.ImVec2(190.0, avail_h), panel_flags):
                for idx, s in enumerate(dd.seasons):
                    sel = idx == dd.selected_season_idx
                    if sel:
                        begin_primary_button_style(pal)
                    else:
                        imgui.push_style_color(imgui.Col_.button, vec4((0.0, 0.0, 0.0, 0.0)))
                        imgui.push_style_color(imgui.Col_.button_hovered, vec4(pal.card_hover))
                        imgui.push_style_color(imgui.Col_.button_active, vec4(pal.card_hover))
                    imgui.push_style_var(imgui.StyleVar_.button_text_align, imgui.ImVec2(0.0, 0.5))
                    imgui.push_style_var(imgui.StyleVar_.frame_rounding, 9.0)
                    if imgui.button(f"  {tr('season_label', season=s.season)}##s_{idx}", imgui.ImVec2(-1.0, 34.0)):
                        ctrl.load_season_episodes(idx)
                    imgui.pop_style_var(2)
                    if sel:
                        end_primary_button_style()
                    else:
                        imgui.pop_style_color(3)
            imgui.end_child()
            imgui.same_line(spacing=12.0)

        if imgui.begin_child("##episodes_col", imgui.ImVec2(0.0, avail_h), panel_flags):
            if dd.loading_episodes:
                imgui.text_colored(vec4(pal.text_muted), f"{fa.ICON_FA_SPINNER}  {tr('loading')}")
            elif not dd.episodes:
                imgui.text_colored(vec4(pal.text_muted), tr("no_episodes"))
            else:
                if len(dd.episodes) > 1:
                    if imgui.button(f"{fa.ICON_FA_DOWNLOAD}  {tr('download_season')}", imgui.ImVec2(-1.0, 34.0)):
                        ctrl.download_episode_batch(0)
                    imgui.dummy(imgui.ImVec2(0.0, 6.0))

                watch_lbl = f"{fa.ICON_FA_PLAY} {tr('watch_action')}"
                play_btn_w = max(106.0, imgui.calc_text_size(watch_lbl).x + 26.0)
                dl_btn_w = 46.0
                for idx, ep in enumerate(dd.episodes):
                    ep_num = getattr(ep, "episode", idx + 1)
                    ep_title = sanitize_title(getattr(ep, "title", "")) or tr("episode_fallback", episode=ep_num)
                    row_lbl = f"E{ep_num:02d}  -  {ep_title}"

                    row_w = imgui.get_content_region_avail().x
                    text_w = max(120.0, row_w - dl_btn_w - play_btn_w - 22.0)
                    imgui.align_text_to_frame_padding()
                    imgui.text(_fit_text(row_lbl, text_w))
                    imgui.same_line(row_w - dl_btn_w - play_btn_w - 6.0)

                    begin_primary_button_style(pal)
                    if imgui.button(f"{watch_lbl}##ep_p_{idx}", imgui.ImVec2(play_btn_w, 30.0)):
                        ctrl.start_scraping(ep, [ep])
                    end_primary_button_style()
                    imgui.same_line(spacing=6.0)
                    if imgui.button(f"{fa.ICON_FA_DOWNLOAD}##ep_d_{idx}", imgui.ImVec2(dl_btn_w, 30.0)):
                        ctrl.download_episode_batch(idx)
                    imgui.separator()
        imgui.end_child()
        imgui.pop_style_var(3)
        imgui.pop_style_color(2)
    imgui.end_popup()


def _render_scraping_modal(ctrl: GuiController, pal: ThemePalette, fonts: FontPack) -> None:
    sc = ctrl.scraping
    _center_next_modal(540.0, 220.0)
    opened, _ = imgui.begin_popup_modal("##scraping_modal", sc.open, _MODAL_STATIC_FLAGS)
    if not opened:
        return
    if not sc.open:
        imgui.close_current_popup()
        imgui.end_popup()
        return

    item_title = sanitize_title(sc.item.title) if sc.item else ""
    p_b = push_font_sized(fonts.bold, fonts.size_bold)
    imgui.text(tr("scraping_title", title=item_title))
    pop_font_if(p_b)
    imgui.spacing()

    imgui.progress_bar(sc.dialog.percent / 100.0, imgui.ImVec2(-1.0, 24.0), f"{sc.dialog.percent}%")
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
    if imgui.button(tr("btn_cancel"), imgui.ImVec2(140.0, 34.0)):
        ctrl.cancel_scraping()
        imgui.close_current_popup()
    imgui.end_popup()


def _format_source_info(raw: Any) -> str:
    return (
        str(raw or "")
        .replace("\U0001f464", f"{fa.ICON_FA_USERS} ")
        .replace("\U0001f4be", f"{fa.ICON_FA_HARD_DRIVE} ")
    )


def _render_sources_modal(ctrl: GuiController, pal: ThemePalette, fonts: FontPack) -> None:
    st = ctrl.sources
    _center_next_modal(980.0, 620.0)
    opened, p_open = imgui.begin_popup_modal("##sources_modal", st.open, _MODAL_STATIC_FLAGS)
    if not opened:
        return
    if not p_open or imgui.is_key_pressed(imgui.Key.escape):
        st.open = False
        imgui.close_current_popup()
        imgui.end_popup()
        return

    if st.item:
        base_t = sanitize_title(st.item.title)
        sh = getattr(st.item, "show_item", None)
        ep_ref = getattr(st.item, "ref", None)
        if ep_ref and getattr(ep_ref, "is_episode", False):
            sh_t = sanitize_title(sh.title) if sh else ""
            code = f"S{getattr(st.item, 'season', 1):02d}E{getattr(st.item, 'episode', 1):02d}"
            title = f"{sh_t} {code} - {base_t}".strip(" -") if sh_t else f"{code} - {base_t}"
        else:
            title = base_t
    else:
        title = tr("source_select_title")
    if _modal_header(title, fa.ICON_FA_SERVER, pal, fonts, "src"):
        st.open = False
        imgui.close_current_popup()
        imgui.end_popup()
        return
    imgui.dummy(imgui.ImVec2(0.0, 4.0))

    imgui.push_style_var(imgui.StyleVar_.frame_rounding, 14.0)
    bar_right = imgui.get_window_pos().x + imgui.get_window_width() - imgui.get_style().window_padding.x
    first_in_row = True

    def _flow_btn(lbl: str, active: bool = False) -> bool:
        nonlocal first_in_row
        bw = imgui.calc_text_size(lbl).x + 26.0
        if not first_in_row and (imgui.get_item_rect_max().x + 6.0 + bw) <= bar_right:
            imgui.same_line(spacing=6.0)
        first_in_row = False
        if active:
            begin_primary_button_style(pal)
        clicked = imgui.button(lbl)
        if active:
            end_primary_button_style()
        return clicked

    total_cnt, tor_cnt, web_cnt = ctrl.get_source_counts()
    for tkey, tlbl in (
        ("all", f"{tr('bind_tab_all')} ({total_cnt})"),
        ("torrents", f"{tr('bind_tab_torrents')} ({tor_cnt})"),
        ("web", f"{tr('bind_tab_web')} ({web_cnt})"),
    ):
        if _flow_btn(tlbl, st.type_filter == tkey):
            st.type_filter = tkey
            st.selected_idx = 0

    q_cycles = ("all", "1080p+", "720p+")
    if _flow_btn(f"{tr('bind_quality')}: {st.quality_filter.upper()}"):
        st.quality_filter = q_cycles[(q_cycles.index(st.quality_filter) + 1) % len(q_cycles)]
        st.selected_idx = 0

    l_cycles = ("all", "pl", "en")
    if _flow_btn(f"{tr('bind_lang')}: {st.lang_filter.upper()}"):
        st.lang_filter = l_cycles[(l_cycles.index(st.lang_filter) + 1) % len(l_cycles)]
        st.selected_idx = 0

    if st.type_filter == "torrents":
        s_cycles = ("default", "seeds", "size")
        s_lbl = {"default": tr("sort_recommended"), "seeds": tr("sort_seeds"), "size": tr("sort_size")}[st.sort_mode]
        if _flow_btn(s_lbl):
            st.sort_mode = s_cycles[(s_cycles.index(st.sort_mode) + 1) % len(s_cycles)]

    if st.statuses and _flow_btn(tr("scraper_diag_btn"), st.show_diag):
        st.show_diag = not st.show_diag
    imgui.pop_style_var()

    imgui.dummy(imgui.ImVec2(0.0, 4.0))
    imgui.separator()
    imgui.dummy(imgui.ImVec2(0.0, 8.0))

    filtered = ctrl.get_filtered_sources()
    avail = imgui.get_content_region_avail()
    left_w = avail.x * 0.64

    if st.show_diag:
        _render_scraper_status_table(st.statuses, pal, avail.y - 44.0)
        if imgui.button(tr("btn_back")):
            st.show_diag = False
        imgui.end_popup()
        return

    panel_flags = imgui.ChildFlags_.borders | imgui.ChildFlags_.always_use_window_padding
    imgui.push_style_color(imgui.Col_.child_bg, vec4(pal.card))
    imgui.push_style_color(imgui.Col_.border, vec4(pal.border))
    imgui.push_style_var(imgui.StyleVar_.child_rounding, 10.0)
    imgui.push_style_var(imgui.StyleVar_.child_border_size, 1.0)
    imgui.push_style_var(imgui.StyleVar_.window_padding, imgui.ImVec2(12.0, 12.0))
    imgui.push_style_var(imgui.StyleVar_.cell_padding, imgui.ImVec2(8.0, 7.0))

    if imgui.begin_child("##sources_list_col", imgui.ImVec2(left_w, avail.y), panel_flags):
        flags = (
            imgui.TableFlags_.row_bg
            | imgui.TableFlags_.borders_inner_h
            | imgui.TableFlags_.sizing_stretch_prop
            | imgui.TableFlags_.no_saved_settings
        )
        if imgui.begin_table("##sources_tbl", 4, flags):
            imgui.table_setup_column(tr("col_provider_type"), imgui.TableColumnFlags_.width_stretch, 0.30)
            imgui.table_setup_column(tr("col_quality"), imgui.TableColumnFlags_.width_fixed, 74.0)
            imgui.table_setup_column(tr("col_lang"), imgui.TableColumnFlags_.width_fixed, 54.0)
            imgui.table_setup_column(tr("col_info"), imgui.TableColumnFlags_.width_stretch, 0.50)
            imgui.table_headers_row()

            for idx, s in enumerate(filtered):
                imgui.table_next_row()
                imgui.table_set_column_index(0)
                is_tor = is_torrent_source(s)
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
                imgui.text_colored(vec4(pal.text_muted), _format_source_info(s.meta.get("info", "")))
            imgui.end_table()
    imgui.end_child()

    imgui.same_line(spacing=12.0)
    if imgui.begin_child("##sources_detail_col", imgui.ImVec2(0.0, avail.y), panel_flags):
        if not filtered:
            imgui.text_colored(vec4(pal.text_muted), re.sub(r"\[/?[a-z_]+\]", "", tr("no_matching_sources")))
        else:
            st.selected_idx = min(st.selected_idx, len(filtered) - 1)
            cur = filtered[st.selected_idx]
            p_b = push_font_sized(fonts.bold, fonts.size_bold)
            imgui.text_colored(vec4(pal.secondary), tr("detail_title"))
            pop_font_if(p_b)
            imgui.separator()
            imgui.spacing()

            fn = _format_source_info(cur.meta.get("filename") or cur.meta.get("info") or tr("no_filename"))
            imgui.text_colored(vec4(pal.text_muted), tr("detail_filename_label"))
            imgui.push_text_wrap_pos(0.0)
            imgui.text(fn)
            imgui.pop_text_wrap_pos()
            imgui.spacing()

            imgui.text(f"{tr('detail_quality_label')}  {cur.meta.get('quality', 'UNK')}")
            imgui.text(f"{tr('detail_lang_label')}  {cur.meta.get('language', 'EN').upper()}")
            imgui.text(f"{tr('detail_provider_label')}  {cur.provider}")
            imgui.text(f"{tr('detail_hosting_label')}  {cur.hosting.upper()}")
            imgui.dummy(imgui.ImVec2(0.0, 10.0))

            imgui.push_style_var(imgui.StyleVar_.frame_rounding, 16.0)
            begin_primary_button_style(pal)
            if imgui.button(f"{fa.ICON_FA_PLAY}  {tr('bind_stream_mpv')}", imgui.ImVec2(-1.0, 38.0)):
                ctrl.start_stream(cur)
            end_primary_button_style()
            imgui.dummy(imgui.ImVec2(0.0, 4.0))
            if imgui.button(f"{fa.ICON_FA_DOWNLOAD}  {tr('bind_download')}", imgui.ImVec2(-1.0, 34.0)):
                cands = [cur] + [x for x in filtered if x != cur]
                ctrl.start_download(cands, st.queue or [cur.ffitem])
            imgui.pop_style_var()
    imgui.end_child()
    imgui.pop_style_var(4)
    imgui.pop_style_color(2)
    imgui.end_popup()


def _render_scraper_status_table(statuses: dict[str, Any], pal: ThemePalette, height: float) -> None:
    imgui.push_style_color(imgui.Col_.child_bg, vec4(pal.card))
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
    imgui.pop_style_color()


def _render_stream_modal(ctrl: GuiController, pal: ThemePalette, fonts: FontPack) -> None:
    st = ctrl.stream
    _center_next_modal(520.0, 190.0)
    opened, _ = imgui.begin_popup_modal("##stream_modal", st.open, _MODAL_STATIC_FLAGS)
    if not opened:
        return
    if not st.open:
        imgui.close_current_popup()
        imgui.end_popup()
        return

    p_b = push_font_sized(fonts.bold, fonts.size_bold)
    imgui.text(f"{fa.ICON_FA_PLAY}  {st.status_text}")
    pop_font_if(p_b)
    imgui.spacing()
    imgui.progress_bar(st.progress, imgui.ImVec2(-1.0, 24.0))
    imgui.spacing()
    if not st.playing_in_mpv and imgui.button(tr("btn_cancel"), imgui.ImVec2(140.0, 32.0)):
        ctrl.cancel_stream()
        imgui.close_current_popup()
    imgui.end_popup()


def _render_download_progress_modal(ctrl: GuiController, pal: ThemePalette, fonts: FontPack) -> None:
    dm = ctrl.dl_modal
    _center_next_modal(540.0, 200.0)
    opened, _ = imgui.begin_popup_modal("##download_progress_modal", dm.open, _MODAL_STATIC_FLAGS)
    if not opened:
        return
    if not dm.open:
        imgui.close_current_popup()
        imgui.end_popup()
        return

    p_b = push_font_sized(fonts.bold, fonts.size_bold)
    imgui.text(tr("dl_file_label", filename=dl_tracker.filename))
    pop_font_if(p_b)
    imgui.spacing()
    imgui.progress_bar(dl_tracker.percent / 100.0, imgui.ImVec2(-1.0, 24.0), f"{dl_tracker.percent}%")
    speed_str = tr("dl_speed", speed=dl_tracker.speed) if dl_tracker.state == "running" else ""
    imgui.text(tr("dl_state_label", state=dl_tracker.state, speed_str=speed_str))
    if dm.total_queue > 1:
        imgui.text_colored(vec4(pal.secondary), tr("dl_queue_ep", current=dm.current_idx + 1, total=dm.total_queue))
    imgui.end_popup()


def _render_downloads_modal(ctrl: GuiController, pal: ThemePalette, fonts: FontPack) -> None:
    _center_next_modal(780.0, 490.0)
    opened, p_open = imgui.begin_popup_modal("##downloads_modal", ctrl.downloads_open, _MODAL_STATIC_FLAGS)
    if not opened:
        return
    if not p_open or imgui.is_key_pressed(imgui.Key.escape):
        ctrl.downloads_open = False
        imgui.close_current_popup()
        imgui.end_popup()
        return

    if _modal_header(tr("downloads_title"), fa.ICON_FA_DOWNLOAD, pal, fonts, "dls"):
        ctrl.downloads_open = False
        imgui.close_current_popup()
        imgui.end_popup()
        return
    imgui.dummy(imgui.ImVec2(0.0, 4.0))
    imgui.separator()
    imgui.dummy(imgui.ImVec2(0.0, 6.0))

    has_live_dl = bool(dl_tracker.filename) and dl_tracker.state not in ("finished", "broken", "stopped", "")
    panel_flags = imgui.ChildFlags_.borders | imgui.ChildFlags_.always_use_window_padding
    imgui.push_style_color(imgui.Col_.child_bg, vec4(pal.card))
    imgui.push_style_color(imgui.Col_.border, vec4(pal.border))
    imgui.push_style_var(imgui.StyleVar_.child_rounding, 10.0)
    imgui.push_style_var(imgui.StyleVar_.child_border_size, 1.0)
    imgui.push_style_var(imgui.StyleVar_.window_padding, imgui.ImVec2(12.0, 12.0))
    if imgui.begin_child("##dl_hist_card", imgui.ImVec2(0.0, 0.0), panel_flags):
        if not has_live_dl and not dl_tracker.history:
            _render_centered_message(tr("no_results"), pal, fonts)
        elif imgui.begin_table("##dl_hist_tbl", 4, imgui.TableFlags_.row_bg | imgui.TableFlags_.borders_inner_h | imgui.TableFlags_.sizing_stretch_prop | imgui.TableFlags_.no_saved_settings):
            imgui.table_setup_column(tr("col_file"), imgui.TableColumnFlags_.width_stretch, 0.50)
            imgui.table_setup_column(tr("col_status"), imgui.TableColumnFlags_.width_fixed, 120.0)
            imgui.table_setup_column(tr("col_progress"), imgui.TableColumnFlags_.width_fixed, 80.0)
            imgui.table_setup_column(tr("col_speed"), imgui.TableColumnFlags_.width_fixed, 100.0)
            imgui.table_headers_row()

            if has_live_dl:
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
    imgui.end_child()
    imgui.pop_style_var(3)
    imgui.pop_style_color(2)

    imgui.end_popup()


def _log_line_color(line: str, pal: ThemePalette) -> tuple[float, float, float, float]:
    low = line.lower()
    if any(t in low for t in ("error", "traceback", "exception", "failed", "błąd", "<3>", "<4>")):
        return pal.red
    if "warn" in low or "deprecated" in low:
        return pal.gold
    if any(t in low for t in ("[torrentio", "[seadex", "[sources", "ok (", "cloudflare")):
        return pal.green
    return pal.text


def _render_logs_modal(ctrl: GuiController, pal: ThemePalette, fonts: FontPack) -> None:
    lg = ctrl.logs
    _center_next_modal(920.0, 600.0)
    opened, p_open = imgui.begin_popup_modal("##logs_modal", lg.open, _MODAL_STATIC_FLAGS)
    if not opened:
        return
    if not p_open or imgui.is_key_pressed(imgui.Key.escape):
        lg.open = False
        imgui.close_current_popup()
        imgui.end_popup()
        return

    if _modal_header(tr("logs_title"), fa.ICON_FA_FILE_LINES, pal, fonts, "logs"):
        lg.open = False
        imgui.close_current_popup()
        imgui.end_popup()
        return

    filtered = ctrl.get_filtered_logs()
    p_sm = push_font_sized(fonts.small, fonts.size_small)
    sub = _fit_text(f"{lg.log_path}  ({len(filtered)} / {len(lg.lines)})", imgui.get_content_region_avail().x - 8.0)
    imgui.text_colored(vec4(pal.text_muted), sub)
    pop_font_if(p_sm)
    imgui.dummy(imgui.ImVec2(0.0, 4.0))

    # Filter input + flow-wrapped action pills
    bar_right = imgui.get_window_pos().x + imgui.get_window_width() - imgui.get_style().window_padding.x
    imgui.push_style_color(imgui.Col_.frame_bg, vec4(pal.surface))
    imgui.push_style_color(imgui.Col_.border, vec4(pal.border))
    imgui.push_style_var(imgui.StyleVar_.frame_rounding, 14.0)
    imgui.push_style_var(imgui.StyleVar_.frame_border_size, 1.0)
    imgui.push_style_var(imgui.StyleVar_.frame_padding, imgui.ImVec2(12.0, 6.0))
    imgui.set_next_item_width(min(185.0, max(130.0, imgui.get_content_region_avail().x * 0.21)))
    _, new_f = imgui.input_text_with_hint("##logs_filter_inp", f"{fa.ICON_FA_MAGNIFYING_GLASS}  {tr('logs_filter_ph')}", lg.filter_text)
    lg.filter_text = new_f

    def _log_pill(lbl: str, active: bool = False) -> bool:
        bw = imgui.calc_text_size(lbl).x + 26.0
        if (imgui.get_item_rect_max().x + 6.0 + bw) <= bar_right:
            imgui.same_line(spacing=6.0)
        if active:
            begin_primary_button_style(pal)
        clicked = imgui.button(lbl)
        if active:
            end_primary_button_style()
        return clicked

    if _log_pill(tr("bind_all"), not lg.only_errors):
        lg.only_errors = False
    if _log_pill(tr("logs_only_errors"), lg.only_errors):
        lg.only_errors = True
    if _log_pill(f"{fa.ICON_FA_BUG}  {tr('logs_verbose')}", lg.verbose_fflog):
        ctrl.toggle_verbose_logs()
    if _log_pill(f"{fa.ICON_FA_ARROWS_DOWN_TO_LINE}  {tr('logs_auto_scroll')}", lg.auto_scroll):
        lg.auto_scroll = not lg.auto_scroll
        if lg.auto_scroll:
            lg.scroll_to_bottom = True
    if _log_pill(f"{fa.ICON_FA_ROTATE}  {tr('bind_refresh')}"):
        ctrl.refresh_logs(scroll_bottom=True)
    if _log_pill(f"{fa.ICON_FA_COPY}  {tr('logs_copy')}"):
        imgui.set_clipboard_text("\n".join(filtered))
        ctrl.notify(tr("logs_copied"), severity="success")
    if _log_pill(f"{fa.ICON_FA_TRASH}  {tr('logs_clear')}"):
        ctrl.clear_logs()

    imgui.pop_style_var(3)
    imgui.pop_style_color(2)
    imgui.dummy(imgui.ImVec2(0.0, 4.0))
    imgui.separator()
    imgui.dummy(imgui.ImVec2(0.0, 6.0))

    panel_flags = imgui.ChildFlags_.borders | imgui.ChildFlags_.always_use_window_padding
    imgui.push_style_color(imgui.Col_.child_bg, vec4(pal.card))
    imgui.push_style_color(imgui.Col_.border, vec4(pal.border))
    imgui.push_style_var(imgui.StyleVar_.child_rounding, 10.0)
    imgui.push_style_var(imgui.StyleVar_.child_border_size, 1.0)
    imgui.push_style_var(imgui.StyleVar_.window_padding, imgui.ImVec2(12.0, 12.0))
    if imgui.begin_child("##logs_card", imgui.ImVec2(0.0, 0.0), panel_flags):
        if not filtered:
            _render_centered_message(tr("logs_empty"), pal, fonts)
        else:
            p_sm = push_font_sized(fonts.small, fonts.size_small)
            imgui.push_text_wrap_pos(0.0)
            for ln in filtered:
                if ln:
                    imgui.text_colored(vec4(_log_line_color(ln, pal)), ln)
            imgui.pop_text_wrap_pos()
            pop_font_if(p_sm)
            if lg.scroll_to_bottom:
                imgui.set_scroll_here_y(1.0)
                lg.scroll_to_bottom = False
    imgui.end_child()
    imgui.pop_style_var(3)
    imgui.pop_style_color(2)
    imgui.end_popup()


# ------------------------------------------------------------------
# Custom Modern Settings Modal (Left Category Rail + Card Rows + Pill Switches)
# ------------------------------------------------------------------


def _setting_row_split(label: str, pal: ThemePalette, fonts: FontPack, ctrl_w: float, draw_ctrl) -> None:
    """Render clean left label + right-aligned custom control inside a setting card."""
    avail_w = imgui.get_content_region_avail().x
    p_b = push_font_sized(fonts.bold, fonts.size_bold)
    imgui.align_text_to_frame_padding()
    imgui.text(_fit_text(label.rstrip(":"), max(120.0, avail_w - ctrl_w - 18.0)))
    pop_font_if(p_b)

    imgui.same_line(max(140.0, avail_w - ctrl_w))
    draw_ctrl()


def _setting_input_row(uid: str, label: str, val: str, pal: ThemePalette, fonts: FontPack, password: bool = False) -> str:
    p_b = push_font_sized(fonts.bold, fonts.size_bold)
    imgui.text(label.rstrip(":"))
    pop_font_if(p_b)
    imgui.push_style_color(imgui.Col_.frame_bg, vec4(pal.surface))
    imgui.push_style_color(imgui.Col_.frame_bg_hovered, vec4(pal.card_hover))
    imgui.push_style_var(imgui.StyleVar_.frame_rounding, 9.0)
    imgui.set_next_item_width(-1.0)
    flags = imgui.InputTextFlags_.password if password else 0
    _, new_val = imgui.input_text(f"##sinp_{uid}", val, flags)
    imgui.pop_style_var()
    imgui.pop_style_color(2)
    return new_val


def _render_settings_modal(ctrl: GuiController, pal: ThemePalette, fonts: FontPack) -> None:
    s = ctrl.settings_draft
    _center_next_modal(840.0, 580.0)
    opened, p_open = imgui.begin_popup_modal("##settings_modal", s.open, _MODAL_STATIC_FLAGS)
    if not opened:
        return
    if not p_open or imgui.is_key_pressed(imgui.Key.escape):
        s.open = False
        imgui.close_current_popup()
        imgui.end_popup()
        return

    if _modal_header(tr("settings_title"), fa.ICON_FA_GEAR, pal, fonts, "settings"):
        s.open = False
        imgui.close_current_popup()
        imgui.end_popup()
        return

    p_sm = push_font_sized(fonts.small, fonts.size_small)
    imgui.text_colored(vec4(pal.text_muted), tr("settings_hint"))
    pop_font_if(p_sm)
    imgui.dummy(imgui.ImVec2(0.0, 6.0))
    imgui.separator()
    imgui.dummy(imgui.ImVec2(0.0, 8.0))

    body_h = imgui.get_content_region_avail().y - 74.0
    nav_w = 186.0

    # Left Category Rail (symmetric padding, non-scrollable, crisp hairline border)
    imgui.push_style_color(imgui.Col_.child_bg, vec4(pal.rail))
    imgui.push_style_color(imgui.Col_.border, vec4(pal.border))
    imgui.push_style_var(imgui.StyleVar_.window_padding, imgui.ImVec2(10.0, 10.0))
    imgui.push_style_var(imgui.StyleVar_.child_border_size, 1.0)
    rail_flags = imgui.ChildFlags_.borders | imgui.ChildFlags_.always_use_window_padding
    if imgui.begin_child("##set_nav_rail", imgui.ImVec2(nav_w, body_h), rail_flags, _LOCKED_CHILD_FLAGS):
        tabs = [
            (0, fa.ICON_FA_SLIDERS, tr("tab_general")),
            (1, fa.ICON_FA_FOLDER_OPEN, tr("tab_paths")),
            (2, fa.ICON_FA_MAGNET, tr("tab_torrents")),
            (3, fa.ICON_FA_SIGNAL, tr("tab_discord")),
            (4, fa.ICON_FA_ROTATE, tr("tab_updates")),
        ]
        for tidx, ticon, tlbl in tabs:
            active = s.active_tab == tidx
            if active:
                begin_primary_button_style(pal)
            else:
                imgui.push_style_color(imgui.Col_.button, vec4((0.0, 0.0, 0.0, 0.0)))
                imgui.push_style_color(imgui.Col_.button_hovered, vec4(pal.card))
                imgui.push_style_color(imgui.Col_.button_active, vec4(pal.card_hover))
            imgui.push_style_var(imgui.StyleVar_.button_text_align, imgui.ImVec2(0.0, 0.5))
            imgui.push_style_var(imgui.StyleVar_.frame_rounding, 9.0)
            if imgui.button(f"  {ticon}   {tlbl}##stab_{tidx}", imgui.ImVec2(-1.0, 36.0)):
                s.active_tab = tidx
            imgui.pop_style_var(2)
            if active:
                end_primary_button_style()
            else:
                imgui.pop_style_color(3)
    imgui.end_child()
    imgui.pop_style_var(2)
    imgui.pop_style_color(2)

    imgui.same_line(spacing=14.0)

    # Right Scrollable Settings Content Cards
    if imgui.begin_child("##set_content_pane", imgui.ImVec2(0.0, body_h), imgui.ChildFlags_.none):
        ctrl_col_w = 262.0
        if s.active_tab == 0:
            def _lang_appearance():
                _setting_row_split(
                    tr("set_ui_lang"), pal, fonts, ctrl_col_w,
                    lambda: setattr(s, "ui_lang", segmented_control("uilang", s.ui_lang, [("en", "English"), ("pl", "Polski")], pal, ctrl_col_w)),
                )
                imgui.dummy(imgui.ImVec2(0.0, 4.0))
                imgui.separator()
                imgui.dummy(imgui.ImVec2(0.0, 4.0))
                _setting_row_split(
                    tr("set_theme"), pal, fonts, ctrl_col_w,
                    lambda: setattr(s, "theme", styled_dropdown("theme", s.theme, [("fanfilm-purple", tr("gui_theme_purple")), ("fanfilm-gold", tr("gui_theme_gold")), ("fanfilm-crimson", tr("gui_theme_crimson"))], pal, ctrl_col_w)),
                )

            setting_card("gen_ui", pal, _lang_appearance)

            def _sources_playback():
                _setting_row_split(
                    tr("set_sources_lang"), pal, fonts, ctrl_col_w,
                    lambda: setattr(s, "providers_lang", styled_dropdown("plang", s.providers_lang, [("Polish", tr("opt_lang_pl")), ("English", tr("opt_lang_en")), ("Polish+English", tr("opt_lang_both"))], pal, ctrl_col_w)),
                )
                imgui.dummy(imgui.ImVec2(0.0, 4.0))
                imgui.separator()
                imgui.dummy(imgui.ImVec2(0.0, 4.0))
                _setting_row_split(
                    tr("set_anime_title"), pal, fonts, ctrl_col_w,
                    lambda: setattr(s, "anime_title_lang", segmented_control("atitle", s.anime_title_lang, [("romaji", "Romaji"), ("english", "English")], pal, ctrl_col_w)),
                )
                imgui.dummy(imgui.ImVec2(0.0, 4.0))
                imgui.separator()
                imgui.dummy(imgui.ImVec2(0.0, 4.0))
                _setting_row_split(
                    tr("set_adv_mode"), pal, fonts, 46.0,
                    lambda: setattr(s, "advanced_mode", toggle_switch("adv", s.advanced_mode, pal)),
                )

            setting_card("gen_src", pal, _sources_playback)

        elif s.active_tab == 1:
            def _paths():
                s.movie_path = _setting_input_row("mpath", tr("set_movie_path"), s.movie_path, pal, fonts)
                imgui.dummy(imgui.ImVec2(0.0, 8.0))
                s.tv_path = _setting_input_row("tpath", tr("set_tv_path"), s.tv_path, pal, fonts)

            setting_card("paths_card", pal, _paths)

        elif s.active_tab == 2:
            def _tor_engine():
                _setting_row_split(
                    tr("set_torrentio_enable"), pal, fonts, 46.0,
                    lambda: setattr(s, "torrentio_enabled", toggle_switch("tor_en", s.torrentio_enabled, pal)),
                )
                imgui.dummy(imgui.ImVec2(0.0, 6.0))
                _setting_row_split(
                    tr("set_torrent_engine"), pal, fonts, ctrl_col_w,
                    lambda: setattr(s, "torrent_engine", segmented_control("teng", s.torrent_engine, [("qbittorrent", "qBittorrent"), ("webtorrent", "WebTorrent")], pal, ctrl_col_w)),
                )
                imgui.dummy(imgui.ImVec2(0.0, 8.0))
                s.torrentio_url = _setting_input_row("turl", tr("set_torrentio_url"), s.torrentio_url, pal, fonts)
                imgui.dummy(imgui.ImVec2(0.0, 6.0))
                s.qb_url = _setting_input_row("qurl", tr("set_qb_url"), s.qb_url, pal, fonts)
                imgui.dummy(imgui.ImVec2(0.0, 6.0))
                s.qb_user = _setting_input_row("quser", tr("set_qb_user"), s.qb_user, pal, fonts)
                imgui.dummy(imgui.ImVec2(0.0, 6.0))
                s.qb_pass = _setting_input_row("qpass", tr("set_qb_pass"), s.qb_pass, pal, fonts, password=True)
                imgui.dummy(imgui.ImVec2(0.0, 6.0))
                s.buf_threshold = _setting_input_row("tbuf", tr("set_buf_threshold"), s.buf_threshold, pal, fonts)

            setting_card("tor_main", pal, _tor_engine)

            def _tor_seed():
                _setting_row_split(
                    tr("set_seeding_limits"), pal, fonts, 46.0,
                    lambda: setattr(s, "seeding_limits", toggle_switch("seedlim", s.seeding_limits, pal)),
                )
                imgui.dummy(imgui.ImVec2(0.0, 6.0))
                s.ratio_limit = _setting_input_row("srat", tr("set_ratio_limit"), s.ratio_limit, pal, fonts)
                imgui.dummy(imgui.ImVec2(0.0, 6.0))
                s.time_limit = _setting_input_row("stim", tr("set_time_limit"), s.time_limit, pal, fonts)
                imgui.dummy(imgui.ImVec2(0.0, 8.0))
                _setting_row_split(
                    tr("set_seed_action"), pal, fonts, ctrl_col_w,
                    lambda: setattr(s, "seed_action", styled_dropdown("sact", s.seed_action, [("stop", tr("opt_seed_stop")), ("delete", tr("opt_seed_delete"))], pal, ctrl_col_w)),
                )

            setting_card("tor_seed", pal, _tor_seed)

        elif s.active_tab == 3:
            def _discord_main():
                _setting_row_split(
                    tr("set_rpc_enable"), pal, fonts, 46.0,
                    lambda: setattr(s, "discord_enabled", toggle_switch("rpc_en", s.discord_enabled, pal)),
                )
                imgui.dummy(imgui.ImVec2(0.0, 6.0))
                s.discord_client_id = _setting_input_row("rpcid", tr("set_rpc_client_id"), s.discord_client_id, pal, fonts)

            setting_card("rpc_main", pal, _discord_main)

            def _discord_opts():
                for key, label_key in (
                    ("rpc_menu", "set_rpc_menu"),
                    ("rpc_scraping", "set_rpc_scraping"),
                    ("rpc_watching", "set_rpc_watching"),
                    ("rpc_time", "set_rpc_time"),
                    ("rpc_images", "set_rpc_images"),
                ):
                    _setting_row_split(
                        tr(label_key), pal, fonts, 46.0,
                        lambda k=key: setattr(s, k, toggle_switch(k, getattr(s, k), pal)),
                    )
                    imgui.dummy(imgui.ImVec2(0.0, 4.0))

            setting_card("rpc_opts", pal, _discord_opts)

        elif s.active_tab == 4:
            def _updates():
                p_b = push_font_sized(fonts.bold, fonts.size_bold)
                imgui.text(tr("set_current_version", version=__version__))
                pop_font_if(p_b)
                imgui.dummy(imgui.ImVec2(0.0, 6.0))
                _setting_row_split(
                    tr("set_update_check"), pal, fonts, 46.0,
                    lambda: setattr(s, "update_check", toggle_switch("updchk", s.update_check, pal)),
                )
                imgui.dummy(imgui.ImVec2(0.0, 8.0))
                if ctrl.update_status_msg:
                    imgui.text_colored(vec4(pal.secondary), ctrl.update_status_msg)
                    imgui.dummy(imgui.ImVec2(0.0, 6.0))
                chk_lbl = f"{fa.ICON_FA_ROTATE}  {tr('btn_check_updates')}"
                chk_w = max(200.0, imgui.calc_text_size(chk_lbl).x + 36.0)
                if imgui.button(chk_lbl, imgui.ImVec2(chk_w, 34.0)):
                    ctrl.check_updates_async(manual=True)
                if ctrl.available_update and not ctrl.update_installed and not ctrl.update_installing:
                    imgui.same_line(spacing=8.0)
                    inst_lbl = tr("btn_install_update")
                    inst_w = max(160.0, imgui.calc_text_size(inst_lbl).x + 36.0)
                    begin_primary_button_style(pal)
                    if imgui.button(inst_lbl, imgui.ImVec2(inst_w, 34.0)):
                        ctrl.install_update_async()
                    end_primary_button_style()

            setting_card("upd_card", pal, _updates)
    imgui.end_child()

    # Clean bottom footer bar right-aligned
    imgui.dummy(imgui.ImVec2(0.0, 4.0))
    imgui.separator()
    imgui.dummy(imgui.ImVec2(0.0, 6.0))

    footer_right = imgui.get_window_width() - imgui.get_style().window_padding.x - 252.0
    imgui.set_cursor_pos_x(max(18.0, footer_right))
    imgui.push_style_var(imgui.StyleVar_.frame_rounding, 18.0)
    if imgui.button(tr("btn_cancel"), imgui.ImVec2(118.0, 36.0)):
        s.open = False
        imgui.close_current_popup()
    imgui.same_line(spacing=10.0)
    begin_primary_button_style(pal)
    if imgui.button(f"{fa.ICON_FA_CHECK}  {tr('btn_save')}", imgui.ImVec2(124.0, 36.0)):
        ctrl.save_settings()
        imgui.close_current_popup()
    end_primary_button_style()
    imgui.pop_style_var()
    imgui.end_popup()


def _render_confirm_modal(ctrl: GuiController, pal: ThemePalette, fonts: FontPack) -> None:
    cm = ctrl.confirm
    _center_next_modal(460.0, 180.0)
    opened, p_open = imgui.begin_popup_modal("##confirm_modal", cm.open, _MODAL_STATIC_FLAGS)
    if not opened:
        return
    if not p_open:
        cm.open = False
        imgui.close_current_popup()
        imgui.end_popup()
        return

    p_b = push_font_sized(fonts.bold, fonts.size_bold)
    imgui.text_colored(vec4(pal.secondary), cm.title)
    pop_font_if(p_b)
    imgui.separator()
    imgui.dummy(imgui.ImVec2(0.0, 4.0))
    imgui.push_text_wrap_pos(0.0)
    imgui.text(cm.message)
    imgui.pop_text_wrap_pos()
    imgui.dummy(imgui.ImVec2(0.0, 12.0))

    imgui.push_style_var(imgui.StyleVar_.frame_rounding, 16.0)
    begin_primary_button_style(pal)
    if imgui.button(tr("btn_yes"), imgui.ImVec2(105.0, 34.0)):
        cb = cm.on_confirm
        cm.open = False
        imgui.close_current_popup()
        if cb:
            cb()
    end_primary_button_style()
    imgui.same_line(spacing=10.0)
    if imgui.button(tr("btn_no"), imgui.ImVec2(105.0, 34.0)):
        cb = cm.on_cancel
        cm.open = False
        imgui.close_current_popup()
        if cb:
            cb()
    imgui.pop_style_var()
    imgui.end_popup()


def _render_alert_modal(ctrl: GuiController, pal: ThemePalette, fonts: FontPack) -> None:
    has_alert = bool(ctrl.alert_message)
    _center_next_modal(520.0, 200.0)
    opened, _ = imgui.begin_popup_modal("##alert_modal", has_alert, _MODAL_STATIC_FLAGS)
    if not opened:
        return
    p_b = push_font_sized(fonts.bold, fonts.size_bold)
    imgui.text_colored(vec4(pal.red), f"{fa.ICON_FA_TRIANGLE_EXCLAMATION}  {tr('error_prefix')}")
    pop_font_if(p_b)
    imgui.separator()
    imgui.dummy(imgui.ImVec2(0.0, 4.0))
    imgui.push_text_wrap_pos(0.0)
    imgui.text(ctrl.alert_message)
    imgui.pop_text_wrap_pos()
    imgui.dummy(imgui.ImVec2(0.0, 12.0))
    if imgui.button("OK", imgui.ImVec2(105.0, 34.0)):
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
        bh = 38.0
        y -= bh
        p0 = imgui.ImVec2(right - bw, y)
        p1 = imgui.ImVec2(right, y + bh)
        accent = {
            "success": pal.green,
            "warning": pal.gold,
            "error": pal.red,
        }.get(toast.severity, pal.secondary)
        dl.add_rect_filled(p0, p1, u32(pal.card), 10.0)
        dl.add_rect(p0, p1, u32(accent), 10.0, 1.5)
        dl.add_text(imgui.ImVec2(p0.x + 14.0, p0.y + 10.0), u32(pal.text), _fit_text(toast.message, bw - 28.0))
        y -= 8.0
