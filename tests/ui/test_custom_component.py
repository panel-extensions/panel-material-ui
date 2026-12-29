import os
import pathlib
import re
import shutil
import subprocess
from urllib.parse import urlparse

import pytest

pytest.importorskip('playwright')

import panel as pn
import param
from packaging.version import Version
from panel.io.compile import generate_index
from panel.tests.util import serve_component, wait_until
from playwright.sync_api import expect

from panel_material_ui._shims import load_shared_modules, shim_names
from panel_material_ui.base import FONT_CSS_IMPORTS, MaterialUIComponent
from panel_material_ui.template import Page

pytestmark = pytest.mark.ui

THEMED_CARD = """
import {useState} from "react"
import {Button, Chip, Icon} from "@mui/material"
import {useTheme} from "@mui/material/styles"
import AddIcon from "@mui/icons-material/Add"
import {DatePicker} from "@mui/x-date-pickers/DatePicker"
import {LocalizationProvider} from "@mui/x-date-pickers/LocalizationProvider"
import {AdapterDayjs} from "@mui/x-date-pickers/AdapterDayjs"
import dayjs from "dayjs"

export function render({model}) {
  const [clicks, setClicks] = model.useState("clicks")
  const [local, setLocal] = useState(0)
  const theme = useTheme()
  return (
    <div>
      <Button variant="contained" startIcon={<AddIcon className="add-icon"/>} onClick={() => { setClicks(clicks + 1); setLocal(local + 1) }}>
        {`clicks ${clicks}, local ${local}`}
      </Button>
      <Icon className="font-icon">favorite</Icon>
      <Chip color="primary" label={`mode ${theme.palette.mode} ${theme.palette.primary.main}`}/>
      <LocalizationProvider dateAdapter={AdapterDayjs}>
        <DatePicker label="Day" defaultValue={dayjs("2026-12-06")}/>
      </LocalizationProvider>
    </div>
  )
}
"""


class SourceCard(MaterialUIComponent):

    clicks = param.Integer(default=0)

    _esm = THEMED_CARD


class CompiledCard(MaterialUIComponent):

    clicks = param.Integer(default=0)

    _esm = THEMED_CARD


def _compile(cls, source, build):
    if shutil.which('esbuild') is None:
        pytest.skip('esbuild is not available')
    build.mkdir(exist_ok=True)
    name = cls.__name__
    out = build / f'{name}.bundle.js'
    (build / f'{name}.jsx').write_text(source, encoding='utf-8')
    index = generate_index(f'import {name} from "./{name}"\n', [name], cls._exports__)
    (build / 'index.js').write_text(index, encoding='utf-8')
    externals = [
        f'--external:{e}*' if e.endswith('/') else f'--external:{e}'
        for e in cls._esm_externals
    ]
    subprocess.run(
        ['esbuild', 'index.js', '--bundle', '--format=esm', '--loader:.js=jsx', f'--outfile={out.name}', *externals],
        cwd=build, check=True, capture_output=True,
    )
    return out


def _build_dir(suffix=''):
    worker = os.environ.get('PYTEST_XDIST_WORKER', 'main')
    return pathlib.Path(__file__).parent / f'_build_{worker}{suffix}'


@pytest.fixture(scope='module')
def compiled_card():
    build = _build_dir()
    CompiledCard._bundle = out = _compile(CompiledCard, CompiledCard._render_esm('compiling'), build)
    try:
        yield out
    finally:
        CompiledCard._bundle = None
        shutil.rmtree(build, ignore_errors=True)


@pytest.fixture(autouse=True)
def reset_theme():
    try:
        yield
    finally:
        pn.config.theme = 'default'


def test_compiled_custom_component_bundles_no_react_or_material_ui(compiled_card):
    bundle = compiled_card.read_text(encoding='utf-8')

    assert len(bundle) < 20_000
    for internal in ('useSyncExternalStore', 'MuiPickersDay', 'isDayjs'):
        assert internal not in bundle
    assert 'from "react"' in bundle


@pytest.mark.parametrize('compiled', [False, True], ids=['source', 'compiled'])
def test_custom_component_shares_react_and_theme_with_the_page(page, compiled, request):
    if compiled:
        request.getfixturevalue('compiled_card')
    card = (CompiledCard if compiled else SourceCard)()
    page_component = Page(
        main=[card], theme_config={"palette": {"primary": {"main": "#9c27b0"}}}
    )
    bundles = []
    page.on('request', lambda r: 'panel-material-ui.bundle.js' in r.url and bundles.append(r.url))

    serve_component(page, page_component)

    chip = page.locator('.MuiChip-root')
    expect(chip).to_have_text('mode light #9c27b0')
    expect(page.locator('.add-icon')).to_have_count(1)
    font_icon = page.locator('.font-icon')
    expect(font_icon).to_have_css('font-family', '"Material Icons"')
    expect(page.locator('input[value="12/06/2026"]')).to_have_count(1)
    page.locator('.MuiButton-root', has_text='clicks').click()
    expect(page.locator('.MuiButton-root', has_text='clicks')).to_have_text('clicks 1, local 1')
    wait_until(lambda: card.clicks == 1, page)

    page.locator('[aria-label="Toggle theme"]').click()
    expect(chip).to_have_text('mode dark #9c27b0')
    assert len(bundles) == 1


