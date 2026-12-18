import pytest

pytest.importorskip("playwright")

from panel.tests.util import serve_component
from playwright.sync_api import expect

from panel_material_ui.layout import Column, Divider, Row
from panel_material_ui.widgets import Button

pytestmark = pytest.mark.ui


@pytest.mark.parametrize("dark_theme, color", [
    (False, "rgba(0, 0, 0, 0.12)"),
    (True, "rgba(255, 255, 255, 0.12)"),
])
@pytest.mark.parametrize("layout, orientation, edge", [
    (Column, "horizontal", "bottom"),
    (Row, "vertical", "right"),
])
def test_divider_visible_between_buttons(page, layout, orientation, edge, dark_theme, color):
    """An empty divider must span the layout even without a specified size (panel#9387)."""
    serve_component(page, layout(
        Button(label="First"), Divider(orientation=orientation), Button(label="Second"),
        dark_theme=dark_theme,
    ))

    line = page.get_by_role("separator")
    expect(line).to_be_visible()
    axis = "width" if orientation == "horizontal" else "height"
    button = page.get_by_role("button", name="First")
    assert line.bounding_box()[axis] >= button.bounding_box()[axis]
    expect(line).to_have_css(f"border-{edge}-style", "solid")
    expect(line).to_have_css(f"border-{edge}-width", "1px")
    expect(line).to_have_css(f"border-{edge}-color", color)
