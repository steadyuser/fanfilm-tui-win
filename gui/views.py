"""Cinema Hero Stage, Slim Icon Rail, Shelf Carousels, and Modals for FanFilm Desktop."""

from __future__ import annotations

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
    """Render the slim icon rail, full-bleed Hero Stage, shelves/grid, and modals."""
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

    rail_w = 64.0
    imgui.push_style_var(imgui.StyleVar_.window_padding, imgui.ImVec2(0.0, 0.0))
    _render_icon_rail(ctrl, pal, fonts, rail_w)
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
    _render_settings_modal(ctrl, pal, fonts)
    _render_confirm_modal(ctrl, pal)
    _render_alert_modal(ctrl, pal)
    _render_toasts(ctrl, pal)


# ------------------------------------------------------------------
# Slim Left Icon Navigation Rail (64px)
# ------------------------------------------------------------------


def _render_icon_rail(ctrl: GuiController, pal: ThemePalette, fonts: FontPack, width: float) -> None:
    imgui.push_style_color(imgui.Col_.child_bg, vec4(pal.rail))
    if imgui.begin_child("##icon_rail", imgui.ImVec2(width, 0.0), imgui.ChildFlags_.none):
        dl = imgui.get_window_draw_list()
        win_pos = imgui.get_window_pos()
        win_h = imgui.get_window_height()
        dl.add_line(
            imgui.ImVec2(win_pos.x + width - 1.0, win_pos.y),
            imgui.ImVec2(win_pos.x + width - 1.0, win_pos.y + win_h),
            u32((1.0, 1.0, 1.0, 0.06)),
            1.0,
        )

        # Circular Logo Badge at top (like Image 1 & 2)
        imgui.dummy(imgui.ImVec2(0.0, 16.0))
        c_pos = imgui.get_cursor_screen_pos()
        center = imgui.ImVec2(c_pos.x + width * 0.5, c_pos.y + 18.0)
        dl.add_circle_filled(center, 18.0, u32((0.97, 0.98, 1.0, 1.0)), 28)
        logo_icon = fa.ICON_FA_PLAY
        lsz = imgui.calc_text_size(logo_icon)
        dl.add_text(imgui.ImVec2(center.x - lsz.x * 0.42, center.y - lsz.y * 0.5), u32(pal.rail), logo_icon)
        imgui.set_cursor_screen_pos(imgui.ImVec2(c_pos.x + (width - 38.0) * 0.5, c_pos.y))
        if imgui.invisible_button("##rail_logo", imgui.ImVec2(38.0, 38.0)):
            ctrl.select_section("menu-trending")
        if imgui.is_item_hovered():
            imgui.set_tooltip(f"FanFilm v{__version__}")

        imgui.dummy(imgui.ImVec2(0.0, 22.0))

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

        # Bottom pinned actions
        avail_y = imgui.get_content_region_avail().y
        bottom_needed = 152.0
        if avail_y > bottom_needed:
            imgui.dummy(imgui.ImVec2(0.0, avail_y - bottom_needed))

        mode_icon = fa.ICON_FA_DRAGON if ctrl.anime_mode else fa.ICON_FA_TV
        mode_tip = tr("menu_mode_anime") if ctrl.anime_mode else tr("menu_mode_normal")
        _rail_icon_btn(mode_icon, "rail-mode", mode_tip, ctrl.anime_mode, pal, width, ctrl.toggle_anime_mode)

        dl_active = ctrl.downloads_open or (dl_tracker.state not in ("", "finished", "broken", "stopped"))
        dl_tip = tr("downloads_title") + (f" ({dl_tracker.percent}%)" if dl_active else "")
        _rail_icon_btn(fa.ICON_FA_DOWNLOAD, "rail-dl", dl_tip, dl_active, pal, width, lambda: setattr(ctrl, "downloads_open", True))

        _rail_icon_btn(fa.ICON_FA_GEAR, "rail-set", tr("settings_title"), ctrl.settings_draft.open, pal, width, ctrl.open_settings)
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
    btn_s = 40.0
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
        # Left glowing indicator bar + soft tinted icon circle (Image 1!)
        bar_y0 = cur.y + 9.0
        bar_y1 = cur.y + btn_s - 9.0
        dl.add_rect_filled(imgui.ImVec2(cur.x + 2.0, bar_y0), imgui.ImVec2(cur.x + 5.5, bar_y1), u32(pal.primary), 2.0)
        dl.add_circle_filled(center, 18.0, u32((pal.primary[0], pal.primary[1], pal.primary[2], 0.24)), 24)
    elif hovered:
        dl.add_circle_filled(center, 18.0, u32((1.0, 1.0, 1.0, 0.08)), 24)

    icon_col = pal.text if (active or hovered) else pal.text_muted
    isz = imgui.calc_text_size(icon)
    dl.add_text(imgui.ImVec2(center.x - isz.x * 0.5, center.y - isz.y * 0.5), u32(icon_col), icon)

    if clicked:
        on_click()
    imgui.dummy(imgui.ImVec2(0.0, 4.0))


