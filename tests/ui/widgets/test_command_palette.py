import pytest

pytest.importorskip("playwright")

from panel.tests.util import serve_component, wait_until
from panel_material_ui import Column, Page
from panel_material_ui.widgets import CommandPalette, TextInput
from playwright.sync_api import expect

pytestmark = pytest.mark.ui


SAMPLE_ITEMS = [
    {
        "id": "dash:sales",
        "label": "Sales Overview",
        "description": "Quarterly revenue and margin",
        "icon": "dashboard",
        "group": "Navigation",
        "hint": "Open",
    },
    {
        "id": "action:disabled",
        "label": "Delete Workspace",
        "description": "Requires admin role",
        "icon": "delete",
        "group": "Actions",
        "disabled": True,
    },
    {
        "id": "action:save",
        "label": "Save Document",
        "description": "Persist unsaved edits",
        "icon": "save",
        "group": "Actions",
        "shortcut": ["Mod", "S"],
        "keywords": ["write", "commit"],
        "custom_meta": "kept-in-python",
    },
    {
        "id": "action:theme",
        "label": "Toggle Dark Mode",
        "description": "Switch light and dark palettes",
        "icon": "dark_mode",
        "group": "Actions",
    },
]


def test_command_palette_open_fuzzy_search_and_select(page):
    clicked = []
    palette = CommandPalette(
        items=SAMPLE_ITEMS,
        placeholder="Jump to command...",
        on_click=clicked.append,
    )
    serve_component(page, palette)

    trigger = page.locator(".pmui-command-palette-trigger")
    expect(trigger).to_be_visible()
    expect(trigger).to_contain_text("Jump to command...")

    trigger.click()
    dialog = page.locator(".pmui-command-palette-dialog")
    expect(dialog).to_be_visible()
    wait_until(lambda: palette.open is True, page)

    # Group headers rendered in first-seen order
    expect(dialog.get_by_text("Navigation", exact=True)).to_be_visible()
    expect(dialog.get_by_text("Actions", exact=True)).to_be_visible()

    options = dialog.get_by_role("option")
    expect(options).to_have_count(4)
    expect(options.nth(0)).to_have_attribute("aria-selected", "true")
    expect(options.nth(1)).to_have_attribute("aria-disabled", "true")

    # Clicking a disabled option does not run or close; the select at the end checks nothing was sent
    options.nth(1).click(force=True)
    expect(dialog).to_be_visible()

    # ArrowDown skips disabled item (index 1) and lands on Save Document (index 2)
    combobox = dialog.get_by_role("combobox")
    combobox.press("ArrowDown")
    expect(options.nth(2)).to_have_attribute("aria-selected", "true")

    # Fuzzy subsequence search matches "Save Document" via "sve" and highlights text
    combobox.fill("sve")
    expect(options).to_have_count(1)
    expect(options.first).to_contain_text("Save Document")
    expect(options.first.locator("mark").first).to_be_visible()

    # Word-initial acronym search matches "Toggle Dark Mode" via "tdm"
    combobox.fill("tdm")
    expect(options).to_have_count(1)
    expect(options.first).to_contain_text("Toggle Dark Mode")
    expect(options.first.locator("mark")).to_have_count(3)

    # Keyword search works too
    combobox.fill("commit")
    expect(options).to_have_count(1)
    expect(options.first).to_contain_text("Save Document")

    # Non-matching query shows empty_text
    combobox.fill("zzzz-no-match")
    expect(options).to_have_count(0)
    expect(dialog.get_by_text("No matching commands")).to_be_visible()

    # Select via Enter closes dialog and sends original item (with Python-only keys)
    combobox.fill("save")
    expect(options).to_have_count(1)
    combobox.press("Enter")

    expect(dialog).to_have_count(0)
    wait_until(lambda: palette.open is False, page)
    wait_until(lambda: len(clicked) >= 1, page)
    assert len(clicked) == 1
    assert clicked[0]["id"] == "action:save"
    assert clicked[0]["custom_meta"] == "kept-in-python"
    assert palette.value == clicked[0]


