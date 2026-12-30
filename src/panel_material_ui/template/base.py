from __future__ import annotations

import functools
import inspect
import os
import pathlib
import typing as t
import warnings
import weakref

import panel
import param
from jinja2 import Template
from panel.config import _base_config, config
from panel.io.resources import ResourceComponent, Resources
from panel.io.state import state
from panel.util import edit_readonly
from panel.viewable import Child, Children
from param.parameterized import edit_constant

from .. import _utils
from .._utils import _read_icon
from ..base import (
    BASE_TEMPLATE,
    MaterialComponent,
    ThemedTransform,
    _env,
    align_session_theme,
    aligning_session_theme,
    custom_bokeh_theme,
)
from ..theme import APPLE_ICON_VAR, FAVICON_VAR, THEME_MANAGED_VAR
from ..widgets.base import MaterialWidget

if t.TYPE_CHECKING:
    from bokeh.document import Document
    from bokeh.model import Model
    from panel.io.location import LocationAreaBase
    from panel.io.resources import ResourcesType
    from pyviz_comms import Comm

_INTERNAL_DIRS = tuple(
    os.path.dirname(path) for path in (panel.__file__, param.__file__, os.path.dirname(__file__))
)

SIDEBAR_VARIANTS = ["persistent", "temporary", "permanent", "auto"]


@functools.cache
def parse_template(tmpl, *args, **kwargs):
    if os.path.isfile(tmpl):
        tmpl = pathlib.Path(tmpl).read_text(encoding='utf-8')
    return _env.from_string(tmpl, *args, **kwargs)


def _unwatch_busy(watchers: list[param.parameterized.Watcher]) -> None:
    while watchers:
        state.param.unwatch(watchers.pop())


class Meta(param.Parameterized):
    """
    Meta allows controlling meta tags and other HTML head elements.
    """

    name = param.String(default="Panel App", doc="The name of the page.", constant=True)
    title = param.String(default=None, doc="The title of the page.", constant=True)
    description = param.String(default=None, doc="The description of the page.", constant=True)
    keywords = param.String(default=None, doc="The keywords of the page.", constant=True)
    author = param.String(default=None, doc="The author of the page.", constant=True)
    viewport = param.String(default="width=device-width, initial-scale=1.0", doc="The viewport of the page.", constant=True)
    icon = param.String(default=None, doc="The 32x32 icon of the page.", constant=True)
    apple_touch_icon = param.String(default=None, doc="The apple 180x180 touch icon of the page.", constant=True)
    refresh = param.String(default=None, doc="The refresh of the page.", constant=True)

    def __init__(self, **params):
        if 'name' not in params:
            params["name"] = ""
        super().__init__(**params)


