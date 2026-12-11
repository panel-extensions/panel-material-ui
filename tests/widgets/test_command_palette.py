import pytest

from panel_material_ui.widgets import CommandPalette
from panel_material_ui.widgets.command_palette import (
    LOCALE_TEXT,
    _normalize_chords,
    _normalize_keys,
)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (None, []),
        ("", []),
        ("  ", []),
        ("+", ["+"]),
        ("Mod+K", ["Mod", "K"]),
        ("Mod+Shift+Z", ["Mod", "Shift", "Z"]),
        ("Mod++", ["Mod", "+"]),
        (["Mod", "S"], ["Mod", "S"]),
        ([" Mod ", "", "K"], ["Mod", "K"]),
    ],
)
def test_normalize_keys(raw, expected):
    assert _normalize_keys(raw) == expected


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (None, []),
        ("Mod+K", [["Mod", "K"]]),
        (["Mod", "K"], [["Mod", "K"]]),
        (["Mod", "+"], [["Mod", "+"]]),
        (["Mod+Shift+Z", "Ctrl+Y"], [["Mod", "Shift", "Z"], ["Ctrl", "Y"]]),
        ([["Mod", "Shift", "Z"], ["Ctrl", "Y"]], [["Mod", "Shift", "Z"], ["Ctrl", "Y"]]),
        ([["Mod", "Z"], []], [["Mod", "Z"]]),
    ],
)
def test_normalize_chords(raw, expected):
    assert _normalize_chords(raw) == expected


def test_command_palette_serializes_items_and_preserves_extra_keys(document, comm):
    items = [
        {
            "id": "save",
            "label": "Save document",
            "description": "Write current state",
            "icon": "save",
            "shortcut": "Mod+S",
            "group": "Actions",
            "keywords": ["persist", "store"],
            "hint": "Quick",
            "payload": {"secret": 42},
        },
        {
            "id": "disabled_cmd",
            "label": "Archive",
            "disabled": True,
        },
        "Plain string command",
    ]
    palette = CommandPalette(items=items, shortcut="Mod+P")
    model = palette.get_root(document, comm=comm)

    assert model.data.shortcut == ["Mod", "P"]
    assert model.data.items == [
        {
            "id": "save",
            "label": "Save document",
            "description": "Write current state",
            "icon": "save",
            "shortcut": [["Mod", "S"]],
            "group": "Actions",
            "keywords": "persist store",
            "hint": "Quick",
        },
        {
            "id": "disabled_cmd",
            "label": "Archive",
            "disabled": True,
        },
        {"label": "Plain string command"},
    ]
    # Private app keys are never sent to the browser
    assert "payload" not in model.data.items[0]


def test_command_palette_select_validates_and_invokes_callbacks():
    clicked = []
    items = [
        {"id": "open", "label": "Open", "extra": 1},
        {"id": "locked", "label": "Locked", "disabled": True},
        "Plain",
    ]
    palette = CommandPalette(items=items, on_click=clicked.append)

    palette._handle_msg({"type": "select", "index": 0, "id": "open", "label": "Open"})
    assert palette.value == items[0]
    assert clicked == [items[0]]

    # Clicking the same command again still invokes on_click
    palette._handle_msg({"type": "select", "index": 0, "id": "open", "label": "Open"})
    assert len(clicked) == 2

    # Selecting a plain string item works
    palette._handle_msg({"type": "select", "index": 2, "label": "Plain"})
    assert palette.value == "Plain"
    assert clicked[-1] == "Plain"

    # Disabled, out-of-range, bool, mismatched id, and disabled widget messages are ignored
    before = len(clicked)
    palette._handle_msg({"type": "select", "index": 1, "id": "locked", "label": "Locked"})
    palette._handle_msg({"type": "select", "index": -1, "label": "Plain"})
    palette._handle_msg({"type": "select", "index": 99, "label": "Plain"})
    palette._handle_msg({"type": "select", "index": True, "label": "Plain"})
    palette._handle_msg({"type": "select", "index": 0, "id": "wrong", "label": "Open"})
    palette._handle_msg({"type": "select", "index": 0, "label": "Open"})
    palette._handle_msg({"type": "select", "index": 0, "id": "open"})
    palette._handle_msg({"type": "select", "index": 2, "id": "open", "label": "Plain"})
    assert len(clicked) == before

    palette.disabled = True
    palette._handle_msg({"type": "select", "index": 0, "id": "open", "label": "Open"})
    assert len(clicked) == before

    palette.disabled = False
    palette.remove_on_click(clicked.append)
    palette._handle_msg({"type": "select", "index": 0, "id": "open", "label": "Open"})
    assert len(clicked) == before


@pytest.mark.parametrize(
    ("shown", "current"),
    [
        (["Save", "Delete workspace"], ["Delete workspace", "Save"]),
        ([{"label": "Save"}, {"label": "Delete workspace"}], [{"label": "Delete workspace"}, {"label": "Save"}]),
    ],
)
def test_command_palette_select_ignores_index_from_a_replaced_list(shown, current):
    clicked = []
    palette = CommandPalette(items=shown, on_click=clicked.append)
    # The browser still shows `shown` when on_open replaces the items.
    palette.items = current
    palette._handle_msg({"type": "select", "index": 0, "label": "Save"})
    assert clicked == []
    assert palette.value is None

    palette._handle_msg({"type": "select", "index": 1, "label": "Save"})
    assert clicked == [current[1]]


