"""Cinema OLED palettes, typography, gradients, and UV crop helpers."""

from __future__ import annotations

from dataclasses import dataclass
import os
from typing import Optional

import imgui_bundle
from imgui_bundle import hello_imgui, imgui


@dataclass(frozen=True)
class ThemePalette:
    """RGBA tuples (0..1 floats) tuned for OLED Cinema UI."""

    key: str
    bg: tuple[float, float, float, float]
    rail: tuple[float, float, float, float]
    surface: tuple[float, float, float, float]
    card: tuple[float, float, float, float]
    card_hover: tuple[float, float, float, float]
    glass: tuple[float, float, float, float]
    border: tuple[float, float, float, float]
    primary: tuple[float, float, float, float]
    primary_hover: tuple[float, float, float, float]
    cta_text: tuple[float, float, float, float]
    secondary: tuple[float, float, float, float]
    gold: tuple[float, float, float, float]
    green: tuple[float, float, float, float]
    red: tuple[float, float, float, float]
    purple: tuple[float, float, float, float]
    text: tuple[float, float, float, float]
    text_muted: tuple[float, float, float, float]


PALETTES: dict[str, ThemePalette] = {
    "fanfilm-purple": ThemePalette(
        key="fanfilm-purple",
        bg=(0.031, 0.035, 0.055, 1.0),         # #08090e
        rail=(0.043, 0.047, 0.075, 1.0),       # #0b0c13
        surface=(0.059, 0.067, 0.106, 1.0),    # #0f111b
        card=(0.082, 0.094, 0.149, 1.0),       # #151826
        card_hover=(0.125, 0.141, 0.220, 1.0), # #202438
        glass=(1.0, 1.0, 1.0, 0.14),
        border=(0.212, 0.231, 0.341, 0.55),
        primary=(0.659, 0.251, 0.945, 1.0),    # Vivid neon violet #a840f1
        primary_hover=(0.745, 0.373, 0.976, 1.0),
        cta_text=(1.0, 1.0, 1.0, 1.0),
        secondary=(0.925, 0.282, 0.600, 1.0),  # Magenta accent #ec4899
        gold=(0.961, 0.725, 0.141, 1.0),       # Warm star gold #f5b924
        green=(0.063, 0.725, 0.506, 1.0),
        red=(0.937, 0.267, 0.267, 1.0),
        purple=(0.659, 0.251, 0.945, 1.0),
        text=(0.965, 0.973, 0.988, 1.0),
        text_muted=(0.647, 0.682, 0.765, 1.0),
    ),
    "fanfilm-gold": ThemePalette(
        key="fanfilm-gold",
        bg=(0.031, 0.035, 0.051, 1.0),
        rail=(0.043, 0.047, 0.067, 1.0),
        surface=(0.063, 0.071, 0.098, 1.0),
        card=(0.086, 0.098, 0.137, 1.0),
        card_hover=(0.129, 0.149, 0.204, 1.0),
        glass=(1.0, 1.0, 1.0, 0.14),
        border=(0.235, 0.255, 0.325, 0.55),
        primary=(0.949, 0.725, 0.078, 1.0),    # Cinema Solar Gold #f2b914
        primary_hover=(0.988, 0.812, 0.235, 1.0),
        cta_text=(0.04, 0.04, 0.06, 1.0),
        secondary=(0.220, 0.741, 0.973, 1.0),
        gold=(0.949, 0.725, 0.078, 1.0),
        green=(0.063, 0.725, 0.506, 1.0),
        red=(0.937, 0.267, 0.267, 1.0),
        purple=(0.655, 0.545, 0.980, 1.0),
        text=(0.969, 0.973, 0.984, 1.0),
        text_muted=(0.643, 0.678, 0.749, 1.0),
    ),
    "fanfilm-crimson": ThemePalette(
        key="fanfilm-crimson",
        bg=(0.031, 0.035, 0.055, 1.0),
        rail=(0.043, 0.047, 0.075, 1.0),
        surface=(0.063, 0.071, 0.110, 1.0),
        card=(0.086, 0.102, 0.157, 1.0),
        card_hover=(0.129, 0.153, 0.235, 1.0),
        glass=(1.0, 1.0, 1.0, 0.14),
        border=(0.220, 0.247, 0.349, 0.55),
        primary=(0.882, 0.114, 0.282, 1.0),    # Crimson #e11d48
        primary_hover=(0.957, 0.247, 0.369, 1.0),
        cta_text=(1.0, 1.0, 1.0, 1.0),
        secondary=(0.949, 0.725, 0.078, 1.0),
        gold=(0.961, 0.725, 0.141, 1.0),
        green=(0.063, 0.725, 0.506, 1.0),
        red=(0.937, 0.267, 0.267, 1.0),
        purple=(0.659, 0.251, 0.945, 1.0),
        text=(0.965, 0.973, 0.988, 1.0),
        text_muted=(0.647, 0.682, 0.765, 1.0),
    ),
}


