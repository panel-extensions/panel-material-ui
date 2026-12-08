import pytest

pytest.importorskip('playwright')

from panel.tests.util import serve_component
from playwright.sync_api import expect

from panel_material_ui.widgets import AutocompleteInput, DatePicker, MultiChoice, Select, TextInput

pytestmark = pytest.mark.ui


@pytest.mark.parametrize('widget', [
    lambda: AutocompleteInput(label='Fruit', options=['Apple', 'Banana'], description='Help'),
    lambda: DatePicker(label='Date', description='Help'),
    lambda: MultiChoice(label='Fruits', options=['Apple', 'Banana'], description='Help'),
    lambda: TextInput(label='Name', description='Help'),
], ids=['AutocompleteInput', 'DatePicker', 'MultiChoice', 'TextInput'])
def test_description_tooltip_without_value(page, widget):
    serve_component(page, widget())

    page.locator('.MuiFormLabel-root .MuiSvgIcon-root').hover()

    expect(page.locator('.MuiTooltip-tooltip')).to_have_text('Help')


def test_description_tooltip_newlines(page):
    serve_component(page, Select(label='Fruit', options=['Apple', 'Banana'], description='First line\nSecond line'))

    page.locator('.MuiFormLabel-root .MuiSvgIcon-root').hover()

    tooltip = page.locator('.MuiTooltip-tooltip')
    expect(tooltip).to_have_text('First line\nSecond line')
    expect(tooltip).to_have_css('white-space', 'pre-line')


@pytest.mark.parametrize('widget', [
    lambda: MultiChoice(label='Fruits', options=['Apple', 'Banana'], helper_text='First line\nSecond line'),
    lambda: TextInput(label='Name', helper_text='First line\nSecond line'),
], ids=['MultiChoice', 'TextInput'])
def test_helper_text_newlines(page, widget):
    serve_component(page, widget())

    expect(page.locator('.MuiFormHelperText-root')).to_have_css('white-space', 'pre-line')
