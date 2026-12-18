from __future__ import annotations

import colorsys
import pathlib
import warnings
from typing import Any

import numpy as np
import param
from bokeh.themes import Theme as _BkTheme
from panel.config import config
from panel.io.resources import (
    CDN_DIST,
    component_resource_path,
    resolve_custom_path,
)
from panel.io.state import state
from panel.pane import DataFrame, Markdown
from panel.theme.base import THEME_CSS, Design, Inherit, Theme
from panel.theme.material import Material, MaterialDarkTheme, MaterialDefaultTheme
from panel.util import relative_to
from panel.viewable import Viewable
from panel.widgets import Tabulator

try:
    from panel.theme.code import code_theme_palettes
except ImportError:
    code_theme_palettes = None  # type: ignore[assignment]

# Panel 1.10 resolves generated widgets and loading resources through the
# active Design, which replaces patching Panel's globals at import time.
PANEL_DESIGN_HOOKS = hasattr(Design, 'component_mapping')

MODES = ('light', 'dark')

_code_theme_warned = False


def _merge_theme_settings(shared: dict, overrides: dict) -> dict:
    merged = shared.copy()
    for key, value in overrides.items():
        if isinstance(value, dict) and isinstance(shared.get(key), dict):
            value = _merge_theme_settings(shared[key], value)
        merged[key] = value
    return merged


def resolve_code_theme(theme_config: Any) -> Any:
    """
    Returns a copy of a theme_config in which every code theme is replaced
    by its palette for the color mode it applies to, mapping the name of
    each --code-* variable, without the prefix, to its color.

    The frontend only selects a mode when both light and dark are present.
    Each mode inherits the top-level settings and can override them,
    including the code theme.
    """
    global _code_theme_warned
    if not isinstance(theme_config, dict):
        return theme_config
    halves = [
        mode for mode in MODES
        if isinstance(theme_config.get(mode), dict) and 'code' in theme_config[mode]
    ]
    if 'code' not in theme_config and not halves:
        return theme_config
    config = {k: v for k, v in theme_config.items() if k != 'code'}
    if code_theme_palettes is None:
        if not _code_theme_warned:
            warnings.warn(
                "A 'code' theme in theme_config requires a version of Panel that "
                "provides panel.theme.code.code_theme_palettes, it is ignored.",
                UserWarning, stacklevel=2
            )
            _code_theme_warned = True
        for mode in halves:
            config[mode] = {k: v for k, v in theme_config[mode].items() if k != 'code'}
        return config
    code = theme_config.get('code')
    if code is None and not any(config[mode]['code'] is not None for mode in halves):
        return config
    palettes = None if code is None else code_theme_palettes(code)
    shared = {k: v for k, v in config.items() if k not in MODES}
    resolved = {}
    for index, mode in enumerate(MODES):
        overrides = config.get(mode)
        half = _merge_theme_settings(shared, overrides if isinstance(overrides, dict) else {})
        if half.get('code') is not None:
            half['code'] = code_theme_palettes(half['code'])[index]
        elif palettes:
            half['code'] = palettes[index]
        resolved[mode] = half
    return resolved


class ThemeConfig(param.Dict):
    """
    A theme_config, which validates its code themes when it is set.
    """

    def _validate(self, val):
        super()._validate(val)
        resolve_code_theme(val)


# Panel's base template names these like its classic templates.
FAVICON_VAR, APPLE_ICON_VAR, THEME_MANAGED_VAR = (
    ('app_favicon', 'apple_icon', 'theme_managed') if PANEL_DESIGN_HOOKS
    else ('favicon', 'apple_touch_icon', 'is_page')
)

MATERIAL_UI_ICONS = """
.material-icons { font-family: 'Material Icons'; }
.material-icons-outlined { font-family: 'Material Icons Outlined'; }
"""

MATERIAL_THEME = {
    "attrs": {
        "Axis": {
            "axis_label_standoff": 10,
            "axis_label_text_font_size": "1.25em",
            "axis_label_text_font_style": "normal",
            "major_label_text_font_size": "1.025em",
        },
        "Legend": {
            "spacing": 8,
            "glyph_width": 15,
            "label_standoff": 8,
            "label_text_font_size": "1.025em",
        },
        "ColorBar": {
            "title_text_font_size": "1.025em",
            "title_text_font_style": "normal",
            "major_label_text_font_size": "1.025em",
        },
        "Title": {
            "text_font_size": "1.15em",
        },
    }
}

def rgb2hex(rgb: tuple[int, int, int]) -> str:
    """
    Convert RGB tuple to hex.

    Parameters
    ----------
    rgb : tuple
        The RGB(A) tuple to convert.

    Returns
    -------
    str
        The hex color.
    """
    return "#{:02x}{:02x}{:02x}".format(*(int(v*255) for v in rgb))

def hex2rgb(hex: str) -> tuple[int, int, int]:
    """
    Convert hex color to RGB tuple.

    Parameters
    ----------
    hex : str
        The hex color to convert.

    Returns
    -------
    tuple[int, int, int]
        The RGB tuple.
    """
    return tuple(int(hex[i : i + 2], 16) for i in range(1, 6, 2))  # type: ignore[return-value]

