"""
Panel Material UI is a library that provides Material UI components for Panel.

It implements a collection of widgets and components that follow Material Design
principles and guidelines, providing a modern and consistent look and feel.
The library integrates seamlessly with Panel's reactive programming model while
leveraging the robust Material UI React component library.

The base module provides core functionality including:

- ESM transformation utilities for React components
- Theme configuration and management
- Color constants and configuration
- Base component classes
"""
from __future__ import annotations

import hashlib
import inspect
import io
import json
import mimetypes
import os
import pathlib
import re
import textwrap
import typing as t
from collections.abc import Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from functools import partial
from weakref import WeakKeyDictionary

import panel
import panel.io.convert
import param
from bokeh.embed.bundle import extension_dirs
from bokeh.models import ImportedStyleSheet
from bokeh.settings import settings as _settings
from jinja2 import Environment, FileSystemLoader, Template
from markupsafe import Markup
from panel.config import config
from panel.custom import PyComponent, ReactComponent
from panel.io.compile import merge_exports
from panel.io.document import hold
from panel.io.location import Location
from panel.io.resources import EXTENSION_CDN, Resources
from panel.io.state import state
from panel.models import ReactComponent as BkReactComponent
from panel.pane import HTML
from panel.param import Param
from panel.reactive import Syncable
from panel.util import base_version, classproperty
from panel.util.checks import import_available
from panel.viewable import Viewable
from panel.widgets.base import CompositeWidget, WidgetBase

from .__version import __version__  # noqa
from ._shims import (
    SHARED_JS_PATH,
    bundle_exports,
    load_shared_modules,
    rewrite_deep_imports,
)
from ._utils import conffilter, json_dumps
from ._watcher import (
    current_bundle_watcher,
    get_bundle_watcher,
    in_site_packages,
)
from .theme import (
    PANEL_DESIGN_HOOKS,
    THEME_MANAGED_VAR,
    MaterialDesign,
    ThemeConfig,
    resolve_code_theme,
)

try:
    from panel.io.resources import notebook_extension_url
except ImportError:
    def notebook_extension_url(path: str) -> str | None:
        return None

if t.TYPE_CHECKING:
    from bokeh.document import Document
    from bokeh.model import Model
    from pyviz_comms import Comm


def custom_bokeh_theme(doc: Document | None, design) -> dict[str, list[str]]:
    """
    The properties a Bokeh theme set on the document assigns, by model class,
    which the browser-side plot theming leaves alone. The design's own Bokeh
    theme does not count as custom.
    """
    if doc is None or (design is not None and doc.theme is design.theme.bokeh_theme):
        return {}
    return {name: sorted(attrs) for name, attrs in doc.theme._json.get("attrs", {}).items()}


_SYNCED_PARAMS: WeakKeyDictionary[type, tuple[str, ...]] = WeakKeyDictionary()

COLORS = ["default", "primary", "secondary", "error", "info", "success", "warning", "light", "dark", "danger"]

ColorType = t.Literal[
    "default", "primary", "secondary", "error", "info",
    "success", "warning", "light", "dark", "danger"
]

COLOR_ALIASES = {"danger": "error"}
STYLE_ALIASES = {"outline": "outlined"}

BASE_PATH = pathlib.Path(__file__).parent
DIST_PATH = BASE_PATH / 'dist'
IS_RELEASE = __version__ == base_version(__version__)


IS_INSTALLED = in_site_packages(BASE_PATH)

BUNDLE_PATH = DIST_PATH / "panel-material-ui.bundle.js"
CDN_ROOT = os.environ.get(
    "PANEL_MATERIAL_UI_CDN_ROOT",
    "https://cdn.holoviz.org/panel-material-ui/v"
)
CDN_BASE = f"{CDN_ROOT}{base_version(__version__)}"
CDN_DIST = f"{CDN_BASE}/panel-material-ui.bundle.js"
SHARED_MODULES = load_shared_modules()
RE_REACT_IMPORT = re.compile(r'import\s+(\*\s+as\s+)?React\b')

PN_LOADING_MSG_CSS = """
<style>
.pn-loading-msg {
  left: 50%;
  top: 65%;
  z-index: 10000000;
  position: fixed;
  color: white;
  transform: translateX(-50%);
  font-size: min(4vh, 4vw);
  font-family: monospace;
}
</style>"""

# Register CDN and DIST_PATH with panel and bokeh
extension_dirs['panel-material-ui'] = DIST_PATH
EXTENSION_CDN[DIST_PATH] = CDN_BASE

def get_env():
    ''' Get the correct Jinja2 Environment, also for frozen scripts.
    '''
    internal_path = pathlib.Path(__file__).parent /  '_templates'
    return Environment(loader=FileSystemLoader([
        str(internal_path.resolve())
    ]))

_env = get_env()
_env.trim_blocks = True
_env.lstrip_blocks = True
_env.filters['json'] = lambda obj: Markup(json.dumps(obj, cls=json_dumps))
_env.filters['conffilter'] = conffilter
_env.filters['sorted'] = sorted

if PANEL_DESIGN_HOOKS:
    # Panel's base template renders the Material document styles when the
    # design sets the material_ui template variable.
    BASE_TEMPLATE = panel.io.resources.BASE_TEMPLATE
