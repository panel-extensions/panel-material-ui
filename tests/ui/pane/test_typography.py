import pytest

pytest.importorskip('playwright')

from panel.tests.util import serve_component
from playwright.sync_api import expect

from panel_material_ui.layout import Column
from panel_material_ui.pane import Typography

pytestmark = pytest.mark.ui

HEADING_SIZES = {"h1": 34, "h2": 28, "h3": 24, "h4": 20, "h5": 18, "h6": 16}


def test_typography_heading_sizes(page):
    col = Column(*(Typography(f"{v} heading", variant=v) for v in HEADING_SIZES))

    serve_component(page, col)

    for variant, size in HEADING_SIZES.items():
        expect(page.locator(f".MuiTypography-{variant}")).to_have_css("font-size", f"{size}px")


def test_typography_heading_size_theme_override(page):
    typo = Typography(
        "Heading", variant="h4", theme_config={"typography": {"h4": {"fontSize": "2.125rem"}}}
    )

    serve_component(page, typo)

    expect(page.locator(".MuiTypography-h4")).to_have_css("font-size", "34px")


@pytest.mark.parametrize("color, expected", [
    ("#9c27b0", "rgb(156, 39, 176)"),
    ("rgb(0, 128, 0)", "rgb(0, 128, 0)"),
    ("tomato", "rgb(255, 99, 71)"),
])
def test_typography_css_color(page, color, expected):
    serve_component(page, Typography("Colored", color=color))

    expect(page.locator(".MuiTypography-root")).to_have_css("color", expected)


def test_typography_theme_color(page):
    typo = Typography("Colored", color="error", theme_config={"palette": {"error": {"main": "#9c27b0"}}})

    serve_component(page, typo)

    expect(page.locator(".MuiTypography-root")).to_have_css("color", "rgb(156, 39, 176)")
