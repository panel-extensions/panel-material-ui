import datetime as dt
import re

import pytest

pytest.importorskip('playwright')

from panel.tests.util import serve_component
from playwright.sync_api import expect

from panel_material_ui.layout import Column
from panel_material_ui.widgets import AutocompleteInput, DatePicker, Select, TextInput

pytestmark = pytest.mark.ui

WIDGETS = {
    'select': lambda **kw: Select(options=['foo', 'bar'], value='foo', **kw),
    'text': lambda **kw: TextInput(value='foo', **kw),
    'date': lambda **kw: DatePicker(value=dt.date(2024, 1, 1), **kw),
    'autocomplete': lambda **kw: AutocompleteInput(options=['foo'], value='foo', **kw),
}


def label_offset(page):
    """Distance from the widget's layout box to its floating label."""
    return page.locator('.MuiInputLabel-outlined').evaluate("""label => {
      const host = label.getRootNode().host
      return label.getBoundingClientRect().top - host.getBoundingClientRect().top
    }""")


@pytest.mark.parametrize('kind', list(WIDGETS))
def test_outlined_label_stays_within_widget(page, kind):
    widget = WIDGETS[kind](label='Label')
    serve_component(page, Column(widget))
    label = page.locator('.MuiInputLabel-outlined')
    expect(label).to_have_class(re.compile('MuiInputLabel-shrink'))
    assert label_offset(page) >= 0


@pytest.mark.parametrize('kind', list(WIDGETS))
def test_unlabeled_widget_reserves_no_label_space(page, kind):
    widget = WIDGETS[kind]()
    serve_component(page, Column(widget))
    control = page.locator('.MuiFormControl-root').first
    expect(control).to_be_visible()
    offset = control.evaluate("""el => (
      el.getBoundingClientRect().top - el.getRootNode().host.getBoundingClientRect().top
    )""")
    assert offset == 0