def test_command_palette_global_shortcut_and_standalone_shortcuts(page):
    fired = []
    save_fired = []
    palette = CommandPalette(
        items=[{"id": "one", "label": "First Action"}],
        shortcuts=[
            {"id": "refresh", "label": "Refresh view", "keys": ["R"], "group": "Viewing"},
            {"id": "off", "label": "Disabled action", "keys": ["D"], "group": "Viewing", "disabled": True},
        ],
        show_trigger=False,
        on_shortcut=fired.append,
    )
    palette.register_shortcut("Mod+S", "Save work", save_fired.append, id="save", group="Editing")
    palette.register_shortcut(["Mod+Shift+Z", "Ctrl+Y"], "Redo", id="redo", group="Editing")
    text_input = TextInput(label="Notes")
    serve_component(page, Column(text_input, palette))

    # Headless palette renders no trigger button
    expect(page.locator(".pmui-command-palette-trigger")).to_have_count(0)

    # Standalone single-key shortcut fires outside inputs
    page.keyboard.press("r")
    wait_until(lambda: len(fired) == 1 and fired[0]["id"] == "refresh", page)

    # Standalone modifier shortcut fires and runs both specific and general callbacks
    page.keyboard.press("ControlOrMeta+s")
    wait_until(lambda: len(save_fired) == 1 and save_fired[0]["id"] == "save", page)
    wait_until(lambda: len(fired) == 2, page)

    # Either chord of a shortcut with alternatives fires it
    page.keyboard.press("ControlOrMeta+Shift+z")
    wait_until(lambda: len(fired) == 3 and fired[-1]["id"] == "redo", page)
    page.keyboard.press("Control+y")
    wait_until(lambda: len(fired) == 4 and fired[-1]["id"] == "redo", page)

    # Disabled shortcut is ignored: the refresh sent after it is the next event
    page.keyboard.press("d")
    page.keyboard.press("r")
    wait_until(lambda: len(fired) >= 5, page)
    assert [f["id"] for f in fired[4:]] == ["refresh"]

    # Typing inside a TextInput does NOT trigger standalone shortcuts
    input_el = page.locator("input").first
    input_el.click()
    page.keyboard.press("r")
    expect(input_el).to_have_value("r")
    page.locator("body").click()
    page.keyboard.press("r")
    wait_until(lambda: len(fired) >= 6, page)
    assert len(fired) == 6

    # Global open shortcut (Mod+K) still opens the palette even from inside an input
    input_el.click()
    page.keyboard.press("ControlOrMeta+k")
    dialog = page.locator(".pmui-command-palette-dialog")
    expect(dialog).to_be_visible()
    expect(dialog.get_by_text("First Action")).to_be_visible()

    # Escape closes the palette
    page.keyboard.press("Escape")
    expect(dialog).to_have_count(0)

    # '?' outside inputs opens keyboard shortcuts help view
    page.locator("body").click()
    page.keyboard.press("?")
    expect(dialog).to_be_visible()
    expect(dialog.get_by_text("Keyboard shortcuts")).to_be_visible()
    expect(dialog.get_by_text("Refresh view")).to_be_visible()
    expect(dialog.get_by_text("Save work")).to_be_visible()

    page.keyboard.press("Escape")
    expect(dialog).to_have_count(0)


def test_command_palette_on_open_lazy_items_and_compact_trigger(page):
    palette = CommandPalette(
        compact=True,
        on_open=lambda: [{"id": "lazy", "label": "Loaded on open", "icon": "bolt"}],
    )
    serve_component(page, palette)

    trigger = page.locator(".pmui-command-palette-trigger")
    expect(trigger).to_be_visible()
    trigger.click()

    dialog = page.locator(".pmui-command-palette-dialog")
    expect(dialog).to_be_visible()
    expect(dialog.get_by_text("Loaded on open")).to_be_visible()