# ------------------------------------------------------------------
# Home Screen: Full-Bleed Hero Stage + Multi-Shelf Carousels
# ------------------------------------------------------------------


def _render_home_cinema(
    ctrl: GuiController,
    textures: PosterTextureCache,
    pal: ThemePalette,
    fonts: FontPack,
) -> None:
    avail_w = imgui.get_content_region_avail().x
    margin_x = 18.0
    inner_w = max(480.0, avail_w - margin_x * 2.0)
    hero_h = max(385.0, min(465.0, imgui.get_window_height() * 0.54))

    imgui.dummy(imgui.ImVec2(0.0, 10.0))
    imgui.set_cursor_pos_x(margin_x)
    _render_hero_stage(ctrl, textures, pal, fonts, inner_w, hero_h, show_side_cards=True)

    imgui.dummy(imgui.ImVec2(0.0, 14.0))

    # Shelf 1: Continue Watching (landscape progress cards)
    if ctrl.last_watched_entries:
        imgui.set_cursor_pos_x(margin_x)
        _render_continue_shelf(ctrl, textures, pal, fonts, inner_w)
        imgui.dummy(imgui.ImVec2(0.0, 16.0))

    # Shelf 2: Trending Now
    filtered_trending = [it for _, it in ctrl.filtered_items()]
    imgui.set_cursor_pos_x(margin_x)
    _render_poster_shelf(
        ctrl,
        textures,
        pal,
        fonts,
        shelf_id="shelf_trending",
        title=tr("trending_now"),
        items=filtered_trending,
        avail_w=inner_w,
        on_header_click=lambda: ctrl.select_section("menu-popular"),
    )
    imgui.dummy(imgui.ImVec2(0.0, 16.0))

    # Shelf 3: Popular & Noteworthy
    if ctrl.shelf_popular:
        pop_filtered = _filter_item_list(ctrl.shelf_popular, ctrl.media_filter)
        imgui.set_cursor_pos_x(margin_x)
        _render_poster_shelf(
            ctrl,
            textures,
            pal,
            fonts,
            shelf_id="shelf_popular",
            title=tr("new_noteworthy"),
            items=pop_filtered,
            avail_w=inner_w,
            on_header_click=lambda: ctrl.select_section("menu-popular"),
        )
        imgui.dummy(imgui.ImVec2(0.0, 16.0))

    # Shelf 4: Top Rated
    if ctrl.shelf_top_rated:
        top_filtered = _filter_item_list(ctrl.shelf_top_rated, ctrl.media_filter)
        imgui.set_cursor_pos_x(margin_x)
        _render_poster_shelf(
            ctrl,
            textures,
            pal,
            fonts,
            shelf_id="shelf_top",
            title=tr("top_rated_now"),
            items=top_filtered,
            avail_w=inner_w,
            on_header_click=lambda: ctrl.select_section("menu-top-rated"),
        )
        imgui.dummy(imgui.ImVec2(0.0, 24.0))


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
) -> None:
    hero_item = ctrl.selected_item or (ctrl.items[0] if ctrl.items else None)
    p0 = imgui.get_cursor_screen_pos()
    p1 = imgui.ImVec2(p0.x + width, p0.y + height)
    dl = imgui.get_window_draw_list()

    backdrop_url = ""
    if hero_item and hasattr(hero_item, "getArt"):
        backdrop_url = hero_item.getArt("fanart") or hero_item.getArt("landscape") or hero_item.getArt("poster") or ""
    tex = textures.get(backdrop_url) if backdrop_url else None

    draw_backdrop_cover(dl, p0, p1, tex, pal, rounding=16.0)
    dl.add_rect(p0, p1, u32((1.0, 1.0, 1.0, 0.08)), 16.0, 1.0)

    if imgui.begin_child("##hero_stage_inner", imgui.ImVec2(width, height), imgui.ChildFlags_.none, imgui.WindowFlags_.no_scrollbar):
        # Floating Top Bar inside Hero Stage (Pill Search on Left, Mode/Filter/Icons on Right)
        imgui.set_cursor_pos(imgui.ImVec2(22.0, 18.0))
        _render_hero_search_pill(ctrl, pal, 270.0)

        # Top-right Mode + Filter + Quick Utility Circle Buttons (measured dynamically for EN/PL)
        mode_txt = tr("badge_mode_anime") if ctrl.anime_mode else tr("badge_mode_normal")
        filter_defs = (("all", tr("bind_all")), ("movie", tr("bind_movies")), ("show", tr("bind_shows")))
        pad_x = 24.0
        est_w = sum(imgui.calc_text_size(lbl).x + pad_x + 4.0 for _, lbl in filter_defs)
        est_w += imgui.calc_text_size(mode_txt).x + pad_x + 6.0 + 34.0
        imgui.same_line()
        imgui.set_cursor_pos(imgui.ImVec2(max(305.0, width - est_w - 20.0), 18.0))
        _render_hero_top_controls(ctrl, pal)

        # Right Floating "Last Watched" / Featured Cards Stack (Images 1 & 2)
        side_cards_w = 216.0 if (show_side_cards and width >= 840.0) else 0.0
        if side_cards_w > 0:
            _render_hero_side_cards(ctrl, textures, pal, fonts, width - side_cards_w - 22.0, 74.0, side_cards_w)

        # Left Hero Metadata Overlay
        meta_max_w = max(320.0, width - side_cards_w - 80.0)
        if hero_item:
            _render_hero_metadata(ctrl, pal, fonts, hero_item, 24.0, height, meta_max_w)
        else:
            msg = tr("loading") if ctrl.is_loading else tr("meta_empty_hint")
            imgui.set_cursor_pos(imgui.ImVec2(28.0, height * 0.55))
            if fonts.title:
                imgui.push_font(fonts.title, 0.0)
            imgui.text_colored(vec4(pal.text_muted), msg)
            if fonts.title:
                imgui.pop_font()
    imgui.end_child()