def test_command_palette_query_item_runs_on_query():
    queries = []
    palette = CommandPalette(on_query=queries.append)

    # Ignored until query_label is set
    palette._handle_msg({"type": "query", "query": "revenue by region"})
    assert queries == []

    palette.query_label = "Ask the assistant"
    palette._handle_msg({"type": "query", "query": "  revenue by region "})
    palette._handle_msg({"type": "query", "query": "   "})
    palette._handle_msg({"type": "query", "query": 3})
    assert queries == ["revenue by region"]
    assert palette.value is None

    palette.remove_on_query(queries.append)
    palette._handle_msg({"type": "query", "query": "again"})
    assert queries == ["revenue by region"]


def test_command_palette_locale_text(document, comm):
    palette = CommandPalette(locale_text={"commands": "Befehle"})
    model = palette.get_root(document, comm=comm)
    assert model.data.locale_text == {**LOCALE_TEXT, "commands": "Befehle"}

    palette.locale_text = {}
    assert model.data.locale_text == LOCALE_TEXT


def test_command_palette_on_open_updates_items():
    calls = []

    def loader():
        calls.append("open")
        return [{"id": "fresh", "label": "Fresh command"}]

    palette = CommandPalette(on_open=loader)
    assert palette.items == []

    palette._handle_msg({"type": "open"})
    assert calls == ["open"]
    assert palette.items == [{"id": "fresh", "label": "Fresh command"}]

    palette.remove_on_open(loader)
    palette._handle_msg({"type": "open"})
    assert calls == ["open"]


def test_command_palette_opening_runs_on_open_once():
    calls = []
    palette = CommandPalette(on_open=lambda: calls.append("sync"))
    palette.open = True
    assert calls == ["sync"]
    palette.open = True
    assert calls == ["sync"]
    palette.open = False
    assert calls == ["sync"]


def test_command_palette_on_open_errors_are_logged(caplog):
    def broken():
        raise RuntimeError("boom")

    palette = CommandPalette(on_open=broken, items=["Kept"])
    palette._handle_msg({"type": "open"})
    assert palette.items == ["Kept"]
    assert "boom" in caplog.text


def test_command_palette_shortcuts_register_and_dispatch(document, comm):
    global_events = []
    save_events = []

    palette = CommandPalette(
        shortcuts=[
            {"label": "Display only", "keys": ["Mod", "\\"], "group": "Navigation"},
            {"id": "refresh", "label": "Refresh", "keys": "R", "group": "Viewing"},
            {"id": "off", "label": "Disabled", "keys": "D", "disabled": True},
        ],
        on_shortcut=global_events.append,
    )
    shortcut_id = palette.register_shortcut("Mod+S", "Save", save_events.append, id="save", group="Editing")
    assert shortcut_id == "save"

    model = palette.get_root(document, comm=comm)
    assert [s["keys"] for s in model.data.shortcuts] == [[["Mod", "\\"]], [["R"]], [["D"]], [["Mod", "S"]]]

    palette._handle_msg({"type": "shortcut", "id": "save"})
    assert len(save_events) == 1
    assert save_events[0]["id"] == "save"
    assert len(global_events) == 1

    palette._handle_msg({"type": "shortcut", "id": "refresh"})
    assert len(save_events) == 1
    assert len(global_events) == 2
    assert global_events[1]["id"] == "refresh"

    # Disabled or unknown shortcut IDs are ignored
    palette._handle_msg({"type": "shortcut", "id": "off"})
    palette._handle_msg({"type": "shortcut", "id": "nonexistent"})
    assert len(global_events) == 2

    palette.unregister_shortcut("save")
    assert all(s.get("id") != "save" for s in palette.shortcuts)
    palette._handle_msg({"type": "shortcut", "id": "save"})
    assert len(save_events) == 1

    with pytest.raises(ValueError, match="empty"):
        palette.register_shortcut("", "Bad")


def test_command_palette_shortcut_alternative_chords(document, comm):
    events = []
    palette = CommandPalette()
    shortcut_id = palette.register_shortcut(["Mod+Shift+Z", "Ctrl+Y"], "Redo", events.append)
    assert shortcut_id == "Mod+Shift+Z"
    assert palette.shortcuts[0]["keys"] == [["Mod", "Shift", "Z"], ["Ctrl", "Y"]]

    model = palette.get_root(document, comm=comm)
    assert model.data.shortcuts[0]["keys"] == [["Mod", "Shift", "Z"], ["Ctrl", "Y"]]

    palette._handle_msg({"type": "shortcut", "id": shortcut_id})
    assert len(events) == 1


def test_command_palette_drops_callbacks_of_removed_shortcuts():
    old, new = [], []
    palette = CommandPalette()
    palette.register_shortcut("R", "Refresh", old.append, id="refresh")

    # Reassigning shortcuts directly drops the callback of the removed id
    palette.shortcuts = []
    palette.shortcuts = [{"id": "refresh", "label": "Refresh", "keys": "R"}]
    palette._handle_msg({"type": "shortcut", "id": "refresh"})
    assert old == []

    # Registering the same id again replaces its callback
    palette.register_shortcut("R", "Refresh", old.append, id="refresh")
    palette.register_shortcut("R", "Refresh", new.append, id="refresh")
    palette._handle_msg({"type": "shortcut", "id": "refresh"})
    assert old == []
    assert len(new) == 1