def test_command_palette_programmatic_open_runs_on_open_in_dark_theme(page):
    opened = []
    palette = CommandPalette(
        items=[{"id": "ping", "label": "Ping"}],
        shortcuts=[{"label": "Open palette", "keys": ["Mod", "K"], "group": "General"}],
        on_open=lambda: opened.append(True),
    )
    app = Page(header=[palette], main=[], dark_theme=True)
    serve_component(page, app)

    palette.open = True
    dialog = page.locator(".pmui-command-palette-dialog")
    expect(dialog).to_be_visible()
    expect(dialog.get_by_text("Ping")).to_be_visible()
    assert opened == [True]

    # The dialog uses the dark palette: light text on a dark paper
    background = dialog.evaluate("el => getComputedStyle(el).backgroundColor")
    color = dialog.evaluate("el => getComputedStyle(el).color")
    channels = lambda css: [int(float(c)) for c in css[css.index("(") + 1:css.index(")")].split(",")[:3]]  # noqa: E731
    assert sum(channels(background)) / 3 < 128
    assert sum(channels(color)) / 3 > 192

    palette.open = False
    expect(dialog).to_have_count(0)


def test_command_palette_query_item(page):
    queries, clicked = [], []
    palette = CommandPalette(
        items=[{"id": "revenue", "label": "Revenue dashboard"}],
        query_label="Ask the assistant",
        on_query=queries.append,
        on_click=clicked.append,
    )
    serve_component(page, palette)

    page.locator(".pmui-command-palette-trigger").click()
    dialog = page.locator(".pmui-command-palette-dialog")
    combobox = dialog.get_by_role("combobox")
    options = dialog.get_by_role("option")

    # A short query that matches puts the query item last
    combobox.fill("revenue")
    expect(options).to_have_count(2)
    expect(options.nth(0)).to_contain_text("Revenue dashboard")
    expect(options.nth(1)).to_contain_text('Ask the assistant: \u201crevenue\u201d')

    # A sentence puts it first, and choosing it sends the query
    combobox.fill("revenue by region last year")
    expect(options.first).to_contain_text("Ask the assistant: \u201crevenue by region last year\u201d")
    combobox.press("Enter")
    expect(dialog).to_have_count(0)
    wait_until(lambda: queries == ["revenue by region last year"], page)
    assert clicked == []
    assert palette.value is None


def test_command_palette_ime_composition_does_not_select(page):
    """IME composition keystrokes must not navigate, close, or run commands (#895)."""
    clicked = []
    palette = CommandPalette(
        items=[{"label": "Open"}, {"label": "Open Recent"}],
        on_click=clicked.append,
    )
    serve_component(page, palette)

    page.locator(".pmui-command-palette-trigger").click()
    dialog = page.locator(".pmui-command-palette-dialog")
    expect(dialog).to_be_visible()
    box = dialog.get_by_role("combobox")
    options = dialog.get_by_role("option")

    box.fill("Op")
    expect(options).to_have_count(2)
    expect(options.nth(0)).to_have_attribute("aria-selected", "true")

    # Keystrokes during an active IME composition are left to the IME
    box.dispatch_event("compositionstart")
    box.dispatch_event("keydown", {"key": "ArrowDown", "isComposing": True, "keyCode": 229})
    expect(options.nth(0)).to_have_attribute("aria-selected", "true")
    box.dispatch_event("keydown", {"key": "Enter", "isComposing": True, "keyCode": 229})
    expect(dialog).to_be_visible()
    box.dispatch_event("keydown", {"key": "Enter"})
    expect(dialog).to_be_visible()
    box.dispatch_event("keydown", {"key": "Escape", "isComposing": True})
    expect(dialog).to_be_visible()
    box.dispatch_event("compositionend")

    # Safari can emit keyCode 229 for the confirming Enter right after compositionend
    box.dispatch_event("keydown", {"key": "Enter", "keyCode": 229})
    expect(dialog).to_be_visible()
    assert palette.open is True
    assert clicked == []

    # Normal Enter after composition finishes selects once
    box.press("Enter")
    expect(dialog).to_have_count(0)
    wait_until(lambda: palette.open is False, page)
    wait_until(lambda: len(clicked) == 1, page)
    assert clicked == [{"label": "Open"}]
