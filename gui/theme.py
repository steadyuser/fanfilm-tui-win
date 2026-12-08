"""Theme palette, fonts, and GPU draw helpers for the FanFilm desktop GUI."""

from __future__ import annotations

from dataclasses import dataclass
import os
from typing import Optional

import imgui_bundle
from imgui_bundle import hello_imgui, imgui


@dataclass(frozen=True)
class ThemePalette:
    """RGBA tuples (0..1 floats) for custom ImGui cinema styling."""

    key: str
    bg: tuple[float, float, float, float]
    surface: tuple[float, float, float, float]
    card: tuple[float, float, float, float]
    card_hover: tuple[float, float, float, float]
    border: tuple[float, float, float, float]
    primary: tuple[float, float, float, float]
    primary_hover: tuple[float, float, float, float]
    secondary: tuple[float, float, float, float]
    gold: tuple[float, float, float, float]
    green: tuple[float, float, float, float]
    red: tuple[float, float, float, float]
    purple: tuple[float, float, float, float]
    text: tuple[float, float, float, float]
    text_muted: tuple[float, float, float, float]


PALETTES: dict[str, ThemePalette] = {
    "fanfilm-crimson": ThemePalette(
        key="fanfilm-crimson",
        bg=(0.043, 0.059, 0.094, 1.0),         # #0b0f18
        surface=(0.071, 0.094, 0.149, 1.0),    # #121826
        card=(0.094, 0.125, 0.196, 1.0),       # #182032
        card_hover=(0.129, 0.173, 0.267, 1.0), # #212c44
        border=(0.176, 0.227, 0.337, 0.85),    # #2d3a56
        primary=(0.882, 0.114, 0.282, 1.0),    # #e11d48
        primary_hover=(0.957, 0.247, 0.369, 1.0),
        secondary=(0.220, 0.741, 0.973, 1.0),  # #38bdf8
        gold=(0.961, 0.620, 0.043, 1.0),       # #f59e0b
        green=(0.063, 0.725, 0.506, 1.0),      # #10b981
        red=(0.937, 0.267, 0.267, 1.0),        # #ef4444
        purple=(0.545, 0.361, 0.965, 1.0),     # #8b5cf6
        text=(0.945, 0.961, 0.976, 1.0),       # #f1f5f9
        text_muted=(0.580, 0.639, 0.722, 1.0), # #94a3b8
    ),
    "fanfilm-blue": ThemePalette(
        key="fanfilm-blue",
        bg=(0.043, 0.059, 0.094, 1.0),
        surface=(0.071, 0.094, 0.149, 1.0),
        card=(0.094, 0.125, 0.196, 1.0),
        card_hover=(0.129, 0.173, 0.267, 1.0),
        border=(0.176, 0.227, 0.337, 0.85),
        primary=(0.055, 0.647, 0.914, 1.0),    # #0ea5e9
        primary_hover=(0.220, 0.741, 0.973, 1.0),
        secondary=(0.545, 0.361, 0.965, 1.0),
        gold=(0.961, 0.620, 0.043, 1.0),
        green=(0.063, 0.725, 0.506, 1.0),
        red=(0.937, 0.267, 0.267, 1.0),
        purple=(0.545, 0.361, 0.965, 1.0),
        text=(0.945, 0.961, 0.976, 1.0),
        text_muted=(0.580, 0.639, 0.722, 1.0),
    ),
    "fanfilm-purple": ThemePalette(
        key="fanfilm-purple",
        bg=(0.047, 0.043, 0.086, 1.0),
        surface=(0.078, 0.075, 0.137, 1.0),
        card=(0.106, 0.102, 0.184, 1.0),
        card_hover=(0.149, 0.141, 0.251, 1.0),
        border=(0.220, 0.204, 0.345, 0.85),
        primary=(0.545, 0.361, 0.965, 1.0),    # #8b5cf6
        primary_hover=(0.655, 0.545, 0.980, 1.0),
        secondary=(0.925, 0.282, 0.600, 1.0),  # #ec4899
        gold=(0.961, 0.620, 0.043, 1.0),
        green=(0.063, 0.725, 0.506, 1.0),
        red=(0.937, 0.267, 0.267, 1.0),
        purple=(0.655, 0.545, 0.980, 1.0),
        text=(0.957, 0.953, 0.980, 1.0),
        text_muted=(0.620, 0.608, 0.729, 1.0),
    ),
}


@dataclass
class FontPack:
    regular: Optional[imgui.ImFont] = None
    bold: Optional[imgui.ImFont] = None
    title: Optional[imgui.ImFont] = None
    small: Optional[imgui.ImFont] = None


def vec4(c: tuple[float, float, float, float]) -> imgui.ImVec4:
    return imgui.ImVec4(c[0], c[1], c[2], c[3])


def u32(c: tuple[float, float, float, float]) -> int:
    return imgui.color_convert_float4_to_u32(vec4(c))


def get_palette(name: str | None) -> ThemePalette:
    if name in PALETTES:
        return PALETTES[name]
    return PALETTES["fanfilm-crimson"]