else:
    BASE_TEMPLATE = _env.get_template('base.html')
    # Replace the default convert template and loading spinner
    panel.io.convert.BASE_TEMPLATE = panel.io.resources.BASE_TEMPLATE = BASE_TEMPLATE
    panel.io.convert.loading_resources = lambda template, inline: [PN_LOADING_MSG_CSS]

FONT_WOFF = [
    str(p) for p in DIST_PATH.glob('material-icons-*.woff*')
    if not (
        'material-icons-round' in p.name or
        'material-icons-sharp' in p.name or
        'material-icons-two-tone' in p.name
    )
] + [
    str(p) for p in DIST_PATH.glob('roboto-latin-?00-normal*.woff*')
] + [
    str(p) for p in DIST_PATH.glob('roboto-latin-ext-?00-normal*.woff*')
] + [
    str(p) for p in DIST_PATH.glob('roboto-math-?00-normal*.woff*')
] + [
    str(p) for p in DIST_PATH.glob('roboto-symbols-?00-normal*.woff*')
]

FONT_CSS = [str(DIST_PATH / "material-icons.css")]

mimetypes.add_type("font/woff", ".woff")
mimetypes.add_type("font/woff2", ".woff2")

if not PANEL_DESIGN_HOOKS:
    try:
        panel.io.server.BASE_TEMPLATE = BASE_TEMPLATE
    except AttributeError:
        pass


class ESMTransform:
    """
    ESMTransform allows writing transforms for ReactComponent
    that add additional functionality by wrapping the base
    ESM with a wrapping function.
    """

    _transform: str | None = None

    @classmethod
    def apply(cls, component: type[ReactComponent], esm: str, input_component: str) -> tuple[str, str]:
        name = cls.__name__.replace('Transform', '')
        output = f'{name}{component.__name__}'
        return cls._transform.format(  # type: ignore[union-attr]
            esm=esm,
            input=input_component,
            output=output
        ), output


FONT_CSS_SPECIFIERS = (
    '@fontsource/roboto/400.css',
    '@fontsource/roboto/700.css',
    'material-icons/iconfont/filled.css',
    'material-icons/iconfont/outlined.css',
)

# Bundled into the stylesheet of the bundle of this package, which the
# page loads, so custom components leave them out.
FONT_CSS_IMPORTS = ''.join(f"import '{spec}';\n" for spec in FONT_CSS_SPECIFIERS)


class ThemedTransform(ESMTransform):
    """
    ThemedTransform is a transform that applies a theme to a component.
    It adds a ThemeProvider and CssBaseline to the component; components
    that share a style root share one CssBaseline.
    """

    _transform = """\
import * as React from "react"
""" + FONT_CSS_IMPORTS + """\
import {{ ThemeProvider }} from '@mui/material/styles';
import {{apply_global_css, install_theme_hooks, setup_global_styles as setup_root_styles, ComponentErrorBoundary, StyleRootBaseline}} from "./utils"

{esm}

function {output}Themed(props) {{
  const theme = install_theme_hooks(props)
  const attached = ("attached" in props.view.model.data.properties) ? props.model.get_child("attached") : []
  const theme_managed = document.documentElement.getAttribute("data-theme-managed")
  if (props.view.is_root && theme_managed === "false") {{
    apply_global_css(props.model, props.view, theme)
  }} else if (props.view.is_root && theme_managed == null && props.model.class_name !== "Page") {{
    // Hosts like Jupyter own the document, so the root themes its own output.
    setup_root_styles(props.view, theme, props.view.model.data._custom_theme ?? {{}}, true, true)
  }}
  return (
    <ThemeProvider theme={{theme}}>
      <StyleRootBaseline>
        <{input} {{...props}}/>
        {{attached.length ? <div class="attached">{{attached}}</div> : null}}
      </StyleRootBaseline>
    </ThemeProvider>
  )
}}

function {output}(props) {{
  // The boundary sits outside the theme hooks, so errors raised while
  // building the theme are contained as well.
  return (
    <ComponentErrorBoundary view={{props.view}}>
      <{output}Themed {{...props}}/>
    </ComponentErrorBoundary>
  )
}}
"""


class LoadingTransform(ESMTransform):

    _transform = """\
import CircularProgress from '@mui/material/CircularProgress'
import {{ useTheme as useMuiTheme }} from '@mui/material/styles'

{esm}

function {output}(props) {{
  const [loading] = props.model.useState('loading')
  const loading_inset = props.model.esm_constants.loading_inset || 0
  const theme = useMuiTheme()

  const overlayColor = theme.palette.mode === 'dark'
    ? 'rgba(18, 18, 18, 0.7)'
    : 'rgba(255, 255, 255, 0.5)'

  return (
    <div style={{{{ display: 'contents', position: 'relative' }}}}>
      <{input} {{...props}}/>
      {{loading && (
        <div style={{{{
          position: 'absolute',
          inset: loading_inset,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          backgroundColor: overlayColor,
          zIndex: theme.zIndex.modal - 1
        }}}}>
          <CircularProgress color="primary" sx={{{{p: "8px"}}}} />
        </div>
      )}}
    </div>
  )
}}"""