def _render_hero_search_pill(ctrl: GuiController, pal: ThemePalette, width: float) -> None:
    imgui.push_style_color(imgui.Col_.frame_bg, vec4(pal.glass))
    imgui.push_style_color(imgui.Col_.frame_bg_hovered, vec4((1.0, 1.0, 1.0, 0.22)))
    imgui.push_style_color(imgui.Col_.frame_bg_active, vec4((1.0, 1.0, 1.0, 0.25)))
    imgui.push_style_var(imgui.StyleVar_.frame_rounding, 18.0)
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
    imgui.pop_style_var(2)
    imgui.pop_style_color(3)
    if submitted and ctrl.search_input.strip():
        ctrl.submit_search(ctrl.search_input)


def _render_hero_top_controls(ctrl: GuiController, pal: ThemePalette) -> None:
    imgui.push_style_var(imgui.StyleVar_.frame_rounding, 16.0)
    imgui.push_style_color(imgui.Col_.button, vec4(pal.glass))
    imgui.push_style_color(imgui.Col_.button_hovered, vec4((1.0, 1.0, 1.0, 0.24)))

    # All / Movies / Shows compact pills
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
    imgui.same_line(spacing=6.0)

    if imgui.button(f"{fa.ICON_FA_GEAR}##htop_set", imgui.ImVec2(32.0, 32.0)):
        ctrl.open_settings()

    imgui.pop_style_color(2)
    imgui.pop_style_var()


