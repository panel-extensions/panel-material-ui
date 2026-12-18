import pytest

pytest.importorskip("playwright")

from panel import config
from panel.tests.util import serve_component, wait_until
from playwright.sync_api import expect

from panel_material_ui.layout import Card, Column, Divider, Row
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
        dark_theme=dark_theme, css_classes=["test-layout"],
    ))

    line = page.get_by_role("separator")
    expect(line).to_be_visible()
    axis = "width" if orientation == "horizontal" else "height"
    size = page.locator(".test-layout").bounding_box()[axis]
    assert line.bounding_box()[axis] == size < page.viewport_size[axis]
    expect(line).to_have_css(f"border-{edge}-style", "solid")
    expect(line).to_have_css(f"border-{edge}-width", "1px")
    expect(line).to_have_css(f"border-{edge}-color", color)


@pytest.mark.parametrize("layout, orientation, axis, thickness, mode", [
    (Row, "vertical", "height", "width", "stretch_width"),
    (Row, "vertical", "height", "width", "stretch_both"),
    (Column, "horizontal", "width", "height", "stretch_height"),
    (Column, "horizontal", "width", "height", "stretch_both"),
])
@pytest.mark.parametrize("children", [(), ("OR",)])
def test_divider_global_sizing(page, layout, orientation, axis, thickness, mode, children):
    """Global sizing must not change the intrinsic thickness of the line or label."""
    reference = Divider(*children, orientation=orientation)
    with config.set(sizing_mode=mode):
        divider = Divider(*children, orientation=orientation, css_classes=["test-divider"])
        component = layout(Button(label="First"), divider, Button(label="Second"), reference)
    serve_component(page, component)

    lines = page.get_by_role("separator")
    expect(lines).to_have_count(2)
    expect(lines.first).to_be_visible()
    expect(lines.last).to_be_visible()
    box = lines.first.bounding_box()
    assert box[axis] >= page.get_by_role("button", name="First").bounding_box()[axis]
    assert box[thickness] == page.locator(".test-divider").bounding_box()[thickness]
    assert box[thickness] == lines.last.bounding_box()[thickness]
    if not children:
        assert box[thickness] == 1


def test_divider_with_explicit_height(page):
    serve_component(page, Column(Divider(width=100, height=20)))
    line = page.get_by_role("separator")
    expect(line).to_have_css("width", "100px")
    expect(line).to_have_css("height", "1px")


@pytest.mark.parametrize("children", [(), ("OR",)])
def test_vertical_middle_divider_is_inset_at_both_ends(page, children):
    serve_component(page, Row(
        Button(label="First", height=120), Divider(orientation="vertical"),
        Divider(*children, orientation="vertical", variant="middle"),
    ))

    lines = page.get_by_role("separator")
    expect(lines).to_have_count(2)
    expect(lines.last).to_be_visible()
    full, middle = lines.first.bounding_box(), lines.last.bounding_box()
    inset = middle["y"] - full["y"]
    assert inset > 0
    assert middle["height"] == full["height"] - 2 * inset


@pytest.mark.parametrize("initial", [{}, {"orientation": "vertical", "height": 20}])
def test_divider_stretches_after_update(page, initial):
    """Changing orientation or clearing a fixed height must update the row's flex styles."""
    divider = Divider(**initial)
    button = Button(label="Stretch", height=80)
    button.on_click(lambda _: divider.param.update(orientation="vertical", height=None))
    serve_component(page, Row(button, divider, Button(label="Second"), css_classes=["test-row"]))

    line = page.get_by_role("separator")
    row = page.locator(".test-row")
    expect(line).to_be_attached()
    assert line.bounding_box()["height"] < row.bounding_box()["height"]
    page.get_by_role("button", name="Stretch").click()
    wait_until(lambda: line.bounding_box()["height"] == row.bounding_box()["height"], page)
    assert line.bounding_box()["width"] == 1


@pytest.mark.parametrize("layout", [Column, Card])
def test_divider_updates_in_column_layout(page, layout):
    divider = Divider(orientation="vertical", css_classes=["test-divider"])
    rotate = Button(label="Rotate")
    rotate.on_click(lambda _: divider.param.update(orientation="horizontal"))
    resize = Button(label="Resize")
    resize.on_click(lambda _: divider.param.update(width=80 if divider.width is None else None))
    align = Button(label="Align")
    align.on_click(lambda _: divider.param.update(align="end"))
    serve_component(page, layout(rotate, divider, resize, align, height=400, width=300))

    host = page.locator(".test-divider")
    expect(host).to_have_css("width", "1px")
    page.get_by_role("button", name="Rotate").click()
    expect(host).to_have_css("height", "1px")
    width = host.bounding_box()["width"]
    assert width > 80
    page.get_by_role("button", name="Resize").click()
    expect(host).to_have_css("width", "80px")
    page.get_by_role("button", name="Align").click()
    expect(host).to_have_css("align-self", "end")
    page.get_by_role("button", name="Resize").click()
    wait_until(lambda: host.bounding_box()["width"] == width, page)
