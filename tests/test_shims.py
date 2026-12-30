import pytest

from panel_material_ui._shims import (
    DIST_PATH,
    SHARED_JS_PATH,
    load_shared_modules,
    render_shared_js,
    render_shim,
    rewrite_deep_imports,
    scan_partial_imports,
)
from panel_material_ui.base import FONT_CSS_SPECIFIERS, MaterialUIComponent
from panel_material_ui.widgets import Button

MODULES = load_shared_modules()


def test_partial_modules_list_what_the_sources_import():
    scanned = scan_partial_imports(MODULES)

    for module, imports in scanned.items():
        listed = MODULES[module]['imports']
        assert {name: listed.get(name) for name in imports} == imports, (
            f'{module} is out of date, run scripts/generate_shims.py'
        )


@pytest.mark.parametrize('module', list(MODULES))
def test_shim_is_generated_from_the_list(module):
    entry = MODULES[module]

    assert (DIST_PATH / entry['file']).read_text(encoding='utf-8') == render_shim(module, entry)


def test_shared_js_is_generated_from_the_list():
    assert SHARED_JS_PATH.read_text(encoding='utf-8') == render_shared_js(MODULES)


def test_import_map_externals_and_bundle_exports_agree():
    imports = MaterialUIComponent._process_importmap()['imports']
    exports = Button._exports__
    bundle_keys = {
        spec.lstrip('*') for specs in exports.values() for spec in specs if isinstance(spec, str)
    } | {name for specs in exports.values() for spec in specs if isinstance(spec, tuple) for name in spec}

    assert set(imports) - set(FONT_CSS_SPECIFIERS) == set(MaterialUIComponent._esm_externals)
    for module, entry in MODULES.items():
        assert imports[module].endswith(f'/{entry["file"]}')
        assert entry['export'] in bundle_keys


def test_full_modules_list_their_names():
    for module, entry in MODULES.items():
        if 'imports' not in entry and module not in ('@emotion/cache', 'dayjs'):
            assert entry['names'], module


@pytest.mark.parametrize('source, expected', [
    ('import Button from "@mui/material/Button"', 'import {Button} from "@mui/material"'),
    ('import MyButton from "@mui/material/Button"', 'import {Button as MyButton} from "@mui/material"'),
    ('import {Button, Chip as C} from "@mui/material"', 'import {Button, Chip as C} from "@mui/material"'),
    ('import AddIcon from "@mui/icons-material/Add"', 'import {Add as AddIcon} from "@mui/icons-material"'),
    ('import {DatePicker} from "@mui/x-date-pickers/DatePicker"', 'import {DatePicker} from "@mui/x-date-pickers"'),
    ('import {useTheme} from "@mui/material/styles"', 'import {useTheme} from "@mui/material/styles"'),
    ('import confetti from "confetti"', 'import confetti from "confetti"'),
    ('import FavoriteIcon from "@mui/icons-material/Favorite"', 'import FavoriteIcon from "@mui/icons-material/Favorite"'),
])
def test_rewrite_deep_imports(source, expected):
    assert rewrite_deep_imports(source, MODULES) == expected


def test_rewrite_deep_imports_leaves_mapped_specifiers_alone():
    source = 'import AddIcon from "@mui/icons-material/Add"'

    assert rewrite_deep_imports(source, MODULES, {'@mui/icons-material/Add': 'https://esm.sh/x'}) == source
