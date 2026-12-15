import re

import pytest

pytest.importorskip('playwright')

from panel.layout import Column
from panel.pane import HTML, Markdown
from panel.tests.util import serve_component, wait_until
from playwright.sync_api import expect

from panel_material_ui.layout import Backdrop, Dialog, Popup, Row
from panel_material_ui.layout import Column as MuiColumn
from panel_material_ui.template import Page
from panel_material_ui.widgets import AutocompleteInput, Button, TextAreaInput, TextInput

pytestmark = pytest.mark.ui

def test_dialog_basic(page):
    content = Column("Dialog Content")
    widget = Dialog(
        title="Test Dialog",
        objects=[content],
        open=True
    )
    serve_component(page, widget)

    # Check dialog structure
    dialog = page.locator('.MuiDialog-root')
    expect(dialog).to_have_count(1)

    # Check title
    title = page.locator('.MuiDialogTitle-root')
    expect(title).to_contain_text("Test Dialog")

    # Check content
    content = page.locator('.MuiDialogContent-root')
    expect(content).to_contain_text("Dialog Content")

def test_dialog_visibility(page):
    content = Column("Dialog Content")
    widget = Dialog(
        title="Test Dialog",
        objects=[content],
        open=False
    )
    serve_component(page, widget)

    # Initially not visible
    dialog = page.locator('.MuiDialog-root')
    expect(dialog).to_have_count(0)

    # Show dialog
    widget.open = True
    expect(dialog).to_have_count(1)

def test_dialog_full_screen(page):
    content = Column("Dialog Content")
    widget = Dialog(
        title="Test Dialog",
        objects=[content],
        open=True,
        full_screen=True
    )
    serve_component(page, widget)

    dialog_paper = page.locator('.MuiDialog-paperFullScreen')
    expect(dialog_paper).to_have_count(1)

def test_dialog_nested_components(page):
    button = Button(label="Click Me")
    widget = Dialog(
        title="Test Dialog",
        objects=[button],
        open=True
    )
    serve_component(page, widget)

    # Check if button is interactive
    page.click('button')
    wait_until(lambda: button.clicks == 1, page)

def test_dialog_multiple_objects(page):
    content1 = Column("Content 1")
    content2 = Column("Content 2")
    widget = Dialog(
        title="Test Dialog",
        objects=[content1, content2],
        open=True
    )
    serve_component(page, widget)

    content = page.locator('.MuiDialogContent-root')
    expect(content).to_contain_text("Content 1")
    expect(content).to_contain_text("Content 2")

def test_dialog_scroll_paper(page):
    # Create content that would cause scrolling
    long_content = Column("<br>".join(["Content"] * 50))
    widget = Dialog(
        title="Test Dialog",
        objects=[long_content],
        open=True
    )
    serve_component(page, widget)

    dialog = page.locator('.MuiDialog-scrollPaper')
    expect(dialog).to_have_count(1)

def test_dialog_scroll_body(page):
    long_content = Column("<br>".join(["Content"] * 50))
    widget = Dialog(
        title="Test Dialog",
        objects=[long_content],
        open=True,
        scroll="body"
    )
    serve_component(page, widget)

    dialog = page.locator('.MuiDialog-scrollBody')
    expect(dialog).to_have_count(1)

@pytest.mark.parametrize('max_width', ['xs', 'sm', 'md', 'lg', 'xl'])
def test_dialog_max_width(page, max_width):
    content = Column("Dialog Content")
    widget = Dialog(
        title="Test Dialog",
        objects=[content],
        open=True,
        width_option=max_width
    )
    serve_component(page, widget)

    dialog_paper = page.locator(f'.MuiDialog-paperWidth{max_width.capitalize()}')
    expect(dialog_paper).to_have_count(1)