class IconComponent(MaterialUIComponent):

    _importmap = {
        "imports": {
            "@mui/icons-material/Favorite": "https://esm.sh/@mui/icons-material@9.0.1/Favorite?external=react",
        }
    }

    _esm = """
import IconButton from "@mui/material/IconButton";
import FavoriteIcon from "@mui/icons-material/Favorite";

export function render({ model }) {
  return (
    <IconButton id="icon-btn" color="primary">
      <FavoriteIcon style={{width: 35, height: 35, fill: "currentColor"}} />
    </IconButton>
  );
}
"""


def test_custom_component_imports_an_icon_of_its_import_map(page):
    serve_component(page, IconComponent())

    expect(page.locator('#icon-btn svg')).to_have_count(1)


def test_every_shared_name_exists_at_runtime(page):
    serve_component(page, SourceCard())
    expect(page.locator('.MuiChip-root')).to_have_count(1)
    shared = {module: shim_names(entry) for module, entry in load_shared_modules().items()}

    missing = page.evaluate("""async (shared) => {
      const missing = []
      for (const [module, names] of Object.entries(shared)) {
        const mod = await importShim(module)
        for (const name of names) {
          if (mod[name] === undefined) {
            missing.push(`${module}:${name}`)
          }
        }
      }
      return missing
    }""", shared)

    assert missing == []


@pytest.mark.skipif(
    Version(pn.__version__) < Version('1.12.0b0'),
    reason='Panel resolves the shims against the loaded page since 1.12 (holoviz/panel#9209)'
)
@pytest.mark.parametrize('start, target', [
    ('/admin/users', '/data'),
    ('/data', '/admin/users'),
], ids=['deep-to-shallow', 'shallow-to-deep'])
@pytest.mark.parametrize('prefix', ['', '/proxied'], ids=['root', 'prefix'])
def test_compiled_custom_component_loads_after_in_page_navigation(page, compiled_card, prefix, start, target):
    # The app loads on one route, navigates in-page to a route of a
    # different depth and only then renders the compiled component, whose
    # bundle imports React through the import map.
    def app():
        main = pn.Column()

        def navigate():
            pn.state.location.pathname = f'{prefix}{target}'
            main.append(CompiledCard())

        pn.state.onload(navigate)
        return Page(main=[main])

    errors, failed = [], []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('response', lambda r: r.status >= 400 and failed.append(r.url))

    serve_component(page, {'admin/[^/]+': app, 'data': app}, suffix=f'{prefix}{start}', prefix=prefix)

    expect(page.locator('.MuiChip-root')).to_have_count(1)
    assert page.evaluate('window.location.pathname') == f'{prefix}{target}'
    assert errors == []
    assert failed == []


def _block_external_requests(page):
    blocked = []

    def handle(route):
        host = urlparse(route.request.url).hostname
        if host in ('localhost', '127.0.0.1'):
            route.continue_()
        else:
            blocked.append(route.request.url)
            route.abort()

    page.route('**/*', handle)
    return blocked


@pytest.mark.parametrize('compiled', [False, True], ids=['source', 'compiled'])
@pytest.mark.parametrize('in_page', [False, True], ids=['bare', 'page'])
def test_custom_component_renders_with_fonts_offline(page, compiled, in_page, request):
    if compiled:
        request.getfixturevalue('compiled_card')
    card = (CompiledCard if compiled else SourceCard)()
    blocked = _block_external_requests(page)

    serve_component(page, Page(main=[card]) if in_page else card)

    expect(page.locator('.MuiChip-root')).to_have_count(1)
    expect(page.locator('.font-icon')).to_have_css('font-family', '"Material Icons"')
    expect(page.locator('.MuiButton-root', has_text='clicks')).to_have_css('font-family', re.compile('^"?Roboto'))
    wait_until(lambda: page.evaluate("""async () => {
      await document.fonts.ready
      return ['Material Icons', 'Roboto'].every(family => [...document.fonts].some(
        face => face.family.replace(/"/g, '') === family && face.status === 'loaded'
      ))
    }"""), page)
    assert not [url for url in blocked if 'fontsource' in url or 'material-icons' in url]


class LegacyCard(MaterialUIComponent):

    clicks = param.Integer(default=0)

    _esm = THEMED_CARD


@pytest.fixture
def legacy_card():
    # Bundles compiled by earlier releases import the font stylesheets.
    build = _build_dir('_legacy')
    source = FONT_CSS_IMPORTS + LegacyCard._render_esm('compiling')
    LegacyCard._bundle = out = _compile(LegacyCard, source, build)
    try:
        yield out
    finally:
        LegacyCard._bundle = None
        shutil.rmtree(build, ignore_errors=True)


def test_custom_component_compiled_with_font_imports_renders_offline(page, legacy_card):
    assert "@fontsource/roboto/400.css" in legacy_card.read_text(encoding='utf-8')
    blocked = _block_external_requests(page)

    serve_component(page, LegacyCard())

    expect(page.locator('.MuiChip-root')).to_have_count(1)
    expect(page.locator('.font-icon')).to_have_css('font-family', '"Material Icons"')
    assert blocked == []