@dataclass
class FontPack:
    regular: Optional[imgui.ImFont] = None
    bold: Optional[imgui.ImFont] = None
    title: Optional[imgui.ImFont] = None
    hero: Optional[imgui.ImFont] = None
    small: Optional[imgui.ImFont] = None


def vec4(c: tuple[float, float, float, float]) -> imgui.ImVec4:
    return imgui.ImVec4(c[0], c[1], c[2], c[3])


def u32(c: tuple[float, float, float, float]) -> int:
    return imgui.color_convert_float4_to_u32(vec4(c))


def get_palette(name: str | None) -> ThemePalette:
    if name in PALETTES:
        return PALETTES[name]
    return PALETTES["fanfilm-purple"]


def load_fonts(font_pack: FontPack) -> None:
    """Load scaled Roboto UI + FontAwesome 6 Solid icon fonts."""
    pkg_assets = os.path.join(os.path.dirname(imgui_bundle.__file__), "assets", "fonts")
    reg_path = os.path.join(pkg_assets, "Roboto", "Roboto-Regular.ttf")
    bold_path = os.path.join(pkg_assets, "Roboto", "Roboto-Bold.ttf")
    fa_path = os.path.join(pkg_assets, "Font_Awesome_6_Free-Solid-900.otf")

    def _load(font_path: str, size: float, icon_size: float) -> imgui.ImFont:
        p = hello_imgui.FontLoadingParams()
        p.inside_assets = False
        font = hello_imgui.load_font(font_path, size, p)
        if os.path.isfile(fa_path):
            p_fa = hello_imgui.FontLoadingParams()
            p_fa.inside_assets = False
            p_fa.merge_to_last_font = True
            hello_imgui.load_font(fa_path, icon_size, p_fa)
        return font

    font_pack.regular = _load(reg_path, 15.5, 14.0)
    font_pack.bold = _load(bold_path, 16.0, 14.5)
    font_pack.title = _load(bold_path, 21.0, 18.0)
    font_pack.hero = _load(bold_path, 35.0, 22.0)
    font_pack.small = _load(reg_path, 13.0, 11.5)


def apply_cinema_style(pal: ThemePalette) -> None:
    """Apply rounded OLED dark cinema ImGui styling."""
    style = imgui.get_style()
    style.window_rounding = 0.0
    style.child_rounding = 12.0
    style.frame_rounding = 10.0
    style.popup_rounding = 12.0
    style.scrollbar_rounding = 8.0
    style.grab_rounding = 8.0
    style.tab_rounding = 8.0

    style.window_border_size = 0.0
    style.child_border_size = 0.0
    style.popup_border_size = 1.0
    style.frame_border_size = 0.0

    style.window_padding = imgui.ImVec2(14.0, 12.0)
    style.frame_padding = imgui.ImVec2(12.0, 7.0)
    style.item_spacing = imgui.ImVec2(10.0, 8.0)
    style.scrollbar_size = 9.0

    c = imgui.Col_
    color_map = {
        c.window_bg: pal.bg,
        c.child_bg: (0.0, 0.0, 0.0, 0.0),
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
        c.header_hovered: (pal.primary[0], pal.primary[1], pal.primary[2], 0.50),
        c.header_active: pal.primary,
        c.tab: pal.card,
        c.tab_hovered: pal.card_hover,
        c.tab_selected: pal.primary,
        c.title_bg: pal.surface,
        c.title_bg_active: pal.card,
        c.scrollbar_bg: (0.0, 0.0, 0.0, 0.0),
        c.scrollbar_grab: (1.0, 1.0, 1.0, 0.18),
        c.scrollbar_grab_hovered: (1.0, 1.0, 1.0, 0.32),
        c.scrollbar_grab_active: pal.primary,
        c.check_mark: pal.primary,
        c.slider_grab: pal.primary,
        c.plot_histogram: pal.primary,
        c.table_header_bg: pal.card,
        c.table_border_strong: pal.border,
        c.table_border_light: (pal.border[0], pal.border[1], pal.border[2], 0.30),
        c.table_row_bg: (0.0, 0.0, 0.0, 0.0),
        c.table_row_bg_alt: (1.0, 1.0, 1.0, 0.025),
        c.modal_window_dim_bg: (0.0, 0.0, 0.0, 0.72),
        c.separator: (1.0, 1.0, 1.0, 0.09),
    }
    for col_id, rgba in color_map.items():
        style.set_color_(col_id, vec4(rgba))