class HoldHeightTransform(ESMTransform):
    """
    HoldHeightTransform keeps a layout at its current height while the
    views of new children render, so replacing the children does not
    collapse the layout for a few frames.
    """

    _transform = """\
import {{use_hold_height}} from "./utils"

{esm}

function {output}(props) {{
  use_hold_height(props.view)
  return <{input} {{...props}}/>
}}"""


class TooltipTransform(ESMTransform):
    """
    TooltipTransform wraps a Material UI widget with a tooltip that displays a description.

    This transform is used to provide additional context or help to users when they hover over a widget.
    """

    _transform = """\
import Icon from "@mui/material/Icon";
import Tooltip from "@mui/material/Tooltip";
import {{CompactButton, render_icon_text as render_tooltip_icon_text}} from "./utils";

{esm}

// Created once, since a new forwardRef component type on every render would
// remount the wrapped component whenever the tooltip re-renders.
const Wrapped{input} = React.forwardRef({input})

function {output}(props, ref) {{
  const [description] = props.model.useState("description")
  const [description_delay] = props.model.useState("description_delay")
  const compact = "compact_below" in props.view.model.data.properties
    ? props.model.useState("compact_below")[0] : null

  if (compact != null) {{
    return (
      <CompactButton
        {{...props}}
        component={{{input}}}
        below={{compact}}
        description={{description}}
        delay={{description_delay}}
      />
    )
  }}
  return (description ? (
    <Tooltip
      title={{render_tooltip_icon_text(description)}}
      arrow
      enterDelay={{description_delay}}
      enterNextDelay={{description_delay}}
      placement="right"
      slotProps={{{{ popper: {{ container: props.el }} }}}}
    >
      <Wrapped{input} {{...props}}/>
    </Tooltip>) : <{input} {{...props}}/>
  )
}}
"""


def _compiled_ancestor(cls: type) -> type:
    """Returns the closest class in the MRO that is compiled into the bundle."""
    for scls in cls.__mro__:
        if scls.__module__.startswith("panel_material_ui."):
            return scls
    return cls


_ALIGNING: ContextVar[bool] = ContextVar('_ALIGNING', default=False)

# Documents whose theme was switched by a Page, a ThemeToggle or a Python
# change after load. From then on explicit dark_theme values no longer set
# the theme of the page, so re-rendered content follows the user's choice.
_SWITCHED_DOCS: WeakKeyDictionary = WeakKeyDictionary()


@contextmanager
def _aligning():
    token = _ALIGNING.set(True)
    try:
        yield
    finally:
        _ALIGNING.reset(token)


def aligning_session_theme() -> bool:
    return _ALIGNING.get()


def session_theme_switched(doc: Document | None = None) -> bool:
    doc = doc or state.curdoc
    return doc is not None and doc in _SWITCHED_DOCS


def set_session_theme(dark: bool) -> None:
    """
    Sets config.theme for the current session.

    Outside a session, e.g. at import time, in pn.cache or in a thread
    without a current document, the global theme is left alone, so
    components created later in such a session do not pick up the change.
    """
    theme = 'dark' if dark else 'default'
    if state.curdoc is not None and config.theme != theme:
        config.theme = theme


def align_session_theme(owner: MaterialComponent, dark: bool, switch: bool = True) -> None:
    """
    Applies a page wide theme change made on owner to the session.

    The frontend switches every component locally without syncing each of
    them back, so the components rendered alongside the owner are brought
    in line on the Python side in a single batch of events. When a session
    is active only its own document is updated, so components shared
    between sessions do not reach into other sessions.

    Parameters
    ----------
    owner: MaterialComponent
        The component whose dark_theme changed.
    dark: bool
        Whether the page is now dark.
    switch: bool
        Whether this is a switch made after load (by a Page, a ThemeToggle
        or from Python) rather than an explicit initial value.
    """
    set_session_theme(dark)
    docs = {}
    for ref in list(owner._models):
        if ref in state._views:
            _, _, doc, comm = state._views[ref]
            if state.curdoc is None or doc is state.curdoc:
                docs[id(doc)] = (doc, comm)
    if switch:
        for doc, _ in docs.values():
            _SWITCHED_DOCS[doc] = True
        if state.curdoc is not None:
            _SWITCHED_DOCS[state.curdoc] = True
    with _aligning():
        for doc, comm in docs.values():
            roots = [view for view, _, vdoc, _ in list(state._views.values()) if vdoc is doc]
            with hold(doc, comm=comm):
                for root in roots:
                    for c in root.select(MaterialComponent):
                        c.dark_theme = dark


def _align_rendered_explicit(component: MaterialComponent, doc: Document) -> None:
    if not session_theme_switched(doc):
        align_session_theme(component, component.dark_theme, switch=False)


