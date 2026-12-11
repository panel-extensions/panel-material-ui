import re

import pytest

pytest.importorskip('playwright')

from panel.tests.util import serve_component, wait_until
from panel_material_ui.layout import Row
from panel_material_ui.widgets import Chip
from playwright.sync_api import expect

pytestmark = pytest.mark.ui


def test_chip_basic(page):
    widget = Chip(label="Hello")
    serve_component(page, widget)
    expect(page.locator('.MuiChip-root')).to_have_count(1)
    expect(page.locator('.MuiChip-label')).to_have_text("Hello")


@pytest.mark.parametrize('variant', ['filled', 'outlined'])
def test_chip_variant(page, variant):
    widget = Chip(label="Test", variant=variant)
    serve_component(page, widget)
    expect(page.locator(f'.MuiChip-{variant}')).to_have_count(1)


@pytest.mark.parametrize('color', ['primary', 'secondary', 'error', 'success', 'warning', 'info'])
def test_chip_color(page, color):
    widget = Chip(label="Test", color=color)
    serve_component(page, widget)
    expect(page.locator(f'.MuiChip-color{color.capitalize()}')).to_have_count(1)


@pytest.mark.parametrize('size', ['small', 'medium'])
def test_chip_size(page, size):
    widget = Chip(label="Test", size=size)
    serve_component(page, widget)
    expect(page.locator(f'.MuiChip-size{size.capitalize()}')).to_have_count(1)


def test_chip_disabled(page):
    widget = Chip(label="Disabled", disabled=True)
    serve_component(page, widget)
    expect(page.locator('.MuiChip-root.Mui-disabled')).to_have_count(1)


@pytest.mark.parametrize('variant', ['filled', 'outlined'])
def test_chip_disabled_description(page, variant):
    widget = Chip(
        label="Export", variant=variant, disabled=True,
        description="Select a dataset first", description_delay=0,
    )
    serve_component(page, widget)
    chip = page.locator('.MuiChip-root')
    tooltip = page.get_by_role('tooltip')

    chip.hover(force=True)
    expect(tooltip).to_have_text("Select a dataset first")
    chip.click(force=True)

    widget.description = "Export is unavailable"
    expect(tooltip).to_have_text("Export is unavailable")

    page.mouse.move(0, 0)
    expect(tooltip).not_to_be_visible()
    widget.disabled = False
    expect(chip).not_to_have_class(re.compile('Mui-disabled'))
    chip.hover()
    expect(tooltip).to_have_text("Export is unavailable")
    chip.click()
    wait_until(lambda: widget.clicks == 1, page)

    widget.disabled = True
    expect(chip).to_have_class(re.compile('Mui-disabled'))
    chip.hover(force=True)
    expect(tooltip).to_have_text("Export is unavailable")
    chip.click(force=True)
    assert widget.clicks == 1

    page.mouse.move(0, 0)
    widget.disabled = False
    expect(chip).not_to_have_class(re.compile('Mui-disabled'))
    chip.click()
    wait_until(lambda: widget.clicks == 2, page)


@pytest.mark.parametrize('width', [None, 240])
def test_chip_disabled_description_preserves_size(page, width):
    widget = Chip(label="Export", description="Select a dataset first", width=width)
    serve_component(page, widget)
    chip = page.locator('.MuiChip-root')
    expect(chip).to_be_visible()
    initial = chip.bounding_box()

    widget.disabled = True
    expect(chip).to_have_class(re.compile('Mui-disabled'))
    disabled = chip.bounding_box()
    assert disabled == pytest.approx(initial, abs=1)

    widget.disabled = False
    expect(chip).not_to_have_class(re.compile('Mui-disabled'))
    assert chip.bounding_box() == pytest.approx(initial, abs=1)


def test_chip_disabled_description_keyboard_navigation(page):
    widget = Chip(label="Export", disabled=True, description="Select a dataset first", description_delay=0)
    serve_component(page, Row(Chip(label="Previous"), widget, Chip(label="Next")))
    chips = page.locator('.MuiChip-root')
    chips.nth(0).focus()
    page.keyboard.press('Tab')
    expect(chips.nth(2)).to_be_focused()

    widget.disabled = False
    expect(chips.nth(1)).not_to_have_class(re.compile('Mui-disabled'))
    chips.nth(0).focus()
    page.keyboard.press('Tab')
    expect(chips.nth(1)).to_be_focused()
    expect(page.get_by_role('tooltip')).to_have_text("Select a dataset first")
    page.keyboard.press('Enter')
    wait_until(lambda: widget.clicks == 1, page)


def test_chip_on_click(page):
    events = []
    def cb(event):
        events.append(event)

    widget = Chip(label="Click me", on_click=cb)
    serve_component(page, widget)
    page.locator('.MuiChip-root').click()
    wait_until(lambda: len(events) == 1, page)


def test_chip_clicks(page):
    widget = Chip(label="Click me")
    serve_component(page, widget)
    page.locator('.MuiChip-root').click()
    wait_until(lambda: widget.clicks == 1, page)


def test_chip_label_update(page):
    widget = Chip(label="Before")
    serve_component(page, widget)
    expect(page.locator('.MuiChip-label')).to_have_text("Before")
    widget.label = "After"
    expect(page.locator('.MuiChip-label')).to_have_text("After")


def test_chip_icon(page):
    widget = Chip(label="Star", icon="star")
    serve_component(page, widget)
    expect(page.locator('.MuiChip-icon')).to_have_count(1)