class Page(MaterialComponent, ResourceComponent):
    """
    The `Page` component is the equivalent of a `Template` in Panel.

    Unlike a `Template` the `Page` component is implemented entirely
    in Javascript, making it possible to dynamically update components.

    :References:

    - https://panel-material-ui.holoviz.org/reference/page/Page.html

    :Example:

    >>> Page(main=['# Content'], title='My App')
    """

    _constants = {"loading_inset": 0, "session_theme_owner": True}

    _session_theme_owner = True

    app_bar_width = param.ClassSelector(default=None, class_=(int, str, dict), precedence=-1, doc="""
        Deprecated alias for ``header_width``.""")

    apple_touch_icon = param.ClassSelector(default=None, class_=(str, pathlib.Path), doc="""
        The Apple touch icon of the page (file path, URL or data URI). Updates
        the document's ``<link rel="apple-touch-icon">`` tag live when changed.
        Falls back to ``meta.apple_touch_icon`` when unset.""")

    breakpoint: t.Literal["xs", "sm", "md", "lg", "xl"] | None = param.Selector(
        default=None,
        objects=["xs", "sm", "md", "lg", "xl"],
        allow_None=True,
        readonly=True,
        doc="""
        Current Material UI viewport breakpoint ('xs', 'sm', 'md', 'lg' or 'xl'),
        updated live from the browser via matchMedia. None before rendering.""")  # type: ignore[assignment]

    busy = param.Boolean(default=False, readonly=True, doc="Whether the page is busy.")

    busy_indicator: t.Literal["circular", "linear"] | None = param.Selector(default="linear", objects=["circular", "linear", None], doc="""
        The type of busy indicator to show.""")  # type: ignore[assignment]

    config = param.ClassSelector(default=_base_config(), class_=_base_config,
                                 constant=True, doc="""
        Configuration object declaring custom CSS and JS files to load
        specifically for this template.""")

    contextbar = Children(doc="Items rendered in the contextbar.")

    contextbar_open = param.Boolean(default=False, doc="Whether the contextbar is open or closed.")

    contextbar_resizable = param.Boolean(default=False, doc="Whether the contextbar can be resized by dragging.")

    contextbar_variant: t.Literal["persistent", "temporary", "permanent", "auto"] = param.Selector(
        default="temporary", objects=SIDEBAR_VARIANTS, doc="""
        Whether the contextbar is persistent, a temporary drawer, a permanent drawer, or automatically
        switches between the two based on screen size.""")  # type: ignore[assignment]

    contextbar_width = param.Integer(default=250, doc="Width of the contextbar")

    favicon = param.ClassSelector(default=None, class_=(str, pathlib.Path), doc="""
        The favicon of the page (file path, URL or data URI). Updates the
        document's ``<link rel="icon">`` tag live when changed. Falls back to
        ``meta.icon`` when unset.""")

    header = Children(doc="Items rendered in the header.")

    header_color: t.Literal["primary", "paper"] = param.Selector(default="primary", objects=["primary", "paper"], doc="""
        Background of the header. 'primary' fills it with the primary color
        and gives the components in it an inverted palette to match, which
        also applies to dialogs and menus they open. 'paper' renders a flat
        header on the paper background, separated from the content by a
        divider, and leaves the palette of its components unchanged.""")  # type: ignore[assignment]

    header_width = param.ClassSelector(default=None, class_=(int, str, dict), doc="""
        Maximum width of the header content. When set, the toolbar content is
        clamped to this width and centered. Accepts a number (interpreted as
        pixels), a CSS length string (e.g. '70ch', '60rem', '90%'), or a dict
        mapping Material UI breakpoints to widths (e.g. {'xs': '100%', 'md': 720,
        'lg': 960}), where each value applies at that breakpoint and up.
        Defaults to None (full width), independent of ``main_width``; set both
        to the same value to align the header with a clamped main area.""")

    main = Children(doc="Items rendered in the main area.")

    main_sidebar = Children(doc="""
        Items beside the main area, below the header. Unlike the page sidebar,
        this column belongs to the current section. It stays interactive while
        ``pending='main'`` and is hidden with the content for ``'section'``.""")

    main_width = param.ClassSelector(default=None, class_=(int, str, dict), doc="""
        Maximum width of the main content area. When set, the main content is
        clamped to this width and centered to improve readability. Accepts a
        number (interpreted as pixels), a CSS length string (e.g. '70ch',
        '60rem', '90%'), or a dict mapping Material UI breakpoints to widths
        (e.g. {'xs': '100%', 'md': 720, 'lg': 960}), where each value applies
        at that breakpoint and up. Defaults to None (full width).""")

    meta = param.ClassSelector(default=None, class_=Meta, doc="Meta tags and other HTML head elements.")

    leave_confirmation = param.Boolean(default=False, doc="""
        Whether the browser prompts for confirmation before leaving, reloading
        or closing the page.""")

    logo = param.ClassSelector(default=None, class_=(str, pathlib.Path, dict), doc="""
        Logo to render in the header. Can be a string, a pathlib.Path, or a dictionary with
        breakpoints as keys, e.g. {'sm': 'logo_mobile.png', 'md': 'logo.png'} or themes as keys, e.g.
        {'dark': 'logo_dark.png', 'light': 'logo.png'}.""")

    pending: t.Literal["main", "section"] | None = param.Selector(
        default=None, objects=["main", "section"], allow_None=True, doc="""
        Show navigation progress in place of the main content ('main') or
        both the main content and main_sidebar ('section'). Set to None to
        reveal the content. While pending, the header busy indicator is
        suppressed. The whole-page loading overlay is independent.""")  # type: ignore[assignment]

    pending_delay = param.Integer(default=300, bounds=(0, None), doc="""
        Milliseconds from the start of navigation until the spinner appears.""")

    pending_slow = Children(doc="""
        Items to show instead of the loading label after pending_slow_delay,
        for example a message and a Retry button with an app-defined callback.""")

    pending_slow_delay = param.Integer(default=15000, bounds=(0, None), doc="""
        Milliseconds from the start of navigation until pending_slow appears.""")

    rail = Children(doc="""
        Items rendered in a navigation rail, a narrow column docked to the
        left edge below the header, typically holding the app's top-level
        destinations. Below the 'sm' breakpoint the rail is hidden and its
        items are rendered at the top of the sidebar drawer instead, opened
        from the header's menu button.""")

    rail_collapse_button = param.Boolean(default=True, doc="""
        Whether the navigation rail ends with a button that collapses it.
        Turn it off to collapse the rail only from code or the Ctrl/Cmd+\\
        shortcut.""")

    rail_open = param.Boolean(default=True, doc="""
        Whether the navigation rail is shown on screens at or above the 'sm'
        breakpoint. The button at the bottom of the rail and Ctrl/Cmd+\\
        collapse it, giving its width back to the page, and a button at the
        left of the header shows it again. Below 'sm' the rail is part of the
        sidebar drawer and this has no effect. Watch it to remember a user's
        choice. A served Page takes the shortcut from anywhere, an inline one
        only while focus is inside it. On layouts that type \\ with
        AltGr/Option the shortcut is the key left of Enter instead.""")

    rail_width = param.Integer(default=80, bounds=(0, None), doc="Width of the navigation rail.")

    sidebar = Children(doc="Items rendered in the sidebar.")

    sidebar_open = param.Boolean(default=True, doc="Whether the sidebar is open or closed.")

    sidebar_resizable = param.Boolean(default=True, doc="Whether the sidebar can be resized by dragging.")

    sidebar_variant: t.Literal["persistent", "temporary", "permanent", "auto"] = param.Selector(
        default="auto", objects=SIDEBAR_VARIANTS, doc="""
        Whether the sidebar is persistent, a temporary drawer, a permanent drawer, or automatically
        switches between the two based on screen size.""")  # type: ignore[assignment]

    sidebar_width = param.Integer(default=320, doc="Width of the sidebar")

    site = param.String(default="", doc="""
        Name of the site, shown in the header before the title and linking to
        ``site_url``. When set, the title links to the current app instead.""")

    site_url = param.String(default="/", doc="""
        URL the logo and site name (or the title, when no ``site`` is set)
        link to. The default '/' is only linked when a
        Panel server serves the page; in a notebook or exported file it would
        resolve against the embedding page.""")

    template = param.ClassSelector(default=None, class_=(str, pathlib.Path, Template), doc="""
        Overrides the default jinja2 template. Template can be provided as a string,
        Path or jinja2.Template instance.""")

    theme_toggle = param.Boolean(default=True, doc="Whether to show a theme toggle button.")

    title = param.String(doc="""
        Title of the application. Updates ``document.title`` live when changed
        on a full-page app.""")

    _syncing_header_width = False

    _esm_base = "Page.jsx"
    _rename = {"app_bar_width": None, "config": None, "meta": None, "template": None}
    _source_transforms = {
        "header": None,
        "contextbar": None,
        "sidebar": None,
        "main": None,
        "main_sidebar": None,
        "pending_slow": None,
        "rail": None,
    }

    def __init__(self, **params):
        resources, meta = {}, {}
        if 'theme' in params:
            params['dark_theme'] = params.pop('theme') == 'dark'
        for k in list(params):
            if k.startswith('meta_'):
                meta[k.replace('meta_', '')] = params.pop(k)
            elif k in _base_config.param and k != 'name':
                resources[k] = params.pop(k)
        if "title" in params and "title" not in meta:
            meta["title"] = params["title"]
        if "meta" not in params:
            params["meta"] = Meta(**meta)
        # Served pages fill the viewport regardless, but rendered inline (e.g. in
        # a notebook) an unsized Page would shrink to its content width.
        if not {"sizing_mode", "width", "min_width", "max_width"} & set(params):
            params["sizing_mode"] = "stretch_width"
        if "app_bar_width" in params:
            self._warn_app_bar_width()
            app_bar_width = params.pop("app_bar_width")
            params.setdefault("header_width", app_bar_width)
        super().__init__(**params)
        self._sync_header_width(app_bar_width=self.header_width)
        with edit_constant(self.meta):
            self.meta.param.update(**meta)
        self.config.param.update(**resources)
        # Sync busy through a weakly referencing watcher on the global state,
        # a param reference would keep every Page alive forever. The watcher
        # is also dropped once the Page is no longer rendered anywhere.
        self._busy_watchers: list[param.parameterized.Watcher] = []
        weakref.finalize(self, _unwatch_busy, self._busy_watchers)
        self._watch_busy()

    def _watch_busy(self):
        if self._busy_watchers:
            return
        page_ref = weakref.ref(self)
        def _sync_busy(event):
            if (page := page_ref()) is not None:
                with _utils.edit_readonly_params(page, 'busy'):
                    page.busy = event.new
        self._busy_watchers.append(state.param.watch(_sync_busy, 'busy'))
        with _utils.edit_readonly_params(self, 'busy'):
            self.busy = state.busy

    def _cleanup(self, root: Model | None = None) -> None:
        super()._cleanup(root)
        if not self._models:
            _unwatch_busy(self._busy_watchers)

    @param.depends('template', watch=True, on_init=True)
    def _update_template(self):
        if self.template is None:
            self._template = BASE_TEMPLATE
        elif isinstance(self.template, (str, pathlib.Path)):
            self._template = parse_template(self.template)
        else:
            self._template = self.template

    @staticmethod
    def _warn_app_bar_width():
        # Point the warning at user code, past panel, param and panel_material_ui
        # frames, whether it was raised from the constructor or a watcher.
        frame, stacklevel = inspect.currentframe(), 1
        while frame and frame.f_code.co_filename.startswith(_INTERNAL_DIRS):
            frame, stacklevel = frame.f_back, stacklevel + 1
        del frame
        warnings.warn(
            "Page's 'app_bar_width' parameter is deprecated, use 'header_width' instead.",
            DeprecationWarning,
            stacklevel=stacklevel,
        )

    @param.depends('app_bar_width', watch=True)
    def _update_header_width(self):
        if self._syncing_header_width:
            return
        self._warn_app_bar_width()
        self._sync_header_width(header_width=self.app_bar_width)

    @param.depends('header_width', watch=True)
    def _update_app_bar_width(self):
        if not self._syncing_header_width:
            self._sync_header_width(app_bar_width=self.header_width)

    def _sync_header_width(self, **values):
        self._syncing_header_width = True
        try:
            self.param.update(**values)
        finally:
            self._syncing_header_width = False

    @param.depends('dark_theme', watch=True)
    def _update_config(self):
        if not aligning_session_theme():
            align_session_theme(self, self.dark_theme)

    def _add_resources(self, resources, extras, raw_css):
        for rname, res in resources.items():
            if not res:
                continue
            elif rname == "raw_css":
                raw_css += res
            elif rname not in extras:
                extras[rname] = res
            elif isinstance(res, dict):
                extras[rname].update(res)  # type: ignore
            elif isinstance(extras[rname], dict):
                extras[rname].update({r.split('/')[-1].split('.')[0]: r for r in res})
            else:
                extras[rname] += [  # type: ignore
                    r for r in res if r not in extras.get(rname, [])  # type: ignore
                ]

    def _process_param_change(self, params):
        params = super()._process_param_change(params)
        if logo := params.get('logo'):
            if isinstance(logo, dict):
                logo = {bp: _read_icon(lg) for bp, lg in logo.items()}
            else:
                logo = _read_icon(logo)
            params['logo'] = logo
        for icon_param, meta_param in (('favicon', 'icon'), ('apple_touch_icon', 'apple_touch_icon')):
            if icon_param in params:
                icon = params[icon_param] or getattr(self.meta, meta_param)
                params[icon_param] = str(_read_icon(icon)) if icon else None
        return params

    def _init_params(self) -> dict[str, t.Any]:
        params = super()._init_params()
        # Unset icons still sync, so the meta icons they fall back to reach the client.
        for icon_param in ('favicon', 'apple_touch_icon'):
            params.setdefault(icon_param, None)
        return params

    def _process_property_change(self, props):
        props = super()._process_property_change(props)
        # The icons are server file paths read and inlined by
        # _process_param_change, so a client write would let any browser
        # read image files from the server.
        for icon_param in ('apple_touch_icon', 'favicon', 'logo'):
            props.pop(icon_param, None)
        return props

    @param.depends('meta', watch=True)
    def _update_meta_icons(self):
        events = [
            param.parameterized.Event(
                what='value', name=icon_param, obj=self, cls=type(self),
                old=value, new=value, type='triggered'
            )
            for icon_param in ('favicon', 'apple_touch_icon')
            if not (value := getattr(self, icon_param))
        ]
        if events:
            self._param_change(*events)

    def _populate_template_variables(self, template_variables):
        template_variables['meta'] = self.meta
        if favicon := self.favicon or self.meta.icon:
            template_variables[FAVICON_VAR] = template_variables['favicon'] = _read_icon(favicon)
        if apple_touch_icon := self.apple_touch_icon or self.meta.apple_touch_icon:
            template_variables[APPLE_ICON_VAR] = template_variables['apple_touch_icon'] = _read_icon(apple_touch_icon)
        template_variables['resources'] = self.resolve_resources()
        template_variables[THEME_MANAGED_VAR] = template_variables['is_page'] = True

    def _get_model(
        self, doc: Document, root: Model | None = None,
        parent: Model | None = None, comm: Comm | None = None
    ) -> Model:
        self._watch_busy()
        return super()._get_model(doc, root, parent, comm)

    def _get_properties(self, doc: Document | None) -> dict[str, t.Any]:
        props = super()._get_properties(doc)
        served = bool(doc and doc.session_context and doc.session_context.server_context)
        if not served and self.site_url == "/":
            # Outside a server '/' resolves against the notebook or file that
            # embeds the page, so clicking it would navigate away from it.
            # Changing the model once it exists would sync "" back to site_url.
            props['data'].site_url = ""
        return props

    def resolve_resources(
        self,
        cdn: bool | t.Literal['auto'] = 'auto',
        extras: dict[str, dict[str, str]] | None = None
    ) -> ResourcesType:
        extras = extras or {}
        raw_css: list[str] = []
        config_resources = {
            rt: getattr(self.config, 'css_files' if rt == 'css' else rt)
            for rt in self._resources if rt == 'css' or rt in self.config.param
        }
        design_resources = self._design.resolve_resources()
        self._add_resources(design_resources, extras, raw_css)
        self._add_resources(config_resources, extras, raw_css)
        resources = super().resolve_resources(extras=extras)
        resources["raw_css"] += raw_css
        return resources

    def save(  # type: ignore[override]
        self,
        filename: str | os.PathLike | t.IO[t.Any],
        title: str | None = None,
        resources: Resources | None = None,
        template: str | Template | None = None,
        template_variables: dict[str, t.Any] | None = None,
        **kwargs
    ) -> None:
        if template_variables:
            template_variables = dict(template_variables)
        else:
            template_variables = {}
        if template is None:
            template = self._template
        self._populate_template_variables(template_variables)
        super().save(
            filename,
            title,
            resources,
            template,
            template_variables,
            **kwargs
        )

    def server_doc(
        self, doc: Document | None = None, title: str | None = None,
        location: bool | LocationAreaBase | None = True
    ) -> Document:
        title = title or self.title or (self.meta and self.meta.title) or 'Panel Application'
        doc = super().server_doc(doc, title, location)
        self._populate_template_variables(doc.template_variables)
        doc.template = self._template
        return doc


