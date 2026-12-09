"""FanFilm native GPU Desktop GUI application runner."""

from __future__ import annotations

from typing import Optional

from imgui_bundle import hello_imgui, imgui

from gui.controller import GuiController
from gui.textures import PosterTextureCache
from gui.theme import FontPack, apply_cinema_style, get_palette, load_fonts
from gui.views import render_main_window


def run_gui(hidden: bool = False, max_frames: int = 0) -> None:
    """Launch the FanFilm Dear ImGui desktop application."""
    ctrl = GuiController()
    textures = PosterTextureCache()
    fonts = FontPack()
    state: dict[str, Optional[str] | int] = {"applied_theme": None, "frames": 0}

    params = hello_imgui.RunnerParams()
    params.app_window_params.window_title = "FanFilm"
    params.app_window_params.window_geometry.size = (1380, 860)
    params.app_window_params.restore_previous_geometry = True
    params.app_window_params.hidden = hidden
    params.ini_disable = True

    params.imgui_window_params.default_imgui_window_type = (
        hello_imgui.DefaultImGuiWindowType.no_default_window
    )
    params.imgui_window_params.show_menu_bar = False
    params.imgui_window_params.show_status_bar = False

    params.fps_idling.enable_idling = True
    params.callbacks.default_icon_font = hello_imgui.DefaultIconFont.font_awesome6

    def _on_load_fonts() -> None:
        load_fonts(fonts)

    def _on_setup_style() -> None:
        pal = get_palette(ctrl.theme_name)
        apply_cinema_style(pal)
        state["applied_theme"] = ctrl.theme_name

    def _on_post_init() -> None:
        ctrl.startup()

    def _on_before_exit() -> None:
        ctrl.shutdown()
        textures.shutdown()

    def _on_show_gui() -> None:
        ctrl.pump_events()
        textures.pump_uploads()

        if state["applied_theme"] != ctrl.theme_name:
            pal = get_palette(ctrl.theme_name)
            apply_cinema_style(pal)
            state["applied_theme"] = ctrl.theme_name
        else:
            pal = get_palette(ctrl.theme_name)

        params.fps_idling.enable_idling = not (ctrl.has_active_work or textures.has_pending)

        vp = imgui.get_main_viewport()
        imgui.set_next_window_pos(vp.work_pos, imgui.Cond_.always)
        imgui.set_next_window_size(vp.work_size, imgui.Cond_.always)
        imgui.push_style_var(imgui.StyleVar_.window_padding, imgui.ImVec2(0.0, 0.0))
        imgui.push_style_var(imgui.StyleVar_.window_rounding, 0.0)
        imgui.push_style_var(imgui.StyleVar_.window_border_size, 0.0)
        flags = (
            imgui.WindowFlags_.no_title_bar
            | imgui.WindowFlags_.no_resize
            | imgui.WindowFlags_.no_move
            | imgui.WindowFlags_.no_collapse
            | imgui.WindowFlags_.no_bring_to_front_on_focus
        )
        opened = imgui.begin("##fanfilm_root", None, flags)
        imgui.pop_style_var(3)
        if opened:
            render_main_window(ctrl, textures, pal, fonts)
        imgui.end()

        if max_frames > 0:
            state["frames"] = int(state["frames"] or 0) + 1
            if int(state["frames"] or 0) >= max_frames:
                params.app_shall_exit = True

    params.callbacks.load_additional_fonts = _on_load_fonts
    params.callbacks.setup_imgui_style = _on_setup_style
    params.callbacks.post_init = _on_post_init
    params.callbacks.before_exit = _on_before_exit
    params.callbacks.show_gui = _on_show_gui

    hello_imgui.run(params)
