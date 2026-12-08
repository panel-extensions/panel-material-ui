import re

import pytest

pytest.importorskip('playwright')

import panel as pn
from panel.tests.util import serve_component, wait_until
from playwright.sync_api import expect

from panel_material_ui.layout import Column
from panel_material_ui.pane import Traceback
from panel_material_ui.template import Page

pytestmark = pytest.mark.ui

TRACE = (
    "Traceback (most recent call last):\n"
    '  File "app.py", line 3, in <module>\n'
    f"    fit({'x' * 400!r})\n"
    "ValueError: bad value\n"
)

LUMINANCE = """el => {
  const parse = c => c.match(/[\\d.]+/g).slice(0, 3).map(Number)
  const lum = ([r, g, b]) => 0.2126 * r + 0.7152 * g + 0.0722 * b
  const style = getComputedStyle(el)
  return [lum(parse(style.color)), lum(parse(style.backgroundColor))]
}"""


@pytest.fixture(autouse=True)
def reset_theme():
    try:
        yield
    finally:
        pn.config.theme = 'default'


def test_traceback_collapsed_by_default_and_toggles(page):
    tb = Traceback(TRACE)
    serve_component(page, tb)

    expect(page.locator(".MuiAlertTitle-root")).to_have_text("ValueError: bad value")
    expect(page.locator(".traceback-content")).to_have_count(0)

    page.get_by_role("button", name="Details").click()
    expect(page.locator(".traceback-content")).to_be_visible()
    expect(page.locator(".traceback-content")).to_contain_text('File "app.py", line 3')
    wait_until(lambda: tb.expanded, page)

    page.get_by_role("button", name="Hide").click()
    expect(page.locator(".traceback-content")).to_have_count(0)
    wait_until(lambda: not tb.expanded, page)


def test_traceback_expanded_from_python(page):
    tb = Traceback(TRACE)
    serve_component(page, tb)

    tb.expanded = True
    expect(page.locator(".traceback-content")).to_be_visible()


def test_traceback_title_and_summary(page):
    try:
        raise ValueError("bad value")
    except ValueError as e:
        tb = Traceback(e, title="Stage 'Fit model' failed", message="Fix the input data.")
    serve_component(page, tb)

    expect(page.locator(".MuiAlertTitle-root")).to_have_text("Stage 'Fit model' failed")
    expect(page.locator(".traceback-summary")).to_have_text("ValueError: bad value")
    expect(page.locator(".traceback-message")).to_have_text("Fix the input data.")


def test_traceback_without_traceback_has_no_details_button(page):
    serve_component(page, Traceback(title="Failed", message="Nothing to show"))

    expect(page.locator(".MuiAlertTitle-root")).to_have_text("Failed")
    expect(page.get_by_role("button", name="Details")).to_have_count(0)


def test_traceback_long_lines_scroll_horizontally(page):
    serve_component(page, Column(Traceback(TRACE, expanded=True), width=500))

    pre = page.locator(".traceback-content")
    expect(pre).to_be_visible()
    assert pre.evaluate("el => el.scrollWidth > el.clientWidth")
    alert = page.locator(".MuiAlert-root")
    assert alert.bounding_box()["width"] <= 500


def test_traceback_copy_button(page, context):
    context.grant_permissions(["clipboard-read", "clipboard-write"])
    serve_component(page, Traceback(TRACE, title="Failed"))

    page.get_by_role("button", name="Copy error").click()
    wait_until(lambda: bool(page.evaluate("() => navigator.clipboard.readText()")), page)
    copied = page.evaluate("() => navigator.clipboard.readText()").replace("\r\n", "\n")
    assert copied.startswith("Failed\n\nValueError: bad value\n\nTraceback (most recent call last):")


def test_traceback_closeable(page):
    tb = Traceback(TRACE, closeable=True)
    serve_component(page, tb)

    page.get_by_role("button", name="Close").click()
    wait_until(lambda: tb.closed, page)
    expect(page.locator(".MuiAlert-root")).to_be_hidden()


@pytest.mark.parametrize("dark", [False, True])
def test_traceback_readable_in_page(page, dark):
    page_component = Page(main=[Traceback(TRACE, expanded=True)], dark_theme=dark)
    serve_component(page, page_component)

    alert = page.locator(".MuiAlert-root")
    expect(alert).to_be_visible()
    text, background = alert.evaluate(LUMINANCE)
    if dark:
        assert text > background
    else:
        assert text < background
    assert abs(text - background) > 100
    expect(page.locator(".traceback-content")).to_have_css("font-family", re.compile("monospace"))


def test_traceback_follows_theme_toggle(page):
    serve_component(page, Page(main=[Traceback(TRACE)]))

    alert = page.locator(".MuiAlert-root")
    light_text, _ = alert.evaluate(LUMINANCE)
    page.locator('[aria-label="Toggle theme"]').click()
    wait_until(lambda: alert.evaluate(LUMINANCE)[0] > light_text + 100, page)


def test_traceback_renders_html_as_text(page):
    payload = '<img src=x onerror="window.__xss = true"><b>bold</b>'
    trace = f"Traceback (most recent call last):\n  File \"app.py\", line 1\nValueError: {payload}\n"
    tb = Traceback(trace, title=f"Failed {payload}", message=payload, expanded=True)
    serve_component(page, tb)

    alert = page.locator(".MuiAlert-root")
    expect(alert).to_contain_text(f"Failed {payload}")
    expect(alert.locator("pre, code").first).to_contain_text(f"ValueError: {payload}")
    expect(alert.locator("img")).to_have_count(0)
    expect(alert.locator("b")).to_have_count(0)
    assert page.evaluate("() => window.__xss") is None
