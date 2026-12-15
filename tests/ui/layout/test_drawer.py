import pytest

pytest.importorskip('playwright')

from panel.tests.util import serve_component, wait_until
from playwright.sync_api import expect

from panel_material_ui.layout import Column, Drawer, Row
from panel_material_ui.widgets import AutocompleteInput, Button, RadioBoxGroup, Select, TextInput

pytestmark = pytest.mark.ui


@pytest.mark.parametrize("inline", [False, True])
def test_temporary_drawer_focus_and_label(page, inline):
    fields = Column(TextInput(label="Name"), TextInput(label="Email", css_classes=["email"]))
    drawer = Drawer(fields, inline=inline, anchor="bottom", label="Contact")
    opener = Button(label="Edit", on_click=lambda _: drawer.param.update(open=True))
    serve_component(page, Column(opener, drawer, width=500, height=400))

    button = page.get_by_role("button", name="Edit")
    for target, name in (("auto", "Name"), ("email", "Email")):
        drawer.initial_focus = target
        button.click()
        paper = page.get_by_role("dialog", name="Contact")
        expect(paper.get_by_role("textbox", name=name)).to_be_focused()
        page.keyboard.press("Escape")
        expect(paper).to_have_count(0)
        expect(button).to_be_focused()


def test_persistent_drawer_does_not_take_focus(page):
    drawer = Drawer(TextInput(), variant="persistent", label="Filters")
    opener = Button(label="Show", on_click=lambda _: drawer.param.update(open=True))
    serve_component(page, Column(opener, drawer))

    button = page.get_by_role("button", name="Show")
    button.click()
    expect(page.get_by_role("region", name="Filters").get_by_role("textbox")).to_be_visible()
    expect(button).to_be_focused()


def test_drawer_basic(page):
    content = Column("Drawer Content")
    widget = Drawer(objects=[content])
    serve_component(page, widget)

    # Initially drawer should not be visible (default open=False)
    drawer = page.locator('.MuiDrawer-root')
    expect(drawer).to_have_count(0)

    # Open drawer
    widget.open = True
    drawer = page.locator('.MuiDrawer-root')
    expect(drawer).to_have_count(1)
    expect(drawer).to_contain_text("Drawer Content")

def test_drawer_close(page):
    content = Column("Drawer Content")
    widget = Drawer(objects=[content], open=True)
    serve_component(page, widget)

    # Click backdrop to close
    page.locator('.MuiBackdrop-root').click()

    # Drawer should be closed
    drawer = page.locator('.MuiDrawer-root')
    expect(drawer).to_have_count(0)
    assert widget.open == False  # noqa

@pytest.mark.parametrize('anchor', ['left', 'right', 'top', 'bottom'])
def test_drawer_anchor(page, anchor):
    content = Column("Drawer Content")
    widget = Drawer(objects=[content], open=True, anchor=anchor)
    serve_component(page, widget)

    expect(page.locator(f'.MuiDrawer-anchor{anchor.capitalize()}')).to_have_count(1)

def test_drawer_size(page):
    content = Column("Drawer Content")
    widget = Drawer(objects=[content], open=True, size=300)
    serve_component(page, widget)

    drawer_paper = page.locator('.MuiDrawer-paper')
    # Left drawer (default) should have width set to size
    expect(drawer_paper).to_have_css('width', '300px')

def test_drawer_vertical_size(page):
    content = Column("Drawer Content")
    widget = Drawer(objects=[content], open=True, size=300, anchor='top')
    serve_component(page, widget)

    drawer_paper = page.locator('.MuiDrawer-paper')
    # Top drawer should have height set to size
    expect(drawer_paper).to_have_css('height', '300px')

def test_drawer_with_button_interaction(page):
    button = Button(label="Click Me")
    widget = Drawer(objects=[button], open=True)
    serve_component(page, widget)

    # Button should be clickable inside drawer
    drawer_button = page.locator('.MuiDrawer-paper button')
    drawer_button.click()
    wait_until(lambda: button.clicks == 1, page)