class ThemeToggle(MaterialWidget):
    """
    A toggle button to switch between light and dark themes.
    """

    color: t.Literal['primary', 'secondary'] = param.Selector(
        default='primary', objects=['primary', 'secondary'],
        doc="The color of the theme toggle.")  # type: ignore[assignment]

    theme: t.Literal['dark', 'default'] | None = param.Selector(
        default=None, objects=['dark', 'default'], constant=True,
        doc="The current theme.")  # type: ignore[assignment]

    value = param.Boolean(default=None, doc="Whether the theme toggle is on or off.")

    variant: t.Literal['icon', 'switch'] = param.Selector(
        default='icon', objects=['icon', 'switch'],
        doc="Whether to render just an icon or a toggle")  # type: ignore[assignment]

    width = param.Integer(default=None, doc="The width of the theme toggle.")

    _esm_base = "ThemeToggle.jsx"
    _esm_transforms = [ThemedTransform]
    _rename = {"theme_toggle": None}

    def _get_model(
        self, doc: Document, root: Model | None = None,
        parent: Model | None = None, comm: Comm | None = None
    ) -> Model:
        model = super()._get_model(doc, root, parent, comm)
        model.data._custom_theme = custom_bokeh_theme(doc, self._design)
        return model

    def __init__(self, **params):
        explicit = 'value' in params or 'theme' in params
        if 'value' in params:
            if 'theme' in params and params['value'] and not params['theme'] == 'dark':
                raise ValueError(
                    'The ThemeToggle value and theme must match.'
                )
            params['theme'] = 'dark' if params['value'] else 'default'
        elif 'theme' in params:
            params['value'] = params['theme'] == 'dark'
        else:
            params['theme'] = config.theme
            params['value'] = config.theme == 'dark'
        # Only a value or theme passed explicitly sets the theme of the page.
        if explicit:
            params['dark_theme'] = params['value']
        super().__init__(**params)

    @param.depends('value', watch=True)
    def _update_theme(self):
        with param.parameterized.edit_constant(self):
            self.theme = 'dark' if self.value else 'default'
        align_session_theme(self, self.value)