def load_fonts(font_pack: FontPack) -> None:
    """Load crisp Roboto UI + FontAwesome 6 Solid icon fonts."""
    pkg_assets = os.path.join(os.path.dirname(imgui_bundle.__file__), "assets", "fonts")
    reg_path = os.path.join(pkg_assets, "Roboto", "Roboto-Regular.ttf")
    bold_path = os.path.join(pkg_assets, "Roboto", "Roboto-Bold.ttf")
    fa_path = os.path.join(pkg_assets, "Font_Awesome_6_Free-Solid-900.otf")

    def _load_with_fa(font_path: str, size: float, icon_size: float) -> imgui.ImFont:
        p = hello_imgui.FontLoadingParams()
        p.inside_assets = False
        font = hello_imgui.load_font(font_path, size, p)
        if os.path.isfile(fa_path):
            p_fa = hello_imgui.FontLoadingParams()
            p_fa.inside_assets = False
            p_fa.merge_to_last_font = True
            hello_imgui.load_font(fa_path, icon_size, p_fa)
        return font

    font_pack.regular = _load_with_fa(reg_path, 16.0, 14.0)
    font_pack.bold = _load_with_fa(bold_path, 16.0, 14.0)
    font_pack.title = _load_with_fa(bold_path, 22.0, 18.0)
    font_pack.small = _load_with_fa(reg_path, 13.5, 12.0)


def apply_cinema_style(pal: ThemePalette) -> None:
    """Apply rounded dark cinema ImGui styling."""
    style = imgui.get_style()
    style.window_rounding = 0.0
    style.child_rounding = 10.0
    style.frame_rounding = 8.0
    style.popup_rounding = 10.0
    style.scrollbar_rounding = 8.0
    style.grab_rounding = 6.0
    style.tab_rounding = 8.0

    style.window_border_size = 0.0
    style.child_border_size = 1.0
    style.popup_border_size = 1.0
    style.frame_border_size = 0.0

    style.window_padding = imgui.ImVec2(14.0, 12.0)
    style.frame_padding = imgui.ImVec2(12.0, 7.0)
    style.item_spacing = imgui.ImVec2(10.0, 8.0)
    style.scrollbar_size = 11.0

    c = imgui.Col_
    color_map = {
        c.window_bg: pal.bg,
        c.child_bg: pal.surface,
        c.popup_bg: pal.surface,
        c.border: pal.border,
        c.border_shadow: (0.0, 0.0, 0.0, 0.0),
        c.text: pal.text,
        c.text_disabled: pal.text_muted,
        c.frame_bg: pal.card,
        c.frame_bg_hovered: pal.card_hover,
        c.frame_bg_active: pal.card_hover,
        c.button: pal.card,
        c.button_hovered: pal.card_hover,
        c.button_active: pal.primary,
        c.header: (pal.primary[0], pal.primary[1], pal.primary[2], 0.30),
        c.header_hovered: (pal.primary[0], pal.primary[1], pal.primary[2], 0.55),
        c.header_active: pal.primary,
        c.tab: pal.card,
        c.tab_hovered: pal.card_hover,
        c.tab_selected: pal.primary,
        c.title_bg: pal.surface,
        c.title_bg_active: pal.card,
        c.scrollbar_bg: (0.0, 0.0, 0.0, 0.15),
        c.scrollbar_grab: pal.border,
        c.scrollbar_grab_hovered: pal.text_muted,
        c.scrollbar_grab_active: pal.primary,
        c.check_mark: pal.primary,
        c.slider_grab: pal.primary,
        c.plot_histogram: pal.primary,
        c.table_header_bg: pal.card,
        c.table_border_strong: pal.border,
        c.table_border_light: (pal.border[0], pal.border[1], pal.border[2], 0.35),
        c.table_row_bg: (0.0, 0.0, 0.0, 0.0),
        c.table_row_bg_alt: (1.0, 1.0, 1.0, 0.025),
        c.modal_window_dim_bg: (0.0, 0.0, 0.0, 0.65),
        c.separator: pal.border,
    }
    for col_id, rgba in color_map.items():
        style.set_color_(col_id, vec4(rgba))


def draw_pill(
    draw_list: imgui.ImDrawList,
    pos: imgui.ImVec2,
    text: str,
    bg_color: tuple[float, float, float, float],
    text_color: tuple[float, float, float, float],
    pad_x: float = 7.0,
    pad_y: float = 3.0,
    rounding: float = 6.0,
) -> float:
    """Draw a rounded pill badge at pos and return its rendered width."""
    txt_sz = imgui.calc_text_size(text)
    w = txt_sz.x + pad_x * 2.0
    h = txt_sz.y + pad_y * 2.0
    p_max = imgui.ImVec2(pos.x + w, pos.y + h)
    draw_list.add_rect_filled(pos, p_max, u32(bg_color), rounding)
    draw_list.add_text(imgui.ImVec2(pos.x + pad_x, pos.y + pad_y), u32(text_color), text)
    return w


def begin_primary_button_style(pal: ThemePalette) -> None:
    imgui.push_style_color(imgui.Col_.button, vec4(pal.primary))
    imgui.push_style_color(imgui.Col_.button_hovered, vec4(pal.primary_hover))
    imgui.push_style_color(imgui.Col_.button_active, vec4(pal.primary))


def end_primary_button_style() -> None:
    imgui.pop_style_color(3)
