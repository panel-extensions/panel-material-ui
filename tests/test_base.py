import pathlib
import shutil
import sys
import tempfile

import pytest
from panel.config import config
from panel.theme.base import Design

from panel_material_ui.base import FONT_CSS_SPECIFIERS, MaterialUIComponent
from panel_material_ui.theme import MaterialDesign
from panel_material_ui.widgets import Button


class _TestComponentESMBase(MaterialUIComponent):
    _esm_base = (
        "export function render() { return null }"
    )



class _TestComponentESM(MaterialUIComponent):
    _esm = (
        "export function render() { return null }"
    )


class _OtherMaterialDesign(MaterialDesign):
    """A Material-family design distinct from the base MaterialDesign, e.g.
    panel.ui's own MaterialUIDesign subclass."""


class _UnrelatedDesign(Design):
    """A design unrelated to the Material family, e.g. a classic design
    like panel.theme.Native or panel.theme.Default."""


@pytest.fixture
def reset_config_design():
    original = config.design
    try:
        yield
    finally:
        config.design = original


def test_render_esm_base_patches_utils_import():
    esm_base = _TestComponentESM._render_esm_base()
    assert (
        "const install_theme_hooks = pnmui.install_theme_hooks; "
        "const apply_global_css = pnmui.apply_global_css; "
        "const setup_root_styles = pnmui.setup_global_styles;"
    ) in esm_base


def test_render_esm_patches_utils_import():
    esm_base = _TestComponentESMBase._render_esm_base()
    assert (
        "const install_theme_hooks = pnmui.install_theme_hooks; "
        "const apply_global_css = pnmui.apply_global_css; "
        "const setup_root_styles = pnmui.setup_global_styles;"
    ) in esm_base


def test_design_defaults_to_material_design_when_config_design_unset(reset_config_design):
    config.design = None
    component = _TestComponentESM()
    assert component.design is MaterialDesign


def test_design_respects_config_design_material_subclass(reset_config_design):
    # e.g. panel.ui setting config.design = panel.ui.theme.MaterialUIDesign
    # should be honored instead of the hardcoded base MaterialDesign.
    config.design = _OtherMaterialDesign
    component = _TestComponentESM()
    assert component.design is _OtherMaterialDesign


def test_design_ignores_unrelated_config_design(reset_config_design):
    # An unrelated classic design (e.g. panel.theme.Native) must never be
    # forced onto a panel-material-ui component; it should fall back to the
    # hardcoded base MaterialDesign exactly as before this behavior existed.
    config.design = _UnrelatedDesign
    component = _TestComponentESM()
    assert component.design is MaterialDesign


def test_design_explicit_kwarg_always_wins(reset_config_design):
    config.design = _OtherMaterialDesign
    component = _TestComponentESM(design=MaterialDesign)
    assert component.design is MaterialDesign


class _ExternalButton(Button):
    """A subclass defined outside panel_material_ui, which the bundle does not export."""


def test_external_subclass_renders_with_compiled_ancestor(document):
    button = _ExternalButton(label='External')
    assert button._get_properties(document)['class_name'] == 'Button'


def test_interactive_subclass_resolves_bundle(document):
    # Classes defined in IPython have no module file to resolve the bundle from.
    cls = type('InteractiveButton', (Button,), {'__module__': 'interactive_session'})
    props = cls(label='Interactive')._get_properties(document)
    assert props['bundle'] is not None
    assert props['class_name'] == 'Button'


def test_material_ui_component_keeps_its_class_name(document):
    props = _TestComponentESM()._get_properties(document)
    assert props['bundle'] is None
    assert props['class_name'] == '_TestComponentESM'


def test_design_wraps_classic_root_in_notebook(document, comm):
    import panel as pn
    from panel.io.state import state

    from panel_material_ui.layout import MaterialWrapper

    md = pn.pane.Markdown("Hello")
    md._design = MaterialDesign()
    root = md.get_root(document, comm=comm)

    wrapper = state._views[root.ref['id']][0]
    assert isinstance(wrapper, MaterialWrapper)
    assert wrapper.objects == [md]
    assert root.data.objects[0] is md._models[root.ref['id']][0]