def test_drawer_multiple_objects(page):
    content1 = Column("Content 1")
    content2 = Column("Content 2")
    widget = Drawer(objects=[content1, content2], open=True)
    serve_component(page, widget)

    drawer = page.locator('.MuiDrawer-paper')
    expect(drawer).to_contain_text("Content 1")
    expect(drawer).to_contain_text("Content 2")


def test_drawer_transition_callback(page):
    events = []
    widget = Drawer("Content", variant="persistent", inline=True)
    widget.on_transition(events.append)
    serve_component(page, Row(widget, Column("Main")))

    widget.open = True
    wait_until(lambda: events == [True], page)

    widget.open = False
    wait_until(lambda: events == [True, False], page)


def test_drawer_inline_after_temporary_shows_paper_in_its_slot(page):
    widget = Drawer("Drawer Content", variant="persistent", inline=True, anchor="right", open=True, size=300)
    serve_component(page, Row(Column("Main", sizing_mode="stretch_width"), widget, sizing_mode="stretch_width"))

    paper = page.locator(".MuiDrawer-paper")
    expect(paper).to_contain_text("Drawer Content")
    expect(paper).to_have_css("width", "300px")
    x = paper.bounding_box()["x"]

    widget.param.update(variant="temporary", inline=False)
    expect(page.locator(".MuiBackdrop-root")).to_have_count(1)
    widget.param.update(variant="persistent", inline=True)
    expect(page.locator(".MuiBackdrop-root")).to_have_count(0)

    expect(paper).to_be_visible()
    expect(paper).to_have_css("width", "300px")
    wait_until(lambda: abs((paper.bounding_box() or {"x": float("nan")})["x"] - x) < 1, page)


def _scoped_drawer(*objects, **params):
    drawer = Drawer(*objects, inline=True, variant="temporary", **params)
    plot = Column("Plot", styles={"background": "lightgray"}, sizing_mode="stretch_both", css_classes=["plot"])
    container = Row(drawer.create_toggle(), plot, drawer, width=600, height=400, css_classes=["scoped"])
    return drawer, plot, container


def test_drawer_inline_temporary_overlays_container(page):
    drawer, plot, container = _scoped_drawer("Drawer Content", size=200)
    serve_component(page, Column(container, "Below"))

    sibling = page.locator(".plot")
    expect(sibling).to_be_visible()
    before = sibling.bounding_box()

    page.locator(".toggle-icon .MuiCheckbox-root").first.click()
    paper = page.locator(".MuiDrawer-paper")
    expect(paper).to_contain_text("Drawer Content")
    expect(paper).to_have_css("width", "200px")
    wait_until(lambda: drawer.open, page)

    backdrop = page.locator(".MuiBackdrop-root")
    expect(backdrop).to_be_visible()
    container_box = page.locator(".scoped").bounding_box()
    box = backdrop.bounding_box()
    for key in ("x", "y", "width", "height"):
        assert abs(box[key] - container_box[key]) < 2
    # The paper slides in from the container's left edge, not the page's.
    wait_until(lambda: abs(paper.bounding_box()["x"] - container_box["x"]) < 2, page)
    assert abs(paper.bounding_box()["height"] - container_box["height"]) < 2
    assert sibling.bounding_box() == before

    assert page.evaluate("getComputedStyle(document.body).overflow") != "hidden"
    expect(page.locator("body > [aria-hidden=true]")).to_have_count(0)
    expect(page.get_by_text("Below")).to_be_visible()


def test_drawer_inline_temporary_backdrop_click_closes(page):
    drawer, _, container = _scoped_drawer("Drawer Content", open=True)
    serve_component(page, container)

    expect(page.locator(".MuiDrawer-paper")).to_contain_text("Drawer Content")
    page.locator(".MuiBackdrop-root").click(position={"x": 500, "y": 200})

    expect(page.locator(".MuiDrawer-paper")).to_have_count(0)
    wait_until(lambda: not drawer.open, page)