class AppBar(MaterialComponent):
    """
    The `AppBar` component renders a Material UI App Bar (top navigation bar).
    It supports a title, icon, color theming, and can contain arbitrary child
    components (buttons, menus, search fields, etc.) via the `objects` parameter.

    The AppBar is typically placed at the top of an application as a header,
    either standalone or inside a `Page` component's `header` slot.

    :References:

    - https://panel-material-ui.holoviz.org/reference/page/AppBar.html
    - https://mui.com/material-ui/react-app-bar/

    :Example:

    >>> pmui.AppBar(title='My App', icon='menu', color='primary')
    """

    color: t.Literal["default", "inherit", "primary", "secondary", "transparent"] = param.Selector(
        default="primary", objects=["default", "inherit", "primary", "secondary", "transparent"],
        doc="The color of the app bar."
    )  # type: ignore[assignment]

    drawer_toggle = Child()

    enable_color_on_dark = param.Boolean(default=False, doc="""
        If True, the color prop is applied in dark mode too (by default,
        Material Design suppresses app bar color in dark mode).""")

    icon = param.String(default=None, doc="""
        Icon displayed at the start of the app bar. Typically a menu or
        navigation icon.""")

    objects = Children(doc="Components rendered inside the app bar toolbar.")

    position: t.Literal["fixed", "absolute", "sticky", "static", "relative"] = param.Selector(
        default="static", objects=["fixed", "absolute", "sticky", "static", "relative"],
        doc="The CSS position of the app bar."
    )  # type: ignore[assignment]

    title = param.String(default=None, doc="Title text displayed in the app bar.")

    variant: t.Literal["dense", "regular"] = param.Selector(
        default="dense", objects=["dense", "regular"],
        doc="The toolbar variant. 'dense' produces a compact bar."
    )  # type: ignore[assignment]

    _esm_base = "AppBar.jsx"
    _source_transforms = {"objects": None}

    def __init__(self, *objects, **params):
        if objects:
            params['objects'] = list(objects)
        super().__init__(**params)