def test_design_does_not_wrap_material_root_in_notebook(document, comm):
    from panel.io.state import state

    button = Button(label="Click")
    root = button.get_root(document, comm=comm)

    assert state._views[root.ref['id']][0] is button


def test_design_does_not_wrap_classic_root_when_served(server_document):
    import panel as pn

    md = pn.pane.Markdown("Hello")
    md._design = MaterialDesign()

    assert md._design._wrapper(md) is md


def test_material_ui_component_keeps_importmap_in_server_session(server_document):
    model = _TestComponentESM().get_root(server_document)

    assert model.bundle is None
    assert model.importmap['imports']['react'].endswith('react-shim.js')


def test_material_ui_component_imports_the_bundle_the_page_loads(server_document):
    button = Button().get_root(server_document)
    model = _TestComponentESM().get_root(server_document)

    imports = model.importmap['imports']
    assert imports['panel-material-ui'] == button.esm
    base = button.esm.split('?')[0].rsplit('/', 1)[0]
    assert imports['react'] == f'{base}/react-shim.js'
    assert imports['@mui/material'] == f'{base}/material-ui-shim.js'


def _stylesheet_urls(model):
    return [getattr(sts, 'url', None) for sts in model.stylesheets]


def test_material_ui_component_loads_the_stylesheet_the_page_loads(server_document):
    button = Button().get_root(server_document)
    model = _TestComponentESM().get_root(server_document)

    assert button.css_bundle in _stylesheet_urls(model)


def test_material_ui_component_keeps_the_stylesheet_when_its_stylesheets_change(server_document):
    component = _TestComponentESM()
    model = component.get_root(server_document)
    css = component._shared_css_url(server_document, None)

    component.stylesheets = [':host { color: red; }']

    assert _stylesheet_urls(model).count(css) == 1


def test_material_ui_component_loads_the_bundle_from_the_cdn(monkeypatch):
    base = sys.modules[MaterialUIComponent.__module__]

    monkeypatch.setattr(base, 'IS_RELEASE', True)
    monkeypatch.setattr(base._settings, 'resources', lambda default=None: 'cdn')

    assert MaterialUIComponent._shared_bundle_url(None, None) == base.CDN_DIST
    assert MaterialUIComponent._shared_css_url(None, None) == base.CDN_DIST.replace('.js', '.css')


def test_material_ui_component_imports_the_bundle_from_the_jupyter_endpoint(document, comm, monkeypatch):
    import panel.custom

    base = sys.modules[MaterialUIComponent.__module__]

    def endpoint(path):
        return f'https://jupyter.example.org/panel-preview/{path}' if path.startswith('static/extensions/') else None

    monkeypatch.setattr(base, 'notebook_extension_url', endpoint)
    monkeypatch.setattr(panel.custom, 'notebook_extension_url', endpoint)

    button = Button().get_root(document, comm)
    model = _TestComponentESM().get_root(document, comm)

    assert button.esm.startswith('https://jupyter.example.org/')
    assert model.importmap['imports']['panel-material-ui'] == button.esm
    assert button.css_bundle in _stylesheet_urls(model)


def test_material_ui_component_imports_the_bundle_the_page_loads_with_autoreload(server_document):
    with config.set(autoreload=True):
        button = Button().get_root(server_document)
        model = _TestComponentESM().get_root(server_document)

    assert '?' in button.esm
    assert model.importmap['imports']['panel-material-ui'] == button.esm


def test_material_ui_component_renders_its_source_until_a_relative_bundle_is_compiled(server_document):
    class Uncompiled(MaterialUIComponent):
        _bundle = 'uncompiled.bundle.js'
        _esm = "export function render() { return null }"

    model = Uncompiled().get_root(server_document)

    assert model.bundle is None
    assert 'return null' in model.esm


