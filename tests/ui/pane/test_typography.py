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
