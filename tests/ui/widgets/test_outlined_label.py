import datetime as dt
import re

import pytest

pytest.importorskip('playwright')

from panel.tests.util import serve_component, wait_until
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


def control_offset(page):
    """Distance from the widget's layout box to its form control."""
    control = page.locator('.MuiFormControl-root').first
    expect(control).to_be_visible()
    return control.evaluate("""el => (
      el.getBoundingClientRect().top - el.getRootNode().host.getBoundingClientRect().top
    )""")


def top_margin(margin):
    return margin if isinstance(margin, int) else margin[0]


@pytest.mark.parametrize('margin', [0, (5, 10), 9, (10, 5), (12, 0, 0, 0)])
@pytest.mark.parametrize('kind', list(WIDGETS))
def test_outlined_label_stays_within_widget_margin(page, kind, margin):
    widget = WIDGETS[kind](label='Label', margin=margin)
    serve_component(page, Column(widget))
    label = page.locator('.MuiInputLabel-outlined')
    expect(label).to_have_class(re.compile('MuiInputLabel-shrink'))
    assert label_offset(page) >= -top_margin(margin)


@pytest.mark.parametrize('margin, space', [(0, 9), ((5, 10), 4), (9, 0), ((10, 5), 0), ((12, 0, 0, 0), 0)])
@pytest.mark.parametrize('kind', list(WIDGETS))
def test_outlined_label_space_counts_top_margin(page, kind, margin, space):
    widget = WIDGETS[kind](label='Label', margin=margin)
    serve_component(page, Column(widget))
    expect(page.locator('.MuiInputLabel-outlined')).to_have_class(re.compile('MuiInputLabel-shrink'))
    assert control_offset(page) == space


def test_outlined_label_space_follows_margin_changes(page):
    widget = TextInput(label='Label', value='foo')
    serve_component(page, Column(widget))
    expect(page.locator('.MuiInputLabel-outlined')).to_have_class(re.compile('MuiInputLabel-shrink'))
    assert control_offset(page) == 4
    widget.margin = (10, 10)
    wait_until(lambda: control_offset(page) == 0, page)
    widget.margin = (0, 10)
    wait_until(lambda: control_offset(page) == 9, page)


@pytest.mark.parametrize('kind', list(WIDGETS))
def test_unlabeled_widget_reserves_no_label_space(page, kind):
    widget = WIDGETS[kind](margin=0)
    serve_component(page, Column(widget))
    assert control_offset(page) == 0
