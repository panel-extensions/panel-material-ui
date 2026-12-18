import re

import pytest

pytest.importorskip('playwright')

import panel as pn
from panel.tests.util import serve_component, wait_until
from playwright.sync_api import expect

from panel_material_ui.layout import Column
from panel_material_ui.template import Page
from panel_material_ui.widgets import Button

code = pytest.importorskip('panel.theme.code')
if not hasattr(code, 'code_theme_palettes'):
    pytest.skip('Panel does not provide code_theme_palettes', allow_module_level=True)
pytest.importorskip('pygments')

from panel.theme.code import code_theme_palettes  # noqa: E402

pytestmark = pytest.mark.ui

CODE = "```python\nimport os\nx = 1  # one\n```"


@pytest.fixture(autouse=True)
def reset_theme():
    try:
        yield
    finally:
        pn.config.theme = 'default'


def _rgb(color):
    color = color.lstrip('#')
    return 'rgb({}, {}, {})'.format(*(int(color[i:i + 2], 16) for i in (0, 2, 4)))


def expect_code_colors(page, palette, nth=0):
    block = page.locator('.codehilite').nth(nth)
    expect(block).to_have_css('background-color', _rgb(palette['block-bg']))
    expect(block.locator('.kn')).to_have_css('color', _rgb(palette['keyword-namespace']))
    expect(block.locator('.c1')).to_have_css('color', _rgb(palette['comment-single']))


def toggle_theme(page):
    page.locator('[aria-label="Toggle theme"]').click()


def test_page_code_theme_follows_dark_mode(page):
    light, dark = code_theme_palettes('solarized')
    serve_component(page, Page(main=[pn.pane.Markdown(CODE)], theme_config={'code': 'solarized'}))

    expect_code_colors(page, light)
    toggle_theme(page)
    expect(page.locator('.mui-dark').first).to_be_attached()
    expect_code_colors(page, dark)
    toggle_theme(page)
    expect_code_colors(page, light)


def test_page_code_theme_per_mode(page):
    config = {'light': {'code': 'github'}, 'dark': {'code': 'monokai'}}
    serve_component(page, Page(main=[pn.pane.Markdown(CODE)], theme_config=config))

    expect_code_colors(page, code_theme_palettes('github')[0])
    toggle_theme(page)
    expect_code_colors(page, code_theme_palettes('monokai')[1])


def test_page_code_theme_preserves_light_palette(page):
    config = {'light': {'palette': {'primary': {'main': '#ff0000'}}}, 'code': 'monokai'}
    button = Button(label='Red', color='primary', variant='contained')
    serve_component(page, Page(main=[button, pn.pane.Markdown(CODE)], theme_config=config))

    expect(page.get_by_role('button', name='Red', exact=True)).to_have_css('background-color', 'rgb(255, 0, 0)')
    expect_code_colors(page, code_theme_palettes('monokai')[0])


def test_page_dark_only_code_theme(page):
    config = {'dark': {'code': 'monokai'}}
    serve_component(page, Page(main=[pn.pane.Markdown(CODE)], theme_config=config))

    expect(page.locator('.codehilite')).to_have_css('background-color', _rgb('#263238'))
    toggle_theme(page)
    expect_code_colors(page, code_theme_palettes('monokai')[1])


def test_page_code_theme_sets_code_variables(page):
    light, dark = code_theme_palettes('github')
    serve_component(page, Page(main=[pn.pane.Markdown("`inline`")], theme_config={'code': 'github'}))

    inline = page.locator('.markdown code')
    expect(inline).to_have_css('color', _rgb(light['text']))
    toggle_theme(page)
    expect(inline).to_have_css('color', _rgb(dark['text']))


def test_markdown_code_theme_overrides_page_code_theme(page):
    monokai = code_theme_palettes('monokai')[0]
    solarized_light, solarized_dark = code_theme_palettes('solarized')
    serve_component(page, Page(
        main=[pn.pane.Markdown(CODE), pn.pane.Markdown(CODE, code_theme='monokai')],
        theme_config={'code': 'solarized'},
    ))

    expect_code_colors(page, solarized_light, 0)
    expect_code_colors(page, monokai, 1)
    toggle_theme(page)
    expect_code_colors(page, solarized_dark, 0)
    expect_code_colors(page, monokai, 1)


def test_nested_component_code_theme_overrides_page(page):
    solarized = code_theme_palettes('solarized')[0]
    monokai = code_theme_palettes('monokai')[0]
    serve_component(page, Page(
        main=[pn.pane.Markdown(CODE), Column(pn.pane.Markdown(CODE), theme_config={'code': 'monokai'})],
        theme_config={'code': 'solarized'},
    ))

    expect_code_colors(page, solarized, 0)
    expect_code_colors(page, monokai, 1)


def test_nested_component_code_theme_overrides_parent_without_page(page):
    solarized = code_theme_palettes('solarized')[0]
    monokai = code_theme_palettes('monokai')[0]
    serve_component(page, Column(
        pn.pane.Markdown(CODE),
        Column(pn.pane.Markdown(CODE), theme_config={'code': 'monokai'}),
        theme_config={'code': 'solarized'},
    ))

    expect_code_colors(page, solarized, 0)
    expect_code_colors(page, monokai, 1)


def test_markdown_code_theme_uses_dark_half_without_page(page):
    pn.config.theme = 'dark'
    serve_component(page, Column(Button(label='Dark'), pn.pane.Markdown(CODE, code_theme='github')))

    expect(page.locator('.mui-dark .MuiButton-root')).to_have_count(1)
    expect_code_colors(page, code_theme_palettes('github')[1])
    scheme = page.locator('.markdown').evaluate(
        "el => getComputedStyle(el).getPropertyValue('--code-color-scheme').trim()"
    )
    assert scheme == 'dark'


@pytest.mark.parametrize('theme_config', [None, {'code': 'default'}])
def test_default_code_colors_are_unchanged(page, theme_config):
    palette = {**code_theme_palettes('default')[0], 'block-bg': '#263238'}
    serve_component(page, Page(main=[pn.pane.Markdown(CODE)], theme_config=theme_config))

    expect_code_colors(page, palette)
    variables = page.locator('.markdown').evaluate(
        "el => ['--code-bg-color', '--code-text-color'].map(v => getComputedStyle(el).getPropertyValue(v).trim())"
    )
    assert variables == ['#263238', '#82aaff']
    toggle_theme(page)
    expect(page.locator('.mui-dark').first).to_be_attached()
    expect_code_colors(page, palette)


def expect_ace_theme_panel(page):
    ace = page.locator('.ace_editor')
    # pmui sets --border-color on the editor host in the same step in which it picks the Ace theme
    wait_until(lambda: '0.23' in ace.evaluate("el => getComputedStyle(el).getPropertyValue('--border-color')"), page)
    assert 'ace-panel' in ace.get_attribute('class').split()


def test_code_editor_code_theme_survives_mode_toggle(page):
    from panel.models.enums import ace_themes
    if 'panel' not in ace_themes:
        pytest.skip('Panel does not provide the panel Ace theme')
    editor = pn.widgets.CodeEditor(value='import os', language='python', code_theme='github')
    serve_component(page, Page(main=[editor]))

    expect_ace_theme_panel(page)
    toggle_theme(page)
    expect(page.locator('.mui-dark').first).to_be_attached()
    expect_ace_theme_panel(page)