def test_material_ui_component_keeps_imports_of_its_own_import_map():
    class IconComponent(MaterialUIComponent):
        _esm = (
            'import FavoriteIcon from "@mui/icons-material/Favorite"\n'
            'import AddIcon from "@mui/icons-material/Add"\n'
            'export function render() { return <FavoriteIcon/> }'
        )
        _importmap = {"imports": {"@mui/icons-material/Favorite": "https://esm.sh/@mui/icons-material/Favorite"}}

    esm = IconComponent._render_esm_base()
    imports = IconComponent._process_importmap()['imports']

    assert 'import FavoriteIcon from "@mui/icons-material/Favorite"' in esm
    assert 'import {Add as AddIcon} from "@mui/icons-material"' in esm
    assert imports['@mui/icons-material/Favorite'] == "https://esm.sh/@mui/icons-material/Favorite"


def test_material_ui_component_shims_load_next_to_the_bundle():
    imports = MaterialUIComponent._process_importmap('https://cdn.example.org/v1/panel-material-ui.bundle.js')['imports']

    assert imports['panel-material-ui'] == 'https://cdn.example.org/v1/panel-material-ui.bundle.js'
    assert imports['react-dom'] == 'https://cdn.example.org/v1/react-dom-shim.js'
    assert imports['@mui/material/styles'] == 'https://cdn.example.org/v1/material-ui-styles-shim.js'


def test_material_ui_component_shims_import_the_bundle_through_the_import_map():
    from panel_material_ui.base import DIST_PATH

    shims = sorted(DIST_PATH.glob('*-shim.js'))
    assert shims
    for shim in shims:
        assert 'from "panel-material-ui"' in shim.read_text(encoding='utf-8'), shim.name


def test_material_ui_component_react_shim_exports_the_hooks_panel_uses():
    from panel_material_ui.base import DIST_PATH

    shim = (DIST_PATH / 'react-shim.js').read_text(encoding='utf-8')
    for name in ('useSyncExternalStore', 'useLayoutEffect', 'useId', 'PureComponent'):
        assert f'  {name},' in shim


def test_material_ui_component_externals_cover_the_shims():
    imports = MaterialUIComponent._process_importmap()['imports']

    # The font stylesheets are covered by the material-icons/ and
    # @fontsource/roboto/ externals.
    assert set(imports) - set(FONT_CSS_SPECIFIERS) == set(MaterialUIComponent._esm_externals)


def test_material_ui_component_source_does_not_import_fonts():
    esm = _TestComponentESM._render_esm_base()

    assert 'esm.sh' not in esm
    for spec in FONT_CSS_SPECIFIERS:
        assert spec not in esm
        assert spec not in _TestComponentESM._render_esm('compiling')


def test_material_component_bundle_keeps_the_font_imports():
    esm = Button._render_esm('compiling')

    for spec in FONT_CSS_SPECIFIERS:
        assert f"import '{spec}';" in esm


@pytest.mark.parametrize('spec', FONT_CSS_SPECIFIERS)
def test_material_ui_component_resolves_font_imports_next_to_the_bundle(spec):
    imports = MaterialUIComponent._process_importmap('https://cdn.example.org/v1/panel-material-ui.bundle.js')['imports']

    assert imports[spec] == 'https://cdn.example.org/v1/font-css.js'


def test_material_ui_component_font_imports_module_is_shipped():
    from panel_material_ui.base import DIST_PATH

    assert (DIST_PATH / 'font-css.js').is_file()


def test_material_ui_component_compiles_without_react_and_material_ui():
    esm = _TestComponentESM._render_esm('compiling')

    assert esm.startswith('import * as React from "react"')
    assert set(_TestComponentESM._exports__) == {'react', 'react-dom/client', '@emotion/cache', '@emotion/react'}
    assert _TestComponentESM._esm_shared == {}