class MaterialComponent(ReactComponent):
    """
    Baseclass for all MaterialComponents which defines the bundle location,
    the JS dependencies and theming support via the ThemedTransform.
    """

    dark_theme = param.Boolean(doc="""
        Whether to use dark theme. If not specified, will default to Panel's
        global theme setting. When rendered in a VSCode, JupyterLab or
        nteract notebook the editor theme takes precedence.""")

    loading = param.Boolean(default=False, doc="""
        If True displays a loading spinner on top of the component.""")

    _dark_theme_explicit = param.Boolean(default=False, doc="""
        Whether dark_theme was passed explicitly, such a component sets the
        theme of the whole page when it is rendered.""")

    _custom_theme = param.Dict(default={}, doc="""
        Properties set by a custom Bokeh document theme, which the browser-side
        plot theming leaves alone; only populated on root models.""")

    theme_config = ThemeConfig(default=None, nested_refs=True, doc="""
        Options to configure the ThemeProvider.
        See https://mui.com/material-ui/customization/theme-overview/ for more information.
        The 'code' key sets the code theme of highlighted code, the name of
        a Panel code theme or Pygments style or a (light, dark) tuple of them.""")

    sx = param.Dict(default=None, doc="""
        A dictionary of CSS styles to apply to the component.
        The keys are the CSS class names and the values are the styles.
        The CSS class names are generated by the component and can be found
        in the component's documentation.""")

    _bundle: t.ClassVar[str | os.PathLike | None] = BUNDLE_PATH
    _constants = {"loading_inset": 0}
    _esm_base: t.ClassVar[str | pathlib.Path | None] = None
    _esm_shared = {
        'utils': BASE_PATH / "utils.js",
        'theme_colors': BASE_PATH / "theme_colors.js",
        'bokeh_theme': BASE_PATH / "bokeh_theme.js",
        'menu': BASE_PATH / "menu.jsx",
        'description': BASE_PATH / 'description.jsx',
        'shared': SHARED_JS_PATH,
    }
    _esm_transforms = [LoadingTransform, ThemedTransform]
    _importmap = {
        "imports": {
            "@mui/icons-material/": "https://esm.sh/@mui/icons-material@9.6.0/",
            "@mui/material/": "https://esm.sh/@mui/material@9.6.0/",
            "@mui/x-date-pickers/": "https://esm.sh/@mui/x-date-pickers@9.18.0",
            "@mui/x-tree-view": "https://esm.sh/@mui/x-tree-view@9.18.0",
            "mui-color-input": "https://esm.sh/mui-color-input@9.0.0",
            "dayjs": "https://esm.sh/dayjs@1.11.5",
            "react-day-picker": "https://esm.sh/react-day-picker@9.7.0",
            "notistack": "https://esm.sh/notistack@3.0.2",
            "material-icons/": "https://esm.sh/material-icons@1.13.14/",
            "@fontsource/roboto/": "https://esm.sh/@fontsource/roboto@5.2.5/"
        }
    }
    _rename: t.ClassVar[Mapping[str, str | None]] = {'loading': 'loading'}
    _source_transforms: t.ClassVar[Mapping[str, str | None]] = {'attached': None}
    _target_transforms: t.ClassVar[Mapping[str, str | None]] = {'attached': None}

    _busy__ignore: t.ClassVar[list[str]] = ["dark_theme"]

    # Owners apply every dark_theme change to the session themselves.
    _session_theme_owner: t.ClassVar[bool] = False

    __abstract = True

    def __init__(self, **params):
        # Once the theme of the session was switched, e.g. by the user
        # with a ThemeToggle, components created later follow it even if
        # they set dark_theme, so re-rendered content does not flip the page.
        explicit_dark_theme = 'dark_theme' in params and not session_theme_switched()
        if explicit_dark_theme:
            params['_dark_theme_explicit'] = True
        else:
            params['dark_theme'] = config.theme == 'dark'
        if 'design' not in params:
            design = config.design
            if isinstance(design, type) and issubclass(design, MaterialDesign):
                params['design'] = design
            else:
                params['design'] = MaterialDesign
        super().__init__(**params)
        # Indexing the instance's param namespace would create a
        # per-instance copy of every parameter passed in.
        cls_params = type(self).param
        for p, value in params.items():
            if p not in cls_params or not cls_params[p].allow_refs:
                continue
            name = 'value'
            if isinstance(value, param.Parameter):
                name = value.name
                value = value.owner
            if (
                isinstance(value, WidgetBase) and
                not isinstance(value, (CompositeWidget, PyComponent)) and
                value._source_transforms.get(name, False) is not None and
                self._target_transforms.get(name, False) is not None
            ):
                value.jslink(self, **{name: p})
        if explicit_dark_theme:
            # The theme is shared by the whole page, so an explicit dark_theme
            # sets the session theme and aligns the descendants, which
            # avoids a light flash while a dark app loads.
            set_session_theme(self.dark_theme)
            with _aligning():
                for c in self.select(MaterialComponent):
                    c.dark_theme = self.dark_theme

    def _param_change(self, *events: param.parameterized.Event) -> None:
        super()._param_change(*events)
        # dark_theme is synced, so the existing watcher on the synced
        # parameters picks up its changes without a watcher per instance.
        if any(event.name == 'dark_theme' for event in events):
            self._update_session_theme()

    def _update_session_theme(self):
        # Changes made in Python apply to the whole page, changes made in
        # the frontend are already shared there.
        if self._session_theme_owner or _ALIGNING.get() or 'dark_theme' in self._param__private.syncing:
            return
        align_session_theme(self, self.dark_theme)

    def _setup_autoreload(self):
        # Skips ReactiveESM._setup_autoreload, which would start a watcher
        # per instance, but keeps Syncable's stylesheet watching.
        Syncable._setup_autoreload(self)
        if IS_INSTALLED or not import_available('watchfiles'):
            # The bundle shipped in an installed distribution never changes,
            # watching it is only useful for a development install.
            return
        elif not (config.autoreload or getattr(self, '_debug', False)):
            return
        # Every component renders from the same bundle, so instead of the
        # per-instance watcher ReactComponent sets up we subscribe to a
        # single shared one.
        get_bundle_watcher(BUNDLE_PATH).subscribe(self)

    def _cleanup(self, root: Model | None = None) -> None:
        super()._cleanup(root)
        watcher = current_bundle_watcher()
        if watcher is not None and not self._models:
            watcher.unsubscribe(self)

    @classproperty  # type: ignore
    def _bundle_path(cls) -> os.PathLike | None:
        # Panel resolves the bundle relative to the module of the class, which
        # fails for classes defined interactively, e.g. in IPython.
        if isinstance(cls._bundle, os.PathLike) and not (config.autoreload and cls._esm):
            return cls._bundle
        return super(MaterialComponent, cls)._bundle_path

    @classmethod
    def _esm_path(cls, compiled=True):
        if compiled != 'compiling':
            return cls._bundle_path
        if hasattr(cls, '__path__'):
            mod_path = cls.__path__
        else:
            mod_path = pathlib.Path(inspect.getfile(cls)).parent
        esm_path = mod_path / cls._esm_base
        return esm_path

    @classproperty  # type: ignore
    def _exports__(cls):
        exports = super()._exports__
        exports.update({
            "./utils": [("apply_global_css","install_theme_hooks","setup_global_styles","ComponentErrorBoundary","StyleRootBaseline",)],
        })
        merge_exports(exports, bundle_exports(SHARED_MODULES))
        return exports

    @classmethod
    def _notebook_endpoint(cls) -> bool:
        """
        Whether notebook output loads the bundle from the Jupyter server
        extension rather than the CDN.
        """
        return not config.autoreload and notebook_extension_url('static/extensions/panel-material-ui/') is not None

    @classmethod
    def _bundle_from_cdn(cls, comm: Comm | None = None) -> bool:
        """
        Whether a document loads the bundle from the CDN rather than from
        the server or the Jupyter server extension.
        """
        if comm is None and not config.autoreload and IS_RELEASE and _settings.resources(default='server') == 'cdn':
            return True
        return bool((comm or state._is_pyodide) and not (config.inline or cls._notebook_endpoint()))

    @classproperty
    def _bundle_css(cls):
        from panel.io.resources import RESOURCE_MODE
        if not config.autoreload and not cls._notebook_endpoint() and ('cdn' in (RESOURCE_MODE, _settings.resources(default='server'))):
            return [CDN_DIST.replace('.js', '.css')]
        esm_path = cls._esm_path(compiled=True)
        css_path = esm_path.with_suffix('.css')
        if css_path.is_file():
            return [str(css_path)] + FONT_CSS
        return []

    @classmethod
    def _render_esm_base(cls):
        esm_base = (pathlib.Path(inspect.getfile(cls)).parent / cls._esm_base).read_text(encoding='utf-8')
        if not cls._esm_transforms:
            return esm_base

        component_name = f'Panel{cls.__name__}'
        esm_base = esm_base.replace('export function render', f'function {component_name}')
        for transform in cls._esm_transforms:
            esm_base, component_name = transform.apply(cls, esm_base, component_name)
        esm_base += f'\nexport default {{ render: {component_name} }}'
        return textwrap.dedent(esm_base)

    @classmethod
    def _render_esm(cls, compiled: bool | t.Literal['compiling'] = True, server: bool = False):
        if cls._esm_base is None:
            return None
        elif compiled == 'compiling':
            return cls._render_esm_base()
        elif not config.autoreload and not cls._notebook_endpoint() and (
            not (config.inline or server) or (IS_RELEASE and _settings.resources(default='server') == 'cdn')
        ):
            return CDN_DIST
        esm = super()._render_esm(compiled=True, server=server)
        if server and not config.autoreload and esm and '?' not in esm and '\n' not in esm:
            esm_hash = hashlib.md5(__version__.encode('utf-8')).hexdigest()
            esm += f'?{esm_hash}'
        return esm

    def get_root(
        self, doc: Document | None = None, comm: Comm | None = None,
        preprocess: bool = True
    ) -> Model:
        root = super().get_root(doc, comm, preprocess)
        if isinstance(root, BkReactComponent):
            root.data._custom_theme = custom_bokeh_theme(doc, self._design)
        return root

    def _get_model(
        self, doc: Document, root: Model | None = None,
        parent: Model | None = None, comm: Comm | None = None
    ) -> Model:
        model = super()._get_model(doc, root, parent, comm)
        if self._dark_theme_explicit and comm is None and doc.session_context:
            # The frontend switches the other components without syncing
            # them back, so bring their Python state in line once rendered.
            doc.add_next_tick_callback(partial(_align_rendered_explicit, self, doc))
        # Ensure model loads ESM and CSS bundles from CDN
        # if requested or if in notebook
        if self._bundle_from_cdn(comm) or model.esm is CDN_DIST:
            model.update(
                bundle='url',
                css_bundle=CDN_DIST.replace('.js', '.css'),
                esm=CDN_DIST,
            )
        elif not config.autoreload and model.css_bundle and '?' not in model.css_bundle:
            esm_hash = hashlib.md5(__version__.encode('utf-8')).hexdigest()
            model.css_bundle = f'{model.css_bundle}?{esm_hash}'
        return model

    def _process_param_change(self, params):
        if 'color' in params:
            color = params['color']
            params['color'] = COLOR_ALIASES.get(color, color)
        if params.get('theme_config'):
            params['theme_config'] = resolve_code_theme(params['theme_config'])
        return super()._process_param_change(params)

    def _set_on_model(self, msg: Mapping[str, t.Any], root: Model, model: Model) -> list[str]:
        if 'loading' in msg and isinstance(model, BkReactComponent):
            model.data.loading = msg.pop('loading')
        return super()._set_on_model(msg, root, model)

    def _get_properties(self, doc: Document | None) -> dict[str, t.Any]:
        props = super()._get_properties(doc)
        props.pop('loading', None)
        props['data'].loading = self.loading
        if props.get('bundle') is not None:
            # The bundle only exports the components defined in this package,
            # so subclasses defined elsewhere render with their compiled ancestor.
            props['class_name'] = _compiled_ancestor(type(self)).__name__
        return props

    @property
    def _synced_params(self) -> list[str]:
        # Queried once per parameter when a model is initialized, so the
        # class level result is cached.
        cls = type(self)
        synced = _SYNCED_PARAMS.get(cls)
        if synced is None:
            _SYNCED_PARAMS[cls] = synced = tuple(p for p in cls.param if p != 'default_layout')
        return list(synced)

    def _update_loading(self, *_) -> None:
        pass

    def controls(self, parameters: list[str] | None = None, jslink: bool = True, **kwargs) -> Viewable:  # type: ignore[override]
        """
        Creates a set of widgets which allow manipulating the parameters
        on this instance. By default all parameters which support
        linking are exposed, but an explicit list of parameters can
        be provided.

        Parameters
        ----------
        parameters: list(str) | None
           An explicit list of parameters to return controls for.
        jslink: bool
           Whether to use jslinks instead of Python based links.
           This does not allow using all types of parameters.
        kwargs: dict
           Additional kwargs to pass to the Param pane(s) used to
           generate the controls widgets.

        Returns
        -------
        A layout of the controls
        """
        from .layout import Paper, Tabs
        from .widgets import LiteralInput

        parameters = parameters or []
        if parameters:
            linkable = parameters
        elif jslink:
            linkable = self._linkable_params
        else:
            linkable = list(self.param)

        if 'margin' not in kwargs:
            kwargs['margin'] = 0

        params = [p for p in linkable if p not in Viewable.param]
        controls = Param(self.param, parameters=params, default_layout=Paper,
                         name='Controls', **kwargs)
        layout_params = [p for p in linkable if p in Viewable.param]
        if 'name' not in layout_params and self._property_mapping.get('name', False) is not None and not parameters:
            layout_params.insert(0, 'name')
        style = Param(self.param, parameters=layout_params, default_layout=Paper,
                      name='Layout', **kwargs)
        if jslink:
            for p in params:
                widget = controls._widgets[p]
                if (self._source_transforms.get(p, False) is not None and
                    self._property_mapping.get(p, False) is not None):
                    widget.jslink(self, value=p, bidirectional=True)
                if isinstance(widget, LiteralInput):
                    widget.serializer = 'json'
            for p in layout_params:
                widget = style._widgets[p]
                if (self._source_transforms.get(p, False) is not None and
                    self._property_mapping.get(p, False) is not None):
                    widget.jslink(self, value=p, bidirectional=p != 'loading')
                if isinstance(widget, LiteralInput):
                    widget.serializer = 'json'

        if params and layout_params:
            return Tabs(controls.layout[0], style.layout[0])
        elif params:
            return controls.layout[0]
        return style.layout[0]

    def save(  # type: ignore[override]
        self,
        filename: str | os.PathLike | t.IO[t.Any],
        title: str | None = None,
        resources: Resources | None = None,
        template: str | Template | None = None,
        template_variables: dict[str, t.Any] | None = None,
        **kwargs
    ) -> None:
        from .template import ThemeToggle
        if template is None:
            template = BASE_TEMPLATE
        if not template_variables:
            template_variables = {}
        if any(isinstance(c, ThemeToggle) for c in self.select()):
            template_variables[THEME_MANAGED_VAR] = True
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
        location: bool | Location | None = True
    ) -> Document:
        from .template import ThemeToggle
        doc = super().server_doc(doc, title, location)  # type: ignore[arg-type]
        doc.title = title or 'Panel Application'
        doc.template = BASE_TEMPLATE
        if any(isinstance(c, ThemeToggle) for c in self.select()):
            doc.template_variables[THEME_MANAGED_VAR] = True
        return doc

    def preview(self, width: int | None = 800, height: int | None = 600, border: str="1px solid #ccc", **kwargs):
        """
        Render the component as a standalone page inside an iframe.

        Useful for previewing output that depends on owning the whole
        document, e.g. a Page with a custom template, or components
        positioned or sized relative to the browser window.

        Parameters
        ----------
        width: int
            The width of the iframe.
        height: int
            The height of the iframe.
        border: str
            The border of the iframe.
        kwargs: dict
            Additional keyword arguments to pass to the HTML pane.

        Returns
        -------
        HTML
            An HTML pane containing the rendered page.
        """
        export = io.StringIO()
        self.save(export)
        export.seek(0)
        html_content = export.read()
        escaped_html = html_content.replace('&', '&amp;').replace('"', '&quot;')
        if sm := kwargs.get('sizing_mode'):
            if 'width' in sm or 'both' in sm:
                width = None
            if 'height' in sm or 'both' in sm:
                height = None
        return HTML(
            f"""
        <iframe srcdoc="{escaped_html}" width="100%" height="100%" style="border:{border};"></iframe>
        """, width=width, height=height, **kwargs)

    def api(self, jslink: bool=False, sizing_mode="stretch_width", **kwargs)->Viewable:
        """Returns an interactive component for exploring the API of the widget.

        Parameters
        ----------
        jslink: bool
            Whether to use jslinks instead of Python based links.
            This does not allow using all types of parameters.
        sizing_mode: str
            Sizing mode for the component.
        kwargs: dict
            Additional arguments to pass to the component.

        Example:
        --------
        >>> pmui.Button(name="Open").api()
        """
        import panel as pn

        import panel_material_ui as pmui
        return pmui.Tabs(
            pn.pane.HTML(self.param, name="Parameter Table", sizing_mode="stretch_width"),
            pmui.Row(self.controls(jslink=jslink), self, name="Parameter Editor", sizing_mode="stretch_width"),
            sizing_mode=sizing_mode, **kwargs
        )