class BreakpointSwitcher(MaterialComponent):
    """
    The `BreakpointSwitcher` component allows switching between two component implementations
    based on the declared breakpoint or media_query.

    :References:

    - https://panel-material-ui.holoviz.org/reference/page/BreakpointSwitcher.html

    :Example:

    >>> BreakpointSwitcher(breakpoint='sm', small=..., large=...)
    """

    current = param.Parameter(allow_refs=False, readonly=True, doc="""
        The current object.""")

    breakpoint: t.Literal["xs", "sm", "md", "lg", "xl"] = param.Selector(default='md', objects=["xs", "sm", "md", "lg", "xl"], doc="""
        Breakpoint at which switcher toggles between.""")  # type: ignore[assignment]

    media_query = param.String(default=None, doc="""
        Media query to use for the breakpoint (takes precedence over breakpoint).""")

    small = Child(doc="Items rendered in the small breakpoint.")

    large = Child(doc="Items rendered in the large breakpoint.")

    _esm_base = "BreakpointSwitcher.jsx"
    _rename = {"current": None}

    def _handle_msg(self, msg):
        if msg['type'] == 'switch':
            with edit_readonly(self):
                self.current = getattr(self, msg['current'])


__all__ = [
    "AppBar",
    "BreakpointSwitcher",
    "Page",
    "ThemeToggle"
]