def center_crop_uv(
    tex_w: float,
    tex_h: float,
    dst_w: float,
    dst_h: float,
    focus_y: float = 0.32,
) -> tuple[imgui.ImVec2, imgui.ImVec2]:
    """Compute CSS object-fit: cover UVs without distorting aspect ratio."""
    if tex_w <= 0 or tex_h <= 0 or dst_w <= 0 or dst_h <= 0:
        return imgui.ImVec2(0.0, 0.0), imgui.ImVec2(1.0, 1.0)
    src_ar = tex_w / tex_h
    dst_ar = dst_w / dst_h
    if src_ar > dst_ar:
        # Source wider than box -> crop horizontally
        keep = dst_ar / src_ar
        pad_u = (1.0 - keep) * 0.5
        return imgui.ImVec2(pad_u, 0.0), imgui.ImVec2(1.0 - pad_u, 1.0)
    # Source taller than box -> crop vertically biased toward focus_y
    keep = src_ar / dst_ar
    excess = 1.0 - keep
    v0 = excess * focus_y
    return imgui.ImVec2(0.0, v0), imgui.ImVec2(1.0, v0 + keep)


def draw_backdrop_cover(
    dl: imgui.ImDrawList,
    p_min: imgui.ImVec2,
    p_max: imgui.ImVec2,
    tex: Optional[hello_imgui.ImageAndSize],
    pal: ThemePalette,
    rounding: float = 14.0,
) -> None:
    """Draw aspect-cropped widescreen hero backdrop with multi-angle cinema scrims."""
    w = p_max.x - p_min.x
    h = p_max.y - p_min.y
    if tex and tex.texture_id:
        uv0, uv1 = center_crop_uv(float(tex.size.x), float(tex.size.y), w, h, focus_y=0.25)
        dl.add_image_rounded(
            imgui.ImTextureRef(tex.texture_id),
            p_min,
            p_max,
            uv0,
            uv1,
            0xFFFFFFFF,
            rounding,
        )
    else:
        dl.add_rect_filled_multi_color(
            p_min,
            p_max,
            u32((0.12, 0.09, 0.22, 1.0)),
            u32((0.06, 0.08, 0.16, 1.0)),
            u32(pal.bg),
            u32(pal.bg),
        )

    bg_r, bg_g, bg_b, _ = pal.bg
    # Horizontal left-to-right readability gradient (opaque dark left -> transparent right)
    split_x = p_min.x + w * 0.68
    dl.add_rect_filled_multi_color(
        p_min,
        imgui.ImVec2(split_x, p_max.y),
        u32((bg_r, bg_g, bg_b, 0.94)),
        u32((bg_r, bg_g, bg_b, 0.14)),
        u32((bg_r, bg_g, bg_b, 0.22)),
        u32((bg_r, bg_g, bg_b, 0.96)),
    )
    # Soft dark tint on far right so Last Watched cards stay sharp too
    dl.add_rect_filled_multi_color(
        imgui.ImVec2(split_x, p_min.y),
        p_max,
        u32((bg_r, bg_g, bg_b, 0.14)),
        u32((bg_r, bg_g, bg_b, 0.42)),
        u32((bg_r, bg_g, bg_b, 0.68)),
        u32((bg_r, bg_g, bg_b, 0.22)),
    )
    # Bottom smooth fade into the main OLED canvas
    fade_top = p_min.y + h * 0.54
    dl.add_rect_filled_multi_color(
        imgui.ImVec2(p_min.x, fade_top),
        p_max,
        u32((bg_r, bg_g, bg_b, 0.0)),
        u32((bg_r, bg_g, bg_b, 0.0)),
        u32((bg_r, bg_g, bg_b, 1.0)),
        u32((bg_r, bg_g, bg_b, 1.0)),
    )


def draw_pill(
    draw_list: imgui.ImDrawList,
    pos: imgui.ImVec2,
    text: str,
    bg_color: tuple[float, float, float, float],
    text_color: tuple[float, float, float, float],
    pad_x: float = 10.0,
    pad_y: float = 4.0,
    rounding: float = 12.0,
    border_color: Optional[tuple[float, float, float, float]] = None,
) -> float:
    """Draw a rounded glass/solid pill tag and return rendered width."""
    txt_sz = imgui.calc_text_size(text)
    w = txt_sz.x + pad_x * 2.0
    h = txt_sz.y + pad_y * 2.0
    p_max = imgui.ImVec2(pos.x + w, pos.y + h)
    draw_list.add_rect_filled(pos, p_max, u32(bg_color), rounding)
    if border_color is not None:
        draw_list.add_rect(pos, p_max, u32(border_color), rounding, 1.0)
    draw_list.add_text(imgui.ImVec2(pos.x + pad_x, pos.y + pad_y), u32(text_color), text)
    return w


def begin_primary_button_style(pal: ThemePalette) -> None:
    imgui.push_style_color(imgui.Col_.button, vec4(pal.primary))
    imgui.push_style_color(imgui.Col_.button_hovered, vec4(pal.primary_hover))
    imgui.push_style_color(imgui.Col_.button_active, vec4(pal.primary))
    imgui.push_style_color(imgui.Col_.text, vec4(pal.cta_text))


def end_primary_button_style() -> None:
    imgui.pop_style_color(4)