def test_dialog_custom_styling(page):
    content = Column("Dialog Content")
    widget = Dialog(
        title="Test Dialog",
        objects=[content],
        open=True,
        sx={'backgroundColor': 'rgb(0, 0, 255)'}
    )
    serve_component(page, widget)

    dialog = page.locator('.MuiDialog-root')
    expect(dialog).to_have_css('background-color', 'rgb(0, 0, 255)')

def test_dialog_focus_on_each_open(page):
    first = TextInput(label="First")
    second = TextInput(label="Second")
    dialog = Dialog(Column(TextInput(disabled=True), first, second), title="Edit", show_close_button=True)
    opener = Button(label="Edit", on_click=lambda _: dialog.param.update(open=True))
    serve_component(page, MuiColumn(opener, dialog))

    button = page.get_by_role("button", name="Edit")
    for close in ("Escape", "Close"):
        button.click()
        paper = page.get_by_role("dialog", name="Edit")
        expect(paper.get_by_role("textbox", name="First")).to_be_focused()
        paper.get_by_role("textbox", name="Second").focus()
        if close == "Escape":
            page.keyboard.press(close)
        else:
            paper.get_by_role("button", name="close").click()
        expect(paper).to_have_count(0)
        expect(button).to_be_focused()


@pytest.mark.parametrize("interaction", ["click", "keydown", None])
def test_dialog_late_field_focus(page, interaction):
    """Only move focus to a late field if the user hasn't interacted yet."""
    page.clock.install()
    dialog = Dialog("Loading", title="Edit")
    serve_component(page, dialog)
    dialog.open = True
    paper = page.get_by_role("dialog", name="Edit")
    expect(paper).to_be_focused()
    if interaction == "click":
        page.get_by_text("Loading").click()
    elif interaction == "keydown":
        page.keyboard.press("ArrowDown")
    else:
        page.clock.run_for(1100)

    dialog.append(TextInput(label="Name"))
    field = paper.get_by_role("textbox", name="Name")
    expect(field).to_be_visible()
    page.clock.run_for(2100)
    expect(paper if interaction else field).to_be_focused()


def test_dialog_skips_ace_input(page):
    """Ace's internal textarea isn't a form field."""
    content = HTML('<textarea class="ace_text-input"></textarea><textarea aria-label="Notes"></textarea>')
    serve_component(page, Dialog(content, open=True))
    expect(page.get_by_role("textbox", name="Notes")).to_be_focused()


def test_dialog_initial_focus_on_action(page):
    cancel = Button(label="Cancel", css_classes=["cancel"])
    dialog = Dialog(TextInput(), actions=[cancel], label="Rename", initial_focus="cancel", open=True)
    serve_component(page, dialog)

    paper = page.get_by_role("dialog", name="Rename")
    expect(paper.get_by_role("button", name="Cancel")).to_be_focused()


def test_dialog_initial_focus_paper(page):
    dialog = Dialog(TextInput(), initial_focus="paper", open=True)
    serve_component(page, dialog)

    expect(page.get_by_role("textbox")).to_be_visible()
    expect(page.get_by_role("dialog")).to_be_focused()
    page.keyboard.press("Escape")
    wait_until(lambda: not dialog.open, page)


def test_dialog_change_primary_action(page):
    dialog = Dialog(TextInput(), open=True)
    serve_component(page, dialog)

    field = page.get_by_role("textbox")
    expect(field).to_be_focused()
    save = Button(label="Save")
    dialog.primary_action = save
    expect(page.get_by_role("button", name="Save")).to_be_visible()
    field.press("Enter")
    wait_until(lambda: save.clicks == 1, page)
    dialog.primary_action = None
    expect(page.locator(".MuiDialogActions-root")).to_have_count(0)


