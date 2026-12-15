import pytest

pytest.importorskip("playwright")

from panel.tests.util import serve_component, wait_until
from playwright.sync_api import expect

from panel_material_ui.widgets import CircularProgress, LinearProgress

pytestmark = pytest.mark.ui


def _bar_fraction(page):
    root = page.locator(".MuiLinearProgress-root")
    bar = page.locator(".MuiLinearProgress-bar").first
    box = root.bounding_box()
    bar_box = bar.bounding_box()
    return (bar_box["x"] + bar_box["width"] - box["x"]) / box["width"]


def test_linear_progress_determinate_after_value_set(page):
    widget = LinearProgress(width=400)
    serve_component(page, widget)
    expect(page.locator(".MuiLinearProgress-indeterminate")).to_have_count(1)

    widget.value = 50
    expect(page.locator(".MuiLinearProgress-determinate")).to_have_count(1)
    wait_until(lambda: abs(_bar_fraction(page) - 0.5) < 0.02, page)

    widget.value = -1
    expect(page.locator(".MuiLinearProgress-indeterminate")).to_have_count(1)


def test_linear_progress_inactive_indeterminate_is_static(page):
    widget = LinearProgress(active=False, width=400)
    serve_component(page, widget)
    expect(page.locator(".MuiLinearProgress-determinate")).to_have_count(1)
    wait_until(lambda: _bar_fraction(page) < 0.02, page)

    widget.active = True
    expect(page.locator(".MuiLinearProgress-indeterminate")).to_have_count(1)


def test_circular_progress_bool_and_number_rendering(page):
    widget = CircularProgress(value=True, variant="determinate", with_label=True)
    serve_component(page, widget)
    ring = page.locator(".MuiCircularProgress-root")
    expect(ring).to_have_attribute("aria-valuenow", "0")

    widget.value = 1
    expect(ring).to_have_attribute("aria-valuenow", "1")
    widget.value = True
    expect(ring).to_have_attribute("aria-valuenow", "0")
    widget.value = False
    expect(page.get_by_text("0%")).to_have_count(1)
    widget.value = 0
    expect(ring).to_have_attribute("aria-valuenow", "0")