def _render_hero_metadata(
    ctrl: GuiController,
    pal: ThemePalette,
    fonts: FontPack,
    item: Any,
    x: float,
    hero_h: float,
    max_w: float,
) -> None:
    vtag = item.getVideoInfoTag()
    rating = vtag.getRating() if hasattr(vtag, "getRating") else 0.0
    year = str(item.year or (vtag.getYear() if hasattr(vtag, "getYear") else "") or "")
    genres = ctrl.get_genre_list(item, limit=3)
    plot = (vtag.getPlot() if hasattr(vtag, "getPlot") else "") or tr("no_description")
    if len(plot) > 185:
        plot = plot[:182].rsplit(" ", 1)[0] + "..."

    title = sanitize_title(item.title).upper()
    if len(title) > 52:
        title = title[:49].rsplit(" ", 1)[0] + "..."
    is_movie = hasattr(item, "ref") and item.ref.is_movie
    is_ep = hasattr(item, "ref") and item.ref.is_episode

    # Anchor bottom-up cleanly inside hero
    content_top = max(84.0, hero_h - 255.0)
    imgui.set_cursor_pos(imgui.ImVec2(x, content_top))

    # Line 1: Year + Gold Star Rating + Frosted Genre Pills
    dl = imgui.get_window_draw_list()
    row_p = imgui.get_cursor_screen_pos()
    cx = row_p.x
    if year:
        if fonts.bold:
            imgui.push_font(fonts.bold, 0.0)
        dl.add_text(imgui.ImVec2(cx, row_p.y + 3.0), u32(pal.text_muted), year)
        cx += imgui.calc_text_size(year).x + 12.0
        if fonts.bold:
            imgui.pop_font()
    if rating:
        if fonts.bold:
            imgui.push_font(fonts.bold, 0.0)
        star_txt = f"{fa.ICON_FA_STAR}"
        dl.add_text(imgui.ImVec2(cx, row_p.y + 3.0), u32(pal.gold), star_txt)
        cx += imgui.calc_text_size(star_txt).x + 5.0
        r_txt = f"{rating:.1f}"
        dl.add_text(imgui.ImVec2(cx, row_p.y + 3.0), u32(pal.text), r_txt)
        cx += imgui.calc_text_size(r_txt).x + 14.0
        if fonts.bold:
            imgui.pop_font()

    if fonts.small:
        imgui.push_font(fonts.small, 0.0)
    for gname in genres:
        cx += draw_pill(
            dl,
            imgui.ImVec2(cx, row_p.y),
            gname,
            (1.0, 1.0, 1.0, 0.14),
            pal.text,
            pad_x=10.0,
            pad_y=3.0,
            rounding=12.0,
            border_color=(1.0, 1.0, 1.0, 0.12),
        ) + 6.0
    if fonts.small:
        imgui.pop_font()
    imgui.dummy(imgui.ImVec2(0.0, 26.0))

    # Display Hero Headline
    imgui.set_cursor_pos_x(x)
    if fonts.hero:
        imgui.push_font(fonts.hero, 0.0)
    imgui.push_text_wrap_pos(x + min(640.0, max_w))
    imgui.text(title)
    imgui.pop_text_wrap_pos()
    if fonts.hero:
        imgui.pop_font()

    # Plot Synopsis
    imgui.set_cursor_pos_x(x)
    imgui.push_text_wrap_pos(x + min(590.0, max_w))
    imgui.text_colored(vec4((0.86, 0.88, 0.94, 0.90)), plot)
    imgui.pop_text_wrap_pos()
    imgui.dummy(imgui.ImVec2(0.0, 10.0))

    # Pill CTA Row: ▶ WATCH NOW + Circular Info / Remove
    imgui.set_cursor_pos_x(x)
    imgui.push_style_var(imgui.StyleVar_.frame_rounding, 20.0)
    cta_lbl = (
        f"{fa.ICON_FA_PLAY}   {tr('watch_now')}"
        if (is_movie or is_ep)
        else f"{fa.ICON_FA_PLAY}   {tr('seasons_action')}"
    )
    begin_primary_button_style(pal)
    if imgui.button(f"{cta_lbl}##hero_cta", imgui.ImVec2(195.0, 40.0)):
        ctrl.open_item(item)
    end_primary_button_style()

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
    if fonts.small:
        imgui.push_font(fonts.small, 0.0)
    imgui.text_colored(vec4((0.92, 0.94, 0.98, 0.88)), header)
    if fonts.small:
        imgui.pop_font()

    dl = imgui.get_window_draw_list()
    card_h = 78.0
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
            uv0, uv1 = center_crop_uv(float(tex.size.x), float(tex.size.y), card_w, card_h, focus_y=0.28)
            dl.add_image_rounded(imgui.ImTextureRef(tex.texture_id), p0, p1, uv0, uv1, 0xFFFFFFFF, 10.0)
        else:
            dl.add_rect_filled(p0, p1, u32(pal.card), 10.0)

        # Bottom dark scrim for title + progress bar
        dl.add_rect_filled_multi_color(
            imgui.ImVec2(p0.x, p0.y + card_h * 0.35),
            p1,
            u32((0.03, 0.04, 0.06, 0.0)),
            u32((0.03, 0.04, 0.06, 0.0)),
            u32((0.03, 0.04, 0.06, 0.90)),
            u32((0.03, 0.04, 0.06, 0.90)),
        )

        bcol = pal.primary if (hovered or ctrl.selected_item is it) else (1.0, 1.0, 1.0, 0.16)
        dl.add_rect(p0, p1, u32(bcol), 10.0, 1.6 if hovered else 1.0)

        if fonts.small:
            imgui.push_font(fonts.small, 0.0)
        ttl = _fit_text(sanitize_title(it.title), card_w - 20.0)
        dl.add_text(imgui.ImVec2(p0.x + 10.0, p1.y - 24.0), u32(pal.text), ttl)
        if fonts.small:
            imgui.pop_font()

        # Thin glowing progress line on Last Watched cards (Image 1 & 2)
        if prog_frac is not None:
            bar_y0 = p1.y - 5.0
            bar_y1 = p1.y - 2.0
            dl.add_rect_filled(imgui.ImVec2(p0.x + 8.0, bar_y0), imgui.ImVec2(p1.x - 8.0, bar_y1), u32((1.0, 1.0, 1.0, 0.22)), 2.0)
            fill_w = max(8.0, (card_w - 16.0) * max(0.08, prog_frac))
            dl.add_rect_filled(imgui.ImVec2(p0.x + 8.0, bar_y0), imgui.ImVec2(p0.x + 8.0 + fill_w, bar_y1), u32(pal.primary), 2.0)


# ------------------------------------------------------------------
# Horizontal Shelves (Continue Watching + Vertical Poster Shelves)
# ------------------------------------------------------------------