class MaterialUIComponent(MaterialComponent):
    """
    MaterialUIComponent provides an interface for users to build custom
    Material UI components using Panel.

    The MaterialUIComponent is a subclass of MaterialComponent and uses the
    Material UI shims to provide a React interface to the Material UI library.

    :References:

    - https://panel-material-ui.holoviz.org/custom.html
    """

    _bundle = None

    _esm_shared = {}

    # Resolved through the import map to the shims of the bundle, so that
    # `panel compile` leaves them out of the bundle of a subclass. Panel
    # applies them to the whole bundle, so subclasses set their own
    # _bundle rather than share one with components bundling React.
    _esm_externals = [
        "panel-material-ui", "panel-material-ui/mui", *SHARED_MODULES,
        "material-icons/", "@fontsource/roboto/"
    ]

    _importmap = {}

    __abstract = True

    @classproperty  # type: ignore
    def _bundle_path(cls) -> os.PathLike | None:
        # Renders from its source unless it was compiled, and with autoreload
        # always from its source so that edits show up.
        if config.autoreload:
            return None
        bundle = cls._bundle
        if isinstance(bundle, str) and bundle.endswith('.js'):
            owner = next(c for c in cls.__mro__ if '_bundle' in vars(c))
            bundle = owner._module_path / bundle
        if isinstance(bundle, os.PathLike):
            return bundle if os.path.isfile(bundle) else None
        return super(MaterialComponent, cls)._bundle_path

    @classproperty  # type: ignore
    def _exports__(cls):
        # The render module of a compiled component takes React from its
        # bundle, which imports it from the shims rather than bundling it.
        return {
            "react": ["React"],
            "react-dom/client": [("createRoot",)],
            "@emotion/cache": ["createCache"],
            "@emotion/react": [("CacheProvider",)],
        }

    @classmethod
    def _process_importmap(cls, bundle_url: str | None = None):
        """
        The import map resolving React, Material UI and the bundle to the
        bundle the other components of the page load.

        Parameters
        ----------
        bundle_url: str | None
            The URL of the bundle, defaults to the CDN. The shims are
            loaded from next to it.
        """
        bundle_url = bundle_url or CDN_DIST
        base = bundle_url.split('?')[0].rsplit('/', 1)[0]
        importmap = dict(cls._importmap)
        importmap['imports'] = imports = dict(importmap.get('imports', {}))
        imports.update({
            "panel-material-ui": bundle_url,
            "panel-material-ui/mui": f"{base}/material-ui-shim.js",
            "material-icons/": "https://esm.sh/material-icons@1.13.14/",
            "@fontsource/roboto/": "https://esm.sh/@fontsource/roboto@5.2.5/",
        })
        # Bundles compiled by earlier releases import the font stylesheets,
        # which the page already loads from the bundle of this package.
        imports.update({spec: f"{base}/font-css.js" for spec in FONT_CSS_SPECIFIERS})
        imports.update({module: f"{base}/{entry['file']}" for module, entry in SHARED_MODULES.items()})
        return importmap

    @classmethod
    def _shared_bundle_url(cls, doc: Document | None, comm: Comm | None) -> str:
        """
        The URL the components of this package load the bundle from in a
        document. The shims import the bundle from the same URL, since a
        second copy would bring its own React, Material UI and dark mode
        state, which hooks, theming and the theme toggle do not share.
        """
        if MaterialComponent._bundle_from_cdn(comm):
            return CDN_DIST
        notebook = MaterialComponent._notebook_endpoint()
        is_session = bool(doc and doc.session_context and doc.session_context.server_context)
        if not is_session and (comm is None or not notebook):
            # The bundle is inlined, which an import map cannot refer to.
            return CDN_DIST
        if config.autoreload:
            modified = BUNDLE_PATH.stat().st_mtime if BUNDLE_PATH.is_file() else 0
            query = hashlib.sha256(str(modified).encode('utf-8')).hexdigest()
        else:
            query = hashlib.md5(__version__.encode('utf-8')).hexdigest()
        url = f"{MaterialComponent._component_resource_path(BUNDLE_PATH, True)}?{query}"
        if not is_session:
            return notebook_extension_url(url) or CDN_DIST
        return ('' if state.rel_path else './') + url

    @classmethod
    def _shared_css_url(cls, doc: Document | None, comm: Comm | None) -> str:
        """The URL of the stylesheet of the bundle the page loads."""
        path, _, query = cls._shared_bundle_url(doc, comm).removeprefix('./').partition('?')
        return path.removesuffix('.js') + '.css' + (f'?{query}' if query else '')

    @classmethod
    def _render_esm(cls, compiled: bool | t.Literal['compiling'] = True, server: bool = False):
        if compiled == 'compiling':
            esm = cls._render_esm_base()
            if not RE_REACT_IMPORT.search(esm):
                # Sources may refer to React without importing it, as the
                # browser adds the import when it compiles them.
                esm = f'import * as React from "react"\n{esm}'
            return esm
        elif compiled and cls._bundle_path is not None:
            return ReactComponent._render_esm.__func__(cls, compiled=True, server=server)
        return cls._render_esm_base()

    def _get_model(
        self, doc: Document, root: Model | None = None,
        parent: Model | None = None, comm: Comm | None = None
    ) -> Model:
        model = ReactComponent._get_model(self, doc, root, parent, comm)
        # Needs the import map that Panel omits for compiled bundles, since
        # these import React and Material UI from the bundle of the page.
        model.importmap = self._process_importmap(self._shared_bundle_url(doc, comm))
        model.stylesheets = self._with_bundle_css(model.stylesheets, doc, comm)
        return model

    def _with_bundle_css(self, stylesheets: list, doc: Document | None, comm: Comm | None) -> list:
        # The stylesheet of the bundle, e.g. the Material Icons font, which
        # Panel only adds for a compiled bundle of the class itself. It is
        # added as a stylesheet since Panel inlines the css_bundle of a
        # component rendered from its source.
        return [*stylesheets, ImportedStyleSheet(url=self._shared_css_url(doc, comm))]

    def _update_model(
        self, events: dict[str, param.parameterized.Event], msg: dict[str, t.Any],
        root: Model, model: Model, doc: Document, comm: Comm | None
    ) -> None:
        if 'stylesheets' in msg:
            msg['stylesheets'] = self._with_bundle_css(msg['stylesheets'], doc, comm)
        super()._update_model(events, msg, root, model, doc, comm)

    def _get_properties(self, doc: Document | None) -> dict[str, t.Any]:
        props = super()._get_properties(doc)
        # Keeps its own name rather than the one of the ancestor it would be
        # looked up by in the bundle of this package.
        props['class_name'] = type(self).__name__
        if self._bundle_path is None:
            props['bundle'] = None
        return props

    @classmethod
    def _render_esm_base(cls):
        esm = str(cls._esm_base or cls._esm)
        if not esm.endswith(('.js', '.jsx', '.ts', '.tsx')):
            esm_base = esm
        else:
            esm_base = (pathlib.Path(inspect.getfile(cls)).parent / esm).read_text(encoding='utf-8')
        if cls._esm_transforms:
            component_name = f'Panel{cls.__name__}'
            esm_base = esm_base.replace('export function render', f'function {component_name}')
            for transform in cls._esm_transforms:
                esm_base, component_name = transform.apply(cls, esm_base, component_name)
            esm_base += f'\nexport default {{ render: {component_name} }}'
        esm_base = esm_base.replace(
            'import {apply_global_css, install_theme_hooks, setup_global_styles as setup_root_styles, '
            'ComponentErrorBoundary, StyleRootBaseline} from "./utils"',
            'import pnmui from "panel-material-ui"; const install_theme_hooks = pnmui.install_theme_hooks; '
            'const apply_global_css = pnmui.apply_global_css; const setup_root_styles = pnmui.setup_global_styles; '
            'const ComponentErrorBoundary = pnmui.ComponentErrorBoundary; const StyleRootBaseline = pnmui.StyleRootBaseline;'
        ).replace(
            'import * as React from "react"', ''
        ).replace(FONT_CSS_IMPORTS, '')
        esm_base = rewrite_deep_imports(esm_base, SHARED_MODULES, cls._importmap.get('imports', {}))
        return textwrap.dedent(esm_base)


__all__ = ['MaterialUIComponent']
