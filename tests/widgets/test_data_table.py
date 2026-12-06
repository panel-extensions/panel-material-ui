import asyncio
import datetime as dt

import pandas as pd
import panel as pn
import pytest

from panel_material_ui.widgets import DataTable
from panel_material_ui.widgets.data_table import KINDS, LOCALE_TEXT


@pytest.fixture
def table():
    table = DataTable(rows=[{"id": "a", "name": "A"}], columns=[{"key": "name", "label": "Name"}])
    events = []
    table.on_action(lambda row, action: events.append(("action", row, action)))
    table.on_click(lambda row: events.append(("click", row)))
    table.on_edit(lambda row, key, value: events.append(("edit", row, key, value)))
    return table, events


def _props(table):
    return table._process_param_change(table.param.values())


def test_messages_reach_their_callbacks(table):
    table, events = table

    table._handle_msg({"type": "action", "row": "a", "action": "open"})
    table._handle_msg({"type": "click", "row": "a"})
    table._handle_msg({"type": "edit", "row": "a", "key": "on", "value": False})

    assert events == [("action", "a", "open"), ("click", "a"), ("edit", "a", "on", False)]


def test_unknown_messages_are_ignored(table):
    table, events = table

    table._handle_msg({"type": "drag", "row": "a"})
    table._handle_msg("open")

    assert events == []


def test_a_row_id_reaches_python_as_text(table):
    table, events = table

    table._handle_msg({"type": "click", "row": 3})

    assert events == [("click", "3")]


async def test_a_callback_may_be_a_coroutine_function():
    table = DataTable()
    events = []

    async def on_click(row):
        events.append(row)

    table.on_click(on_click)
    table._handle_msg({"type": "click", "row": "a"})
    await asyncio.sleep(0.05)

    assert events == ["a"]


def test_it_stretches_and_has_no_margin_by_default():
    table = DataTable()

    assert table.sizing_mode == "stretch_width"
    assert table.margin == 0


def test_the_given_columns_are_sent_as_they_are():
    columns = [{"key": "name", "label": "Name", "kind": "person", "width": "2fr"}]
    table = DataTable(rows=[{"id": "a", "name": "Ann", "hidden": 1}], columns=columns)

    props = _props(table)

    assert props["columns"] == columns
    assert props["rows"] == [{"id": "a", "name": "Ann", "hidden": 1}]


def test_without_columns_every_key_of_the_rows_is_shown_by_its_kind():
    rows = [
        {"id": "a", "name": "Ann", "visits": None, "_search": "x"},
        {"id": "b", "name": "Bob", "visits": 3, "joined": dt.date(2024, 1, 2)},
    ]
    table = DataTable(rows=rows)

    props = _props(table)

    assert [(c["key"], c["kind"]) for c in props["columns"]] == [
        ("id", "text"), ("name", "text"), ("visits", "number"), ("joined", "date"),
    ]
    assert props["rows"][1]["joined"] == "2024-01-02"


def test_a_dataframe_becomes_rows_and_columns_by_dtype():
    df = pd.DataFrame(
        {
            "name": ["a", "b"],
            "mw": [1.5, None],
            "count": [1, 2],
            "built": pd.to_datetime(["2020-01-01", "2021-06-30"]),
        },
        index=["x", "y"],
    )
    table = DataTable(rows=df)

    props = _props(table)

    assert [(c["key"], c["kind"]) for c in props["columns"]] == [
        ("name", "text"), ("mw", "number"), ("count", "number"), ("built", "date"),
    ]
    assert props["rows"][0]["id"] == "x"
    assert props["rows"][1]["mw"] is None
    assert props["rows"][1]["built"].startswith("2021-06-30")


def test_a_dataframe_index_is_a_column_on_request():
    df = pd.DataFrame({"v": [1, 2]}, index=pd.Index(["x", "y"], name="key"))
    table = DataTable(rows=df, show_index=True)

    props = _props(table)

    assert [c["key"] for c in props["columns"]] == ["key", "v"]
    assert [r["key"] for r in props["rows"]] == ["x", "y"]


def test_a_dataframe_keeps_its_own_row_key_column():
    df = pd.DataFrame({"id": ["p", "q"], "v": [1, 2]})
    table = DataTable(rows=df)

    assert [r["id"] for r in _props(table)["rows"]] == ["p", "q"]


def test_changing_only_the_columns_does_not_resend_the_rows():
    table = DataTable(rows=[{"id": "a", "n": 1}], columns=[{"key": "n"}])

    table.columns = [{"key": "id"}]
    props = table._process_param_change({"columns": table.columns})

    assert "rows" not in props
    assert props["columns"] == [{"key": "id"}]


def test_slot_cells_render_their_components():
    first, second = pn.pane.Markdown("one"), pn.pane.Markdown("two")
    table = DataTable(
        rows=[{"id": "a", "chart": first}, {"id": "b", "chart": second}, {"id": "c", "chart": "none"}],
        columns=[{"key": "chart", "kind": "slot"}],
    )

    assert table._slots == [first, second]
    assert [r["chart"] for r in _props(table)["rows"]] == [{"slot": 0}, {"slot": 1}, "none"]

    table.rows = [{"id": "b", "chart": second}]

    assert table._slots == [second]


def test_the_text_defaults_and_can_be_overridden():
    table = DataTable(
        empty="Keine Zeilen.",
        search_placeholder="Suchen",
        locale_text={"no_match": 'Keine Treffer für "{query}".'},
    )

    text = _props(table)["locale_text"]

    assert set(text) == set(LOCALE_TEXT)
    assert text["empty"] == "Keine Zeilen."
    assert text["search"] == "Suchen"
    assert text["no_match"] == 'Keine Treffer für "{query}".'
    assert text["next_page"] == LOCALE_TEXT["next_page"]


def test_changing_the_empty_text_resends_the_text():
    table = DataTable()

    table.empty = "None yet."
    props = table._process_param_change({"empty": table.empty})

    assert props["locale_text"]["empty"] == "None yet."


def test_the_kinds_include_slot():
    assert "slot" in KINDS


def test_it_renders_a_model():
    table = DataTable(rows=pd.DataFrame({"a": [1, 2]}), searchable=True, page_size=1)

    model = table.get_root()

    assert model.data.rows == [{"a": 1, "id": "0"}, {"a": 2, "id": "1"}]
    assert model.data.columns == [{"key": "a", "label": "a", "kind": "number"}]