def _render_shelf_header(
    title: str,
    shelf_id: str,
    pal: ThemePalette,
    fonts: FontPack,
    avail_w: float,
    on_header_click=None,
) -> tuple[bool, bool]:
    """Render 'Section Title >' and circular '<' '>' buttons. Returns (scroll_left, scroll_right)."""
    x0 = imgui.get_cursor_pos_x()
    if fonts.title:
        imgui.push_font(fonts.title, 0.0)
    lbl = f"{title}  {fa.ICON_FA_CHEVRON_RIGHT}" if on_header_click else title
    imgui.push_style_color(imgui.Col_.button, vec4((0.0, 0.0, 0.0, 0.0)))
    imgui.push_style_color(imgui.Col_.button_hovered, vec4((1.0, 1.0, 1.0, 0.08)))
    imgui.push_style_var(imgui.StyleVar_.frame_padding, imgui.ImVec2(4.0, 2.0))
    if imgui.button(f"{lbl}##hdr_{shelf_id}") and on_header_click:
        on_header_click()
    imgui.pop_style_var()
    imgui.pop_style_color(2)
    if fonts.title:
        imgui.pop_font()

    imgui.same_line()
    imgui.set_cursor_pos_x(x0 + avail_w - 68.0)
    imgui.push_style_var(imgui.StyleVar_.frame_rounding, 15.0)
    imgui.push_style_color(imgui.Col_.button, vec4(pal.card))
    imgui.push_style_color(imgui.Col_.button_hovered, vec4(pal.card_hover))
    scroll_l = imgui.button(f"{fa.ICON_FA_CHEVRON_LEFT}##sl_{shelf_id}", imgui.ImVec2(28.0, 28.0))
    imgui.same_line(spacing=6.0)
    scroll_r = imgui.button(f"{fa.ICON_FA_CHEVRON_RIGHT}##sr_{shelf_id}", imgui.ImVec2(28.0, 28.0))
    imgui.pop_style_color(2)
    imgui.pop_style_var()
    return scroll_l, scroll_r


def _apply_horizontal_scroll(ctrl: GuiController, shelf_id: str, go_left: bool, go_right: bool, step_px: float = 520.0) -> None:
    if not go_left and not go_right:
        return
    cur = imgui.get_scroll_x()
    mx = imgui.get_scroll_max_x()
    target = max(0.0, cur - step_px) if go_left else min(mx, cur + step_px)
    ctrl.shelf_scroll_targets[shelf_id] = target
    imgui.set_scroll_x(target)


def _render_continue_shelf(
    ctrl: GuiController,
    textures: PosterTextureCache,
    pal: ThemePalette,
    fonts: FontPack,
    avail_w: float,
) -> None:
    go_l, go_r = _render_shelf_header(tr("continue_watching"), "continue", pal, fonts, avail_w, on_header_click=lambda: ctrl.select_section("menu-progress"))
    card_w, card_h = 220.0, 124.0
    row_h = card_h + 10.0

    flags = imgui.WindowFlags_.horizontal_scrollbar
    if imgui.begin_child("##shelf_row_continue", imgui.ImVec2(avail_w, row_h), imgui.ChildFlags_.none, flags):
        if go_l or go_r:
            _apply_horizontal_scroll(ctrl, "continue", go_l, go_r, step_px=460.0)
        dl = imgui.get_window_draw_list()
        for idx, (it, frac) in enumerate(ctrl.last_watched_entries):
            if idx > 0:
                imgui.same_line(spacing=12.0)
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
                uv0, uv1 = center_crop_uv(float(tex.size.x), float(tex.size.y), card_w, card_h, focus_y=0.28)
                dl.add_image_rounded(imgui.ImTextureRef(tex.texture_id), p0, p1, uv0, uv1, 0xFFFFFFFF, 10.0)
            else:
                dl.add_rect_filled(p0, p1, u32(pal.card), 10.0)

            dl.add_rect_filled_multi_color(
                imgui.ImVec2(p0.x, p0.y + card_h * 0.42),
                p1,
                u32((0.03, 0.04, 0.06, 0.0)),
                u32((0.03, 0.04, 0.06, 0.0)),
                u32((0.03, 0.04, 0.06, 0.92)),
                u32((0.03, 0.04, 0.06, 0.92)),
            )
            dl.add_rect(p0, p1, u32(pal.primary if hovered or ctrl.selected_item is it else (1.0, 1.0, 1.0, 0.14)), 10.0, 1.8 if hovered else 1.0)

            if fonts.bold:
                imgui.push_font(fonts.bold, 0.0)
            dl.add_text(imgui.ImVec2(p0.x + 10.0, p1.y - 30.0), u32(pal.text), _fit_text(sanitize_title(it.title), card_w - 20.0))
            if fonts.bold:
                imgui.pop_font()

            dl.add_rect_filled(imgui.ImVec2(p0.x + 10.0, p1.y - 8.0), imgui.ImVec2(p1.x - 10.0, p1.y - 4.0), u32((1.0, 1.0, 1.0, 0.22)), 2.0)
            dl.add_rect_filled(imgui.ImVec2(p0.x + 10.0, p1.y - 8.0), imgui.ImVec2(p0.x + 10.0 + max(8.0, (card_w - 20.0) * frac), p1.y - 4.0), u32(pal.primary), 2.0)
    imgui.end_child()