def test_material_ui_component_without_bundle_renders_its_source(server_document):
    model = _TestComponentESM().get_root(server_document)

    assert model.bundle is None
    assert 'return null' in model.esm


def test_material_ui_component_loads_its_compiled_bundle(server_document):
    # Served relative to the module, which on Windows may sit on another
    # drive than the temporary directory.
    build = pathlib.Path(tempfile.mkdtemp(dir=pathlib.Path(__file__).parent))
    bundle = build / 'Compiled.bundle.js'
    bundle.write_text('export default {}', encoding='utf-8')

    class Compiled(MaterialUIComponent):
        _bundle = bundle
        _esm = "export function render() { return null }"

    try:
        model = Compiled().get_root(server_document)
    finally:
        shutil.rmtree(build, ignore_errors=True)

    assert model.bundle == 'url'
    assert model.class_name == 'Compiled'
    assert model.importmap['imports']['react'].endswith('react-shim.js')


def test_material_ui_component_renders_its_source_with_autoreload(server_document, tmp_path):
    bundle = tmp_path / 'Compiled.bundle.js'
    bundle.write_text('export default {}', encoding='utf-8')

    class Compiled(MaterialUIComponent):
        _bundle = bundle
        _esm = "export function render() { return null }"

    with config.set(autoreload=True):
        model = Compiled().get_root(server_document)

    assert model.bundle is None
    assert 'return null' in model.esm


def test_render_esm_from_file(tmp_path, monkeypatch):
    (tmp_path / 'component.jsx').write_text('export function render() { return null }')
    monkeypatch.setattr('inspect.getfile', lambda cls: str(tmp_path / 'module.py'))

    class FileESM(MaterialUIComponent):
        _esm = 'component.jsx'

    assert 'return null' in FileESM._render_esm_base()


# Windows defaults to a legacy code page, which garbled non-ASCII text in the bundle
def test_render_esm_from_file_reads_utf8(tmp_path, monkeypatch):
    (tmp_path / 'component.jsx').write_text(
        'export function render() { return "Select…" }', encoding='utf-8'
    )
    monkeypatch.setattr('inspect.getfile', lambda cls: str(tmp_path / 'module.py'))

    class FileESM(MaterialUIComponent):
        _esm = 'component.jsx'

    assert '"Select…"' in FileESM._render_esm_base()


def test_render_esm_base_reads_utf8():
    from panel_material_ui.layout import Tabs

    assert '✕' in Tabs._render_esm_base()


def test_init_does_not_instantiate_passed_parameters():
    from panel_material_ui.widgets import TextInput
    widget = TextInput(label='a', placeholder='b', disabled=True)
    assert not {'label', 'placeholder', 'disabled'} & set(widget._param__private.params)


def test_edit_readonly_params_only_unlocks_named_parameters():
    import param

    from panel_material_ui._utils import edit_readonly_params

    class Locked(param.Parameterized):
        a = param.Integer(default=0, readonly=True)
        b = param.Integer(default=0, constant=True)

    obj = Locked()
    with edit_readonly_params(obj, 'a'):
        obj.a = 1
        with pytest.raises(TypeError):
            obj.b = 1
    assert obj.a == 1
    assert Locked.param.a.readonly
    with pytest.raises(TypeError):
        obj.a = 2


def test_text_input_value_input_stays_readonly_after_sync():
    from panel_material_ui.widgets import TextInput
    widget = TextInput()
    widget.value = 'x'
    assert widget.value_input == 'x'
    with pytest.raises(TypeError):
        widget.value_input = 'y'


def test_edit_readonly_params_restores_on_error():
    import param

    from panel_material_ui._utils import edit_readonly_params

    class Locked(param.Parameterized):
        a = param.Integer(default=0, readonly=True)

    obj = Locked()
    with pytest.raises(ValueError):
        with edit_readonly_params(obj, 'a'):
            raise ValueError
    assert Locked.param.a.readonly