def test_dialog_primary_action(page):
    name = TextInput(label="Name")
    save = Button(label="Save", disabled=True)
    cancel = Button(label="Cancel")
    dialog = Dialog(Column(name, TextAreaInput(label="Notes")), actions=[cancel], primary_action=save, open=True)
    saved = []
    save.on_click(lambda _: saved.append(name.value))
    serve_component(page, dialog)

    field = page.get_by_role("textbox", name="Name")
    button = page.get_by_role("button", name="Save")
    expect(button).to_be_disabled()
    field.press("Enter")
    save.param.update(disabled=False, visible=False)
    expect(button).to_be_hidden()
    field.press("Enter")
    save.visible = True
    expect(button).to_be_visible()
    expect(button).to_be_enabled()
    notes = page.get_by_role("textbox", name="Notes")
    notes.press("Enter")
    expect(notes).to_have_value("\n")
    field.focus()
    field.evaluate("""el => el.dispatchEvent(new KeyboardEvent('keydown', {
        key: 'Enter', isComposing: true, bubbles: true, composed: true
    }))""")
    field.fill("New name")
    field.press("Enter")
    wait_until(lambda: bool(saved), page)
    assert saved == ["New name"]
    assert cancel.clicks == 0


def test_dialog_enter_selects_autocomplete_option(page):
    city = AutocompleteInput(label="City", options=["London", "Paris"])
    save = Button(label="Save")
    serve_component(page, Dialog(city, primary_action=save, open=True))

    field = page.get_by_role("combobox")
    # With the menu closed, the combobox doesn't prevent the Enter event.
    field.press("Enter")
    field.fill("Lon")
    expect(page.get_by_role("option", name="London")).to_be_visible()
    field.press("Enter")
    wait_until(lambda: city.value == "London", page)
    expect(field).to_have_value("London")
    assert save.clicks == 0


def test_dialog_enter_only_activates_innermost_action(page):
    confirm = Button(label="Confirm", disabled=True)
    inner = Dialog(TextInput(label="Name"), title="Rename", primary_action=confirm)
    opener = Button(label="Rename", on_click=lambda _: inner.param.update(open=True))
    save = Button(label="Save")
    outer = Dialog(opener, inner, title="Edit", primary_action=save, open=True)
    serve_component(page, outer)

    page.get_by_role("button", name="Rename").click()
    field = page.get_by_role("dialog", name="Rename").get_by_role("textbox")
    field.press("Enter")
    confirm.disabled = False
    expect(page.get_by_role("button", name="Confirm")).to_be_enabled()
    field.press("Enter")
    wait_until(lambda: confirm.clicks == 1, page)
    assert save.clicks == 0


def test_dialog_actions_footer(page):
    cancel = Button(label="Cancel", variant="text")
    save = Button(label="Save")
    widget = Dialog("Dialog Content", title="Test Dialog", actions=[cancel, save], open=True)
    serve_component(page, widget)

    actions = page.locator('.MuiDialogActions-root')
    expect(actions).to_have_count(1)
    expect(actions).to_contain_text("Cancel")
    expect(actions).to_contain_text("Save")
    expect(page.locator('.MuiDialogContent-root')).not_to_contain_text("Save")

    save_box = actions.locator('button', has_text="Save").bounding_box()
    cancel_box = actions.locator('button', has_text="Cancel").bounding_box()
    paper_box = page.locator('.MuiDialog-paper').bounding_box()
    assert cancel_box['x'] < save_box['x']
    assert abs(paper_box['x'] + paper_box['width'] - (save_box['x'] + save_box['width']) - 20) <= 1

    actions.locator('button', has_text="Save").click()
    wait_until(lambda: save.clicks == 1, page)

def test_dialog_no_actions_footer_by_default(page):
    widget = Dialog("Dialog Content", title="Test Dialog", open=True)
    serve_component(page, widget)

    expect(page.locator('.MuiDialogContent-root')).to_have_count(1)
    expect(page.locator('.MuiDialogActions-root')).to_have_count(0)

def test_dialog_actions_stay_visible_when_scrolling(page):
    long_content = Column("<br>".join(["Content"] * 100))
    widget = Dialog(long_content, title="Test Dialog", actions=[Button(label="OK")], open=True)
    serve_component(page, widget)

    actions = page.locator('.MuiDialogActions-root')
    expect(actions).to_be_in_viewport()
    expect(actions).to_have_css('border-top-width', '1px')