def linear_gradient(start_hex: str, finish_hex: str, n: int = 10) -> list[str]:
    """
    Interpolates the color gradient between to hex colors.

    Parameters
    ----------
    start_hex : str
        The starting hex color.
    finish_hex : str
        The finishing hex color.
    n : int, optional
        The number of colors to generate.

    Returns
    -------
    list[str]
        A list of colors in hex format.
    """
    s = hex2rgb(start_hex)
    f = hex2rgb(finish_hex)
    gradient = [s]
    for t in range(1, n):
        curr_vector = tuple(int(s[j] + (float(t)/(n-1))*(f[j]-s[j])) for j in range(3))
        gradient.append(curr_vector)  # type: ignore[arg-type]
    return [rgb2hex([c/255. for c in rgb]) for rgb in gradient]  # type: ignore[arg-type]

def generate_palette(color: str, n_colors: int = 3) -> list[str]:
    """
    Generate a palette of colors from a base color.

    Parameters
    ----------
    color : str
        The base color to generate the palette from.
    n_colors : int, optional
        The number of colors to generate.

    Returns
    -------
    list[str]
        A list of colors in hex format.
    """
    hex_color = color.lstrip("#")
    r, g, b = tuple(int(hex_color[i : i + 2], 16) / 255.0 for i in (0, 2, 4))
    h, l, s = colorsys.rgb_to_hls(r, g, b)  # noqa

    hues = np.linspace(0, 1, int(n_colors) + 1)[:-1]
    hues += h
    hues %= 1
    hues -= hues.astype(int)
    rgb_palette = [colorsys.hls_to_rgb(h_i, l, s) for h_i in hues]
    hex_palette = [
        f"#{int(r_i * 255):02x}{int(g_i * 255):02x}{int(b_i * 255):02x}"
        for r_i, g_i, b_i in rgb_palette
    ]
    return hex_palette


class MuiDefaultTheme(MaterialDefaultTheme):

    bokeh_theme = param.ClassSelector(
        class_=(_BkTheme, str), default=_BkTheme(json=MATERIAL_THEME))

class MuiDarkTheme(MaterialDarkTheme):

    bokeh_theme = param.ClassSelector(
        class_=(_BkTheme, str), default=_BkTheme(json=MATERIAL_THEME))


class MaterialDesign(Material):

    modifiers = {
        **Material.modifiers,
        Viewable: {
            'stylesheets': Material.modifiers[Viewable]['stylesheets'] + [MATERIAL_UI_ICONS]
        },
        # Panel's table styles draw a full grid, which reads as unthemed
        # next to MUI components.
        DataFrame: {
            'stylesheets': [Inherit, 'css/dataframe.css']
        },
        Markdown: {
            'stylesheets': [Inherit, 'css/markdown.css']
        },
        # Tabulator's plain theme is the smallest base for css/tabulator.css
        # to restyle; an explicitly passed theme is kept. The stylesheets are
        # listed rather than inherited so that the Tabulator rules Material
        # adds for its own look are replaced, not layered underneath.
        Tabulator: {
            'theme': 'default',
            'stylesheets': [
                s for s in Material.modifiers[Viewable]['stylesheets'] if s is not Inherit
            ] + [MATERIAL_UI_ICONS, 'css/tabulator.css']
        },
    }

    _resources = {}
    _template_variables = {'material_ui': True}
    _themes = {'dark': MuiDarkTheme, 'default': MuiDefaultTheme}

    def _wrapper(self, viewable):
        # Served documents are themed by the template, notebook outputs are not.
        if hasattr(viewable, '_esm_base') or (state.curdoc and state.curdoc.session_context):
            return viewable
        from .layout.base import MaterialWrapper
        return MaterialWrapper(viewable)

    @classmethod
    def _get_modifiers(cls, viewable, theme, isolated=None):
        if isolated is None:
            isolated = not hasattr(viewable, '_esm_base')
        theme_type = type(theme) if isinstance(theme, Theme) else theme
        is_server = bool(state.curdoc.session_context) if not state._is_pyodide and state.curdoc else False
        modifiers, child_modifiers = cls._resolve_modifiers(type(viewable), theme_type, is_server=is_server)  # type: ignore
        modifiers = dict(modifiers)
        if isinstance(viewable, Tabulator) and viewable.theme not in ('default', viewable.param.theme.default):
            # The pmui stylesheet would restyle an explicitly chosen Tabulator theme.
            own = cls._resolve_stylesheets(['css/tabulator.css'], MaterialDesign, [])
            modifiers['stylesheets'] = [s for s in modifiers['stylesheets'] if s not in own]
        if hasattr(viewable, '_esm_base'):
            del modifiers['stylesheets']
        else:
            pre = list(cls._resources.get('css', {}).values())
            css = pathlib.Path(theme.css)
            if css:
                if relative_to(css, THEME_CSS):
                    css = f'{CDN_DIST}bundled/theme/{css.name}'
                elif resolve_custom_path(theme, css):
                    css = component_resource_path(theme, 'css', css)
                else:
                    css = css.read_text(encoding='utf-8')
                pre.append(css)
            modifiers['stylesheets'] = pre + modifiers['stylesheets']
        return modifiers, child_modifiers


param.Parameterized.__setattr__(config, 'design', MaterialDesign)