def test_drawer_inline_temporary_escape_closes(page):
    drawer, _, container = _scoped_drawer("Drawer Content")
    serve_component(page, container)

    page.locator(".toggle-icon .MuiCheckbox-root").first.click()
    paper = page.locator(".MuiDrawer-paper")
    expect(paper).to_contain_text("Drawer Content")
    expect(paper).to_be_focused()

    page.keyboard.press("Escape")

    expect(paper).to_have_count(0)
    wait_until(lambda: not drawer.open, page)
    expect(page.locator(".toggle-icon input").first).to_be_focused()


def test_drawer_inline_temporary_escape_in_select_menu_keeps_drawer_open(page):
    select = Select(label="Color", options=["Red", "Green", "Blue"])
    drawer, _, container = _scoped_drawer(select, open=True)
    serve_component(page, container)

    page.locator(".MuiDrawer-paper").get_by_role("combobox").click()
    expect(page.locator(".MuiMenuItem-root")).to_have_count(3)

    page.keyboard.press("Escape")

    expect(page.locator(".MuiMenuItem-root")).to_have_count(0)
    expect(page.locator(".MuiDrawer-paper")).to_be_visible()
    assert drawer.open


def test_drawer_inline_temporary_select_option_keeps_drawer_open(page):
    select = Select(label="Color", options=["Red", "Green", "Blue"])
    drawer, _, container = _scoped_drawer(select, open=True)
    serve_component(page, container)

    page.locator(".MuiDrawer-paper").get_by_role("combobox").click()
    page.locator(".MuiMenuItem-root", has_text="Blue").click()

    wait_until(lambda: select.value == "Blue", page)
    expect(page.locator(".MuiMenuItem-root")).to_have_count(0)
    expect(page.locator(".MuiDrawer-paper")).to_be_visible()
    assert drawer.open


def test_drawer_inline_temporary_autocomplete_option_keeps_drawer_open(page):
    autocomplete = AutocompleteInput(label="Gene", options=["CD3E", "CD4", "CD8A"])
    drawer, _, container = _scoped_drawer(autocomplete, open=True)
    serve_component(page, container)

    page.locator(".MuiDrawer-paper input").fill("CD8")
    page.locator(".MuiAutocomplete-option").click()

    wait_until(lambda: autocomplete.value == "CD8A", page)
    expect(page.locator(".MuiDrawer-paper")).to_be_visible()
    assert drawer.open


def test_drawer_inline_temporary_to_persistent_pushes_siblings(page):
    drawer, plot, container = _scoped_drawer("Drawer Content", open=True, size=200)
    serve_component(page, container)

    expect(page.locator(".MuiBackdrop-root")).to_be_visible()
    sibling = page.locator(".plot")
    overlaid = sibling.bounding_box()["width"]

    drawer.variant = "persistent"

    expect(page.locator(".MuiBackdrop-root")).to_have_count(0)
    expect(page.locator(".MuiDrawer-paper")).to_contain_text("Drawer Content")
    wait_until(lambda: abs(overlaid - sibling.bounding_box()["width"] - 200) < 2, page)


@pytest.mark.parametrize("focused", [0, 1])
def test_drawer_inline_temporary_escape_closes_only_focused_drawer(page, focused):
    inputs = [TextInput(label=f"Input {i}") for i in range(2)]
    scoped = [_scoped_drawer(inputs[i], open=True) for i in range(2)]
    serve_component(page, Column(*(container for _, _, container in scoped)))

    papers = page.locator(".MuiDrawer-paper")
    expect(papers).to_have_count(2)
    page.locator(".MuiDrawer-paper input").nth(focused).click()
    page.keyboard.press("Escape")

    other = 1 - focused
    wait_until(lambda: not scoped[focused][0].open, page)
    expect(papers).to_have_count(1)
    expect(papers.first.locator("input")).to_have_count(1)
    assert scoped[other][0].open