def _render_poster_shelf(
    ctrl: GuiController,
    textures: PosterTextureCache,
    pal: ThemePalette,
    fonts: FontPack,
    shelf_id: str,
    title: str,
    items: list[Any],
    avail_w: float,
    on_header_click=None,
) -> None:
    go_l, go_r = _render_shelf_header(title, shelf_id, pal, fonts, avail_w, on_header_click=on_header_click)
    card_w, poster_h = 152.0, 226.0
    total_h = poster_h + 38.0

    flags = imgui.WindowFlags_.horizontal_scrollbar
    if imgui.begin_child(f"##row_{shelf_id}", imgui.ImVec2(avail_w, total_h + 10.0), imgui.ChildFlags_.none, flags):
        if go_l or go_r:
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
    card_h = poster_h + 38.0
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
        # Subtle glow rim + centered play orb on hover
        dl.add_rect(p0, img_max, u32(pal.primary if is_sel else (1.0, 1.0, 1.0, 0.72)), 10.0, 2.2 if is_sel else 1.6)
    if hovered:
        c_mid = imgui.ImVec2(p0.x + card_w * 0.5, p0.y + poster_h * 0.5)
        dl.add_circle_filled(c_mid, 20.0, u32((0.03, 0.04, 0.06, 0.78)), 24)
        dl.add_circle(c_mid, 20.0, u32(pal.primary), 24, 1.5)
        psz = imgui.calc_text_size(fa.ICON_FA_PLAY)
        dl.add_text(imgui.ImVec2(c_mid.x - psz.x * 0.42, c_mid.y - psz.y * 0.5), u32(pal.text), fa.ICON_FA_PLAY)

    # Top-right compact rating badge
    vtag = item.getVideoInfoTag()
    rval = vtag.getRating() if hasattr(vtag, "getRating") else 0.0
    if rval:
        if fonts.small:
            imgui.push_font(fonts.small, 0.0)
        rtxt = f"{fa.ICON_FA_STAR} {rval:.1f}"
        rw = imgui.calc_text_size(rtxt).x + 12.0
        draw_pill(dl, imgui.ImVec2(p0.x + card_w - rw - 6.0, p0.y + 6.0), rtxt, (0.04, 0.05, 0.08, 0.82), pal.gold, pad_x=6.0, pad_y=2.0, rounding=6.0)
        if fonts.small:
            imgui.pop_font()

    # Clean caption below poster (Images 2, 3, 4)
    title = sanitize_title(item.title)
    if fonts.bold:
        imgui.push_font(fonts.bold, 0.0)
    dl.add_text(imgui.ImVec2(p0.x + 2.0, p0.y + poster_h + 7.0), u32(pal.text), _fit_text(title, card_w - 4.0))
    if fonts.bold:
        imgui.pop_font()
    if fonts.small:
        imgui.push_font(fonts.small, 0.0)
    sub = f"{item.year or ''}  {ctrl.get_genre_string(item)}".strip()
    dl.add_text(imgui.ImVec2(p0.x + 2.0, p0.y + poster_h + 24.0), u32(pal.text_muted), _fit_text(sub, card_w - 4.0))
    if fonts.small:
        imgui.pop_font()


# ------------------------------------------------------------------
# Category / Search / Genres / Seasonal Subviews
# ------------------------------------------------------------------


def _render_subview_header(
    ctrl: GuiController,
    pal: ThemePalette,
    fonts: FontPack,
    show_filters: bool = True,
    show_view_toggle: bool = True,
) -> None:
    margin_x = 18.0
    avail_w = max(320.0, imgui.get_content_region_avail().x - margin_x * 2.0)
    imgui.dummy(imgui.ImVec2(0.0, 12.0))
    imgui.set_cursor_pos_x(margin_x)

    if imgui.begin_child("##subview_hdr", imgui.ImVec2(avail_w, 46.0), imgui.ChildFlags_.none, imgui.WindowFlags_.no_scrollbar):
        if ctrl.section.startswith("genre-") or ctrl.section.startswith("seasonal-results:"):
            target = "menu-genres" if ctrl.section.startswith("genre-") else "menu-seasonal"
            back_lbl = tr("back_to_genres") if target == "menu-genres" else tr("back_to_seasons")
            if imgui.button(f"{fa.ICON_FA_ARROW_LEFT}  {back_lbl}"):
                ctrl.select_section(target)
                imgui.end_child()
                return
            imgui.same_line(spacing=12.0)

        sec_map = {
            "menu-popular": tr("rpc_popular"),
            "menu-top-rated": tr("rpc_top_rated"),
            "menu-genres": tr("rpc_genres"),
            "menu-seasonal": tr("rpc_seasonal"),
            "menu-progress": tr("rpc_progress"),
            "menu-search": tr("rpc_search"),
        }
        sec_title = ctrl.active_sub_title or sec_map.get(ctrl.section, tr("catalog_title"))
        if fonts.title:
            imgui.push_font(fonts.title, 0.0)
        imgui.align_text_to_frame_padding()
        imgui.text(sec_title)
        if fonts.title:
            imgui.pop_font()

        imgui.same_line(spacing=14.0)
        _render_hero_search_pill(ctrl, pal, 240.0)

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
    margin_x = 18.0
    avail_w = max(420.0, imgui.get_content_region_avail().x - margin_x * 2.0)

    _render_subview_header(ctrl, pal, fonts, show_filters=True, show_view_toggle=True)
    imgui.dummy(imgui.ImVec2(0.0, 6.0))

    filtered = ctrl.filtered_items()
    if filtered and ctrl.selected_item:
        imgui.set_cursor_pos_x(margin_x)
        _render_hero_stage(ctrl, textures, pal, fonts, avail_w, 300.0, show_side_cards=False)
        imgui.dummy(imgui.ImVec2(0.0, 12.0))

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
            inner_w = imgui.get_content_region_avail().x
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
                elif imgui.button(f"{fa.ICON_FA_PLUS}  {tr('load_more')}", imgui.ImVec2(-1.0, 36.0)):
                    ctrl.load_next_page()
    imgui.end_child()