def test_dialog_no_dividers_without_overflow(page):
    widget = Dialog("Short content", title="Test Dialog", actions=[Button(label="OK")], open=True)
    serve_component(page, widget)

    expect(page.locator('.MuiDialogActions-root')).to_have_css('border-top-width', '0px')

def test_dialog_close_button_aligned_with_title(page):
    widget = Dialog("Dialog Content", title="Test Dialog", show_close_button=True, open=True)
    serve_component(page, widget)

    title_box = page.locator('.MuiDialogTitle-root').bounding_box()
    close = page.locator('button[aria-label="close"]')
    close_box = close.bounding_box()
    title_center = title_box['y'] + title_box['height'] / 2
    close_center = close_box['y'] + close_box['height'] / 2
    assert abs(title_center - close_center) <= 2
    paper_box = page.locator('.MuiDialog-paper').bounding_box()
    assert abs(paper_box['x'] + paper_box['width'] - (close_box['x'] + close_box['width']) - 8) <= 1

    close.click()
    expect(page.locator('.MuiDialog-root')).to_have_count(0)
    wait_until(lambda: widget.open is False, page)

def test_dialog_title_variant_default(page):
    widget = Dialog("Dialog Content", title="Test Dialog", open=True)
    serve_component(page, widget)

    expect(page.locator('.MuiDialogTitle-root')).to_have_class(re.compile('MuiTypography-h5'))

def test_dialog_escape_closes(page):
    widget = Dialog("Dialog Content", title="Test Dialog", open=True)
    serve_component(page, widget)

    expect(page.locator('.MuiDialog-paper')).to_have_count(1)
    page.keyboard.press("Escape")
    expect(page.locator('.MuiDialog-root')).to_have_count(0)
    wait_until(lambda: widget.open is False, page)

def test_dialog_escape_disabled(page):
    widget = Dialog("Dialog Content", title="Test Dialog", close_on_escape=False, open=True)
    serve_component(page, widget)

    expect(page.locator('.MuiDialog-paper')).to_have_count(1)
    page.keyboard.press("Escape")
    page.wait_for_timeout(300)
    expect(page.locator('.MuiDialog-paper')).to_have_count(1)
    assert widget.open is True

def test_dialog_backdrop_click(page):
    widget = Dialog("Dialog Content", title="Test Dialog", open=True)
    serve_component(page, widget)

    page.mouse.click(5, 5)
    page.wait_for_timeout(300)
    expect(page.locator('.MuiDialog-paper')).to_have_count(1)

    widget.close_on_click = True
    page.mouse.click(5, 5)
    expect(page.locator('.MuiDialog-root')).to_have_count(0)
    wait_until(lambda: widget.open is False, page)

def test_dialog_min_width(page):
    widget = Dialog("Hi", title="T", open=True)
    serve_component(page, widget)

    assert page.locator('.MuiDialog-paper').bounding_box()['width'] >= 360

def test_dialog_small_screen_margins(page):
    page.set_viewport_size({"width": 390, "height": 760})
    widget = Dialog("Dialog Content", title="Test Dialog", open=True)
    serve_component(page, widget)

    box = page.locator('.MuiDialog-paper').bounding_box()
    assert box['x'] == 16
    assert box['width'] == 390 - 32

def test_dialog_title_aligned_with_content(page):
    # Panel children carry a 10px horizontal margin, so with the content's
    # 10px padding their text lines up with the title's 20px inset.
    widget = Dialog(Markdown("Dialog Content"), title="Test Dialog", open=True)
    serve_component(page, widget)

    title_x = page.locator('.MuiDialogTitle-root').evaluate(
        "e => { const r = document.createRange(); r.selectNodeContents(e); return r.getBoundingClientRect().x }"
    )
    content_x = page.locator('.MuiDialogContent-root p').bounding_box()['x']
    paper_x = page.locator('.MuiDialog-paper').bounding_box()['x']
    assert abs(title_x - paper_x - 20) <= 1
    assert abs(content_x - paper_x - 20) <= 1