@pytest.mark.parametrize("anchor", ["left", "right", "top", "bottom"])
def test_drawer_inline_temporary_anchors_fill_container(page, anchor):
    drawer, _, container = _scoped_drawer("Drawer Content", open=True, anchor=anchor, size=120)
    serve_component(page, container)

    paper = page.locator(".MuiDrawer-paper")
    expect(paper).to_contain_text("Drawer Content")

    def at_edge():
        box = page.locator(".scoped").bounding_box()
        backdrop = page.locator(".MuiBackdrop-root").bounding_box()
        if any(abs(backdrop[key] - box[key]) >= 2 for key in ("x", "y", "width", "height")):
            return False
        p = paper.bounding_box()
        if anchor in ("left", "right"):
            edge = box["x"] if anchor == "left" else box["x"] + box["width"] - p["width"]
            return abs(p["x"] - edge) < 2 and abs(p["width"] - 120) < 2 and abs(p["height"] - box["height"]) < 2
        edge = box["y"] if anchor == "top" else box["y"] + box["height"] - p["height"]
        return abs(p["y"] - edge) < 2 and abs(p["height"] - 120) < 2 and abs(p["width"] - box["width"]) < 2
    wait_until(at_edge, page)


def test_drawer_inline_temporary_tab_stays_inside_drawer(page):
    drawer = Drawer(TextInput(label="First"), TextInput(label="Last"), inline=True, variant="temporary")
    outside = Button(label="Outside", css_classes=["outside"])
    container = Row(drawer.create_toggle(), Column(outside), drawer, width=600, height=400)
    serve_component(page, container)

    page.locator(".toggle-icon .MuiCheckbox-root").first.click()
    inputs = page.locator(".MuiDrawer-paper input")
    expect(inputs).to_have_count(2)
    inputs.nth(1).focus()
    page.keyboard.press("Tab")
    expect(inputs.nth(0)).to_be_focused()
    page.keyboard.press("Shift+Tab")
    expect(inputs.nth(1)).to_be_focused()
    page.keyboard.press("Shift+Tab")
    expect(inputs.nth(0)).to_be_focused()
    page.keyboard.press("Shift+Tab")
    expect(inputs.nth(1)).to_be_focused()


def test_drawer_inline_temporary_tab_wraps_over_radio_group(page):
    drawer, _, container = _scoped_drawer(
        TextInput(label="First"), RadioBoxGroup(options=["a", "b", "c"], value="b"), open=True
    )
    serve_component(page, container)

    paper = page.locator(".MuiDrawer-paper")
    first = paper.locator("input[type=text]")
    radios = paper.locator("input[type=radio]")
    expect(radios).to_have_count(3)
    radios.nth(1).focus()
    page.keyboard.press("Tab")
    expect(first).to_be_focused()
    page.keyboard.press("Shift+Tab")
    expect(radios.nth(1)).to_be_focused()


def test_drawer_inline_temporary_first_tab_from_paper_focuses_first_element(page):
    drawer, _, container = _scoped_drawer(TextInput(label="First"), TextInput(label="Last"), open=True)
    serve_component(page, container)

    paper = page.locator(".MuiDrawer-paper")
    inputs = paper.locator("input")
    expect(inputs).to_have_count(2)
    paper.focus()
    page.keyboard.press("Tab")
    expect(inputs.nth(0)).to_be_focused()
    paper.focus()
    page.keyboard.press("Shift+Tab")
    expect(inputs.nth(1)).to_be_focused()


def test_drawer_inline_temporary_does_not_grow_parent(page):
    def height(with_drawer):
        objects = [Column("a\n\nb\n\nc", css_classes=["body"])]
        if with_drawer:
            objects.append(Drawer("Content", inline=True, variant="temporary", open=True))
        return Column(*objects, width=400, css_classes=["parent"])

    serve_component(page, height(False))
    expect(page.locator(".parent")).to_be_visible()
    expected = page.locator(".parent").bounding_box()["height"]

    serve_component(page, height(True))
    expect(page.locator(".MuiDrawer-paper")).to_be_visible()
    wait_until(lambda: abs(page.locator(".parent").bounding_box()["height"] - expected) < 1, page)


def test_drawer_inline_temporary_open_on_first_render_closes_on_escape(page):
    drawer, _, container = _scoped_drawer(TextInput(label="Name"), open=True)
    serve_component(page, container)

    paper = page.locator(".MuiDrawer-paper")
    expect(paper).to_have_count(1)
    paper.locator("input").click()
    page.keyboard.press("Escape")

    expect(paper).to_have_count(0)
    wait_until(lambda: not drawer.open, page)