def _render_genres_grid(ctrl: GuiController, pal: ThemePalette, fonts: FontPack) -> None:
    margin_x = 18.0
    avail_w = max(320.0, imgui.get_content_region_avail().x - margin_x * 2.0)
    imgui.dummy(imgui.ImVec2(0.0, 10.0))
    imgui.set_cursor_pos_x(margin_x)
    if imgui.begin_child("##genres_wrap", imgui.ImVec2(avail_w, 0.0), imgui.ChildFlags_.none):
        if ctrl.is_loading:
            _render_centered_message(f"{fa.ICON_FA_SPINNER}  {tr('loading')}", pal, fonts)
        else:
            genres = ctrl.filtered_genres()
            inner_w = imgui.get_content_region_avail().x
            cols = max(2, int(inner_w // 215.0))
            spacing = 14.0
            card_w = (inner_w - spacing * (cols - 1)) / cols
            card_h = 82.0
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
                if fonts.bold:
                    imgui.push_font(fonts.bold, 0.0)
                dl.add_text(imgui.ImVec2(pos.x + 16.0, pos.y + 18.0), u32(pal.text), sanitize_title(g.get("name", ""))[:26])
                if fonts.bold:
                    imgui.pop_font()
                types = []
                if g.get("movie_id"):
                    types.append(tr("type_movies"))
                if g.get("show_id"):
                    types.append(tr("type_shows"))
                sub = " + ".join(types) if types else "Anime"
                if fonts.small:
                    imgui.push_font(fonts.small, 0.0)
                dl.add_text(imgui.ImVec2(pos.x + 16.0, pos.y + 46.0), u32(pal.text_muted), sub)
                if fonts.small:
                    imgui.pop_font()
    imgui.end_child()


def _render_seasonal_grid(ctrl: GuiController, pal: ThemePalette, fonts: FontPack) -> None:
    margin_x = 18.0
    avail_w = max(320.0, imgui.get_content_region_avail().x - margin_x * 2.0)
    imgui.dummy(imgui.ImVec2(0.0, 10.0))
    imgui.set_cursor_pos_x(margin_x)
    if imgui.begin_child("##seasonal_wrap", imgui.ImVec2(avail_w, 0.0), imgui.ChildFlags_.none):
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

        imgui.dummy(imgui.ImVec2(0.0, 14.0))
        inner_w = imgui.get_content_region_avail().x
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
            if fonts.title:
                imgui.push_font(fonts.title, 0.0)
            dl.add_text(imgui.ImVec2(pos.x + 18.0, pos.y + 26.0), u32(pal.text), sc["name"])
            if fonts.title:
                imgui.pop_font()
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
    if fonts.bold:
        imgui.push_font(fonts.bold, 0.0)
    imgui.text_colored(vec4(pal.text_muted), text)
    if fonts.bold:
        imgui.pop_font()


def _render_update_banner(ctrl: GuiController, pal: ThemePalette) -> None:
    info = ctrl.available_update
    imgui.push_style_color(imgui.Col_.child_bg, vec4((0.06, 0.25, 0.17, 0.92)))
    imgui.push_style_var(imgui.StyleVar_.window_padding, imgui.ImVec2(16.0, 8.0))
    if imgui.begin_child("##update_banner", imgui.ImVec2(0.0, 42.0), imgui.ChildFlags_.none, imgui.WindowFlags_.no_scrollbar):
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
# Modals (Drilldown, Scraping, Sources, Stream, Downloads, Settings)
# ------------------------------------------------------------------


def _center_next_modal(w: float, h: float) -> None:
    vp = imgui.get_main_viewport()
    imgui.set_next_window_pos(
        imgui.ImVec2(vp.work_pos.x + vp.work_size.x * 0.5, vp.work_pos.y + vp.work_size.y * 0.5),
        imgui.Cond_.appearing,
        imgui.ImVec2(0.5, 0.5),
    )
    imgui.set_next_window_size(imgui.ImVec2(w, h), imgui.Cond_.appearing)


def _render_drilldown_modal(ctrl: GuiController, pal: ThemePalette, fonts: FontPack) -> None:
    dd = ctrl.drilldown
    _center_next_modal(820.0, 540.0)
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
    imgui.same_line(imgui.get_window_width() - imgui.get_style().window_padding.x - 104.0)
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
            imgui.push_style_color(imgui.Col_.child_bg, vec4(pal.card))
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
            imgui.pop_style_color()
            imgui.same_line()

        imgui.push_style_color(imgui.Col_.child_bg, vec4(pal.card))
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
                    dl_btn_w = 100.0
                    play_btn_w = 100.0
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
        imgui.pop_style_color()
    imgui.end_popup()


def _render_scraping_modal(ctrl: GuiController, pal: ThemePalette, fonts: FontPack) -> None:
    sc = ctrl.scraping
    _center_next_modal(560.0, 235.0)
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

    imgui.progress_bar(sc.dialog.percent / 100.0, imgui.ImVec2(-1.0, 26.0), f"{sc.dialog.percent}%")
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


def _render_sources_modal(ctrl: GuiController, pal: ThemePalette, fonts: FontPack) -> None:
    st = ctrl.sources
    _center_next_modal(980.0, 620.0)
    opened, p_open = imgui.begin_popup_modal("##sources_modal", st.open, imgui.WindowFlags_.no_title_bar)
    if not opened:
        return
    if not p_open or imgui.is_key_pressed(imgui.Key.escape):
        st.open = False
        imgui.close_current_popup()
        imgui.end_popup()
        return

    title = sanitize_title(st.item.title) if st.item else tr("source_select_title")
    if fonts.title:
        imgui.push_font(fonts.title, 0.0)
    imgui.text(f"{fa.ICON_FA_SERVER}  {title}")
    if fonts.title:
        imgui.pop_font()
    imgui.same_line(imgui.get_window_width() - imgui.get_style().window_padding.x - 104.0)
    if imgui.button(tr("btn_close"), imgui.ImVec2(86.0, 0.0)):
        st.open = False
        imgui.close_current_popup()
        imgui.end_popup()
        return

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

    imgui.push_style_color(imgui.Col_.child_bg, vec4(pal.card))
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
    imgui.pop_style_color()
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
    imgui.same_line(imgui.get_window_width() - imgui.get_style().window_padding.x - 104.0)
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
    _center_next_modal(740.0, 560.0)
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
            if imgui.begin_tab_item(tr("tab_general"))[0]:
                imgui.spacing()
                s.ui_lang = _combo_val(tr("set_ui_lang"), s.ui_lang, [("en", "English"), ("pl", "Polski")])
                s.providers_lang = _combo_val(
                    tr("set_sources_lang"),
                    s.providers_lang,
                    [("Polish", tr("opt_lang_pl")), ("English", tr("opt_lang_en")), ("Polish+English", tr("opt_lang_both"))],
                )
                s.theme = _combo_val(
                    tr("set_theme"),
                    s.theme,
                    [
                        ("fanfilm-purple", tr("gui_theme_purple")),
                        ("fanfilm-gold", tr("gui_theme_gold")),
                        ("fanfilm-crimson", tr("gui_theme_crimson")),
                    ],
                )
                s.anime_title_lang = _combo_val(
                    tr("set_anime_title"),
                    s.anime_title_lang,
                    [("romaji", tr("opt_anime_romaji")), ("english", tr("opt_anime_english"))],
                )
                _, s.advanced_mode = imgui.checkbox(tr("set_adv_mode"), s.advanced_mode)
                imgui.end_tab_item()

            if imgui.begin_tab_item(tr("tab_paths"))[0]:
                imgui.spacing()
                _, s.movie_path = imgui.input_text(tr("set_movie_path"), s.movie_path)
                _, s.tv_path = imgui.input_text(tr("set_tv_path"), s.tv_path)
                imgui.end_tab_item()

            if imgui.begin_tab_item(tr("tab_torrents"))[0]:
                imgui.spacing()
                s.torrent_engine = _combo_val(
                    tr("set_torrent_engine"),
                    s.torrent_engine,
                    [("qbittorrent", tr("opt_engine_qb")), ("webtorrent", tr("opt_engine_wt"))],
                )
                _, s.torrentio_url = imgui.input_text(tr("set_torrentio_url"), s.torrentio_url)
                _, s.qb_url = imgui.input_text(tr("set_qb_url"), s.qb_url)
                _, s.qb_user = imgui.input_text(tr("set_qb_user"), s.qb_user)
                _, s.qb_pass = imgui.input_text(tr("set_qb_pass"), s.qb_pass, imgui.InputTextFlags_.password)
                _, s.buf_threshold = imgui.input_text(tr("set_buf_threshold"), s.buf_threshold)
                imgui.separator()
                _, s.seeding_limits = imgui.checkbox(tr("set_seeding_limits"), s.seeding_limits)
                _, s.ratio_limit = imgui.input_text(tr("set_ratio_limit"), s.ratio_limit)
                _, s.time_limit = imgui.input_text(tr("set_time_limit"), s.time_limit)
                s.seed_action = _combo_val(
                    tr("set_seed_action"),
                    s.seed_action,
                    [("stop", tr("opt_seed_stop")), ("delete", tr("opt_seed_delete"))],
                )
                imgui.end_tab_item()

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
    _center_next_modal(460.0, 175.0)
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