def test_dialog_dividers_follow_swapped_objects(page):
    # Full screen fixes the content's size, so only the children's own
    # resizes reveal that it starts to overflow.
    small = Column("Short", height=50)
    widget = Dialog(small, title="Test Dialog", actions=[Button(label="OK")], full_screen=True, open=True)
    serve_component(page, widget)

    actions = page.locator('.MuiDialogActions-root')
    expect(actions).to_have_css('border-top-width', '0px')

    replacement = Column("Replacement", height=50)
    widget.objects = [replacement]
    expect(page.locator('.MuiDialogContent-root')).to_contain_text("Replacement")
    expect(actions).to_have_css('border-top-width', '0px')

    replacement.height = 3000
    expect(actions).to_have_css('border-top-width', '1px')


def _row_buttons(page):
    first = page.locator('button', has_text="Button 1")
    second = page.locator('button', has_text="Button 2")
    expect(first).to_be_visible()
    return first, second

@pytest.mark.parametrize('overlay', [Dialog, Popup, Backdrop])
@pytest.mark.parametrize('open', [False, True])
def test_overlay_does_not_take_space_in_row(page, overlay, open):
    wide = Button(label="Wide", width=800)
    first = Button(label="Button 1", sizing_mode="stretch_width")
    second = Button(label="Button 2", sizing_mode="stretch_width")
    widget = Row(first, second, overlay(wide, open=open, sizing_mode="stretch_width"), width=500)
    serve_component(page, widget)

    first, second = _row_buttons(page)
    wait_until(lambda: second.bounding_box()['x'] + second.bounding_box()['width'] > 450, page)
    first_box, second_box = first.bounding_box(), second.bounding_box()
    assert first_box['x'] >= 0
    assert second_box['x'] + second_box['width'] <= 500
    assert abs(first_box['width'] - second_box['width']) <= 1
    assert first_box['width'] > 200

def test_dialog_objects_do_not_widen_sidebar(page):
    first = Button(label="Button 1", sizing_mode="stretch_width")
    second = Button(label="Button 2", sizing_mode="stretch_width")
    dialog = Dialog(Button(label="Wide", width=800), sizing_mode="stretch_width")
    sidebar = MuiColumn(Row(first, second), dialog)
    serve_component(page, Page(sidebar=[sidebar], sidebar_width=300))

    first, second = _row_buttons(page)
    second_box = second.bounding_box()
    assert second_box['x'] + second_box['width'] <= 300

    dialog.open = True
    expect(page.locator('.MuiDialog-paper')).to_be_visible()
    second_box = second.bounding_box()
    assert second_box['x'] + second_box['width'] <= 300

def test_dialog_sizing_mode_stretches_paper(page):
    widget = Dialog("Content", sizing_mode="stretch_width", open=True)
    serve_component(page, widget)

    expect(page.locator('.MuiDialog-paper')).to_have_class(re.compile('MuiDialog-paperFullWidth'))

def test_dialog_stretch_object_stretches_paper(page):
    widget = Dialog(Button(label="Stretch", sizing_mode="stretch_width"), open=True)
    serve_component(page, widget)

    expect(page.locator('.MuiDialog-paper')).to_have_class(re.compile('MuiDialog-paperFullWidth'))

def test_dialog_sizing_mode_update_stretches_paper(page):
    widget = Dialog("Content", open=True)
    serve_component(page, widget)

    paper = page.locator('.MuiDialog-paper')
    expect(paper).to_be_visible()
    expect(paper).not_to_have_class(re.compile('MuiDialog-paperFullWidth'))

    widget.sizing_mode = "stretch_width"
    expect(paper).to_have_class(re.compile('MuiDialog-paperFullWidth'))
