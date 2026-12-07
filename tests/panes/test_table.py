import asyncio
import datetime as dt

import pandas as pd
import panel as pn
import pytest

from panel_material_ui.pane import Table
from panel_material_ui.pane.table import KINDS, LOCALE_TEXT


@pytest.fixture
def table():
    table = Table([{"id": "a", "name": "A"}], columns=[{"key": "name", "label": "Name"}])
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
    table = Table()
    events = []

    async def on_click(row):
        events.append(row)

    table.on_click(on_click)
    table._handle_msg({"type": "click", "row": "a"})
    await asyncio.sleep(0.05)

    assert events == ["a"]


def test_it_stretches_and_has_no_margin_by_default():
    table = Table()

    assert table.sizing_mode == "stretch_width"
    assert table.margin == 0


def test_the_given_columns_are_sent_as_they_are():
    columns = [{"key": "name", "label": "Name", "kind": "person", "width": "2fr"}]
    table = Table([{"id": "a", "name": "Ann", "hidden": 1}], columns=columns)

    props = _props(table)

    assert props["columns"] == columns
    assert props["object"] == [{"id": "a", "name": "Ann", "hidden": 1}]


def test_without_columns_every_key_of_the_rows_is_shown_by_its_kind():
    rows = [
        {"id": "a", "name": "Ann", "visits": None, "_search": "x"},
        {"id": "b", "name": "Bob", "visits": 3, "joined": dt.date(2024, 1, 2)},
    ]
    table = Table(rows)

    props = _props(table)

    assert [(c["key"], c["kind"]) for c in props["columns"]] == [
        ("id", "text"), ("name", "text"), ("visits", "number"), ("joined", "date"),
    ]
    assert props["object"][1]["joined"] == "2024-01-02"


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
    table = Table(df)

    props = _props(table)

    assert [(c["key"], c["kind"]) for c in props["columns"]] == [
        ("name", "text"), ("mw", "number"), ("count", "number"), ("built", "date"),
    ]
    assert props["object"][0]["id"] == "x"
    assert props["object"][1]["mw"] is None
    assert props["object"][1]["built"].startswith("2021-06-30")


def test_a_dataframe_index_is_a_column_on_request():
    df = pd.DataFrame({"v": [1, 2]}, index=pd.Index(["x", "y"], name="key"))
    table = Table(df, show_index=True)

    props = _props(table)

    assert [c["key"] for c in props["columns"]] == ["key", "v"]
    assert [r["key"] for r in props["object"]] == ["x", "y"]


def test_a_dataframe_keeps_its_own_row_key_column():
    df = pd.DataFrame({"id": ["p", "q"], "v": [1, 2]})
    table = Table(df)

    assert [r["id"] for r in _props(table)["object"]] == ["p", "q"]


def test_changing_only_the_columns_does_not_resend_the_rows():
    table = Table([{"id": "a", "n": 1}], columns=[{"key": "n"}])

    table.columns = [{"key": "id"}]
    props = table._process_param_change({"columns": table.columns})

    assert "object" not in props
    assert props["columns"] == [{"key": "id"}]


def test_changing_only_the_columns_of_a_frame_does_not_convert_the_rows(monkeypatch):
    import panel_material_ui.pane.table as table_module

    table = Table(pd.DataFrame({"a": [1], "b": ["x"]}), columns=[{"key": "a"}])
    monkeypatch.setattr(table_module, "_frame_records", None)

    table.columns = []
    props = table._process_param_change({"columns": table.columns})

    assert "object" not in props
    assert _kinds(props) == [("a", "number"), ("b", "text")]


def test_slot_cells_render_their_components():
    first, second = pn.pane.Markdown("one"), pn.pane.Markdown("two")
    table = Table(
        [{"id": "a", "chart": first}, {"id": "b", "chart": second}, {"id": "c", "chart": "none"}],
        columns=[{"key": "chart", "kind": "slot"}],
    )

    assert table._slots == [first, second]
    assert [r["chart"] for r in _props(table)["object"]] == [{"slot": 0}, {"slot": 1}, "none"]

    table.object = [{"id": "b", "chart": second}]

    assert table._slots == [second]


def test_the_text_defaults_and_can_be_overridden():
    table = Table(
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
    table = Table()

    table.empty = "None yet."
    props = table._process_param_change({"empty": table.empty})

    assert props["locale_text"]["empty"] == "None yet."


def test_the_kinds_include_slot():
    assert "slot" in KINDS


def test_it_renders_a_model():
    table = Table(pd.DataFrame({"a": [1, 2]}), searchable=True, page_size=1)

    model = table.get_root()

    assert model.data.object == [{"a": 1, "id": "0"}, {"a": 2, "id": "1"}]
    assert model.data.columns == [{"key": "a", "label": "a", "kind": "number"}]


def test_the_rows_are_the_first_argument():
    rows = [{"id": "a"}]

    assert Table(rows).object is rows


def test_an_object_that_is_not_rows_is_refused():
    with pytest.raises(ValueError):
        Table("text")


def test_it_applies_to_rows_below_panels_own_panes():
    df = pd.DataFrame({"a": [1]})

    assert Table.applies(df) == 0.29
    assert Table.applies([{"a": 1}]) == 0.09
    assert Table.applies([]) == 0.09
    assert Table.applies([1, 2]) is False
    assert Table.applies({"a": 1}) is False
    assert type(pn.panel(df)) is pn.pane.DataFrame
    assert type(pn.panel([{"a": 1}])) is pn.pane.JSON


def test_changing_the_object_resends_rows_and_columns():
    table = Table([{"id": "a", "n": 1}])

    table.object = pd.DataFrame({"m": [2.5]})
    props = table._process_param_change({"object": table.object})

    assert props["object"] == [{"m": 2.5, "id": "0"}]
    assert props["columns"] == [{"key": "m", "label": "m", "kind": "number"}]


def _kinds(props):
    return [(c["key"], c["kind"]) for c in props["columns"]]


def test_a_polars_frame_becomes_rows_and_columns_by_dtype():
    pl = pytest.importorskip("polars")
    df = pl.DataFrame({
        "name": ["a", "b"],
        "mw": [1.5, None],
        "built": [dt.date(2020, 1, 1), dt.date(2021, 6, 30)],
    })
    table = Table(df)

    props = _props(table)

    assert _kinds(props) == [("name", "text"), ("mw", "number"), ("built", "date")]
    assert props["object"] == [
        {"name": "a", "mw": 1.5, "built": "2020-01-01", "id": "0"},
        {"name": "b", "mw": None, "built": "2021-06-30", "id": "1"},
    ]


def test_a_polars_frame_keeps_its_own_row_key_column():
    pl = pytest.importorskip("polars")
    table = Table(pl.DataFrame({"id": ["p", "q"], "v": [1, 2]}))

    assert [r["id"] for r in _props(table)["object"]] == ["p", "q"]


def test_a_polars_lazy_frame_is_collected():
    pl = pytest.importorskip("polars")
    lazy = pl.LazyFrame({"v": [3, 1, 2]}).filter(pl.col("v") > 1)
    table = Table(lazy)

    props = _props(table)

    assert props["object"] == [{"v": 3, "id": "0"}, {"v": 2, "id": "1"}]
    assert _kinds(props) == [("v", "number")]


def test_a_pyarrow_table_becomes_rows():
    pa = pytest.importorskip("pyarrow")
    table = Table(pa.table({
        "when": pa.array([dt.datetime(2024, 5, 1, 12, 30)], type=pa.timestamp("s")),
        "n": [7],
    }))

    props = _props(table)

    assert _kinds(props) == [("when", "date"), ("n", "number")]
    assert props["object"] == [{"when": "2024-05-01T12:30:00", "n": 7, "id": "0"}]


def test_a_pandas_series_is_one_column_keyed_by_its_index():
    series = pd.Series([1.5, float("nan")], index=["x", "y"], name="mw")
    table = Table(series)

    props = _props(table)

    assert _kinds(props) == [("mw", "number")]
    assert props["object"] == [{"mw": 1.5, "id": "x"}, {"mw": None, "id": "y"}]


def test_missing_pandas_dates_are_null():
    df = pd.DataFrame({"t": pd.to_datetime(["2020-01-01", None])})

    rows = _props(Table(df))["object"]

    assert rows[0]["t"].startswith("2020-01-01") and rows[1]["t"] is None


def test_it_applies_to_every_frame_narwhals_takes_below_panels_dataframe_pane():
    pl = pytest.importorskip("polars")
    pa = pytest.importorskip("pyarrow")
    frames = [
        pd.DataFrame({"a": [1]}),
        pd.Series([1]),
        pl.DataFrame({"a": [1]}),
        pl.LazyFrame({"a": [1]}),
        pa.table({"a": [1]}),
    ]

    assert [Table.applies(f) for f in frames] == [0.29] * len(frames)
    assert type(pn.panel(pl.DataFrame({"a": [1]}))) is pn.pane.DataFrame


def _serializable(props):
    from bokeh.core.serialization import Serializer

    Serializer().encode(props["object"])
    return props["object"]


def test_decimal_values_are_sent_as_numbers():
    import decimal
    pa = pytest.importorskip("pyarrow")
    pl = pytest.importorskip("polars")
    values = [decimal.Decimal("1.50"), None]

    for frame in (
        pa.table({"x": pa.array(values, pa.decimal128(5, 2))}),
        pl.DataFrame({"x": values}, schema={"x": pl.Decimal(5, 2)}),
        pd.DataFrame({"x": values}),
    ):
        props = _props(Table(frame))
        assert [r["x"] for r in _serializable(props)] == [1.5, None]


def test_durations_are_sent_as_text():
    df = pd.DataFrame({"d": pd.to_timedelta(["1h", None])})

    rows = _serializable(_props(Table(df)))

    assert rows[0]["d"] == "0 days 01:00:00" and rows[1]["d"] is None


def test_cell_specs_hold_values_bokeh_can_send():
    import numpy as np
    table = Table([
        {"id": "a", "n": {"value": np.int64(3), "text": "three"}, "t": {"value": pd.NaT}},
        {"id": "b", "n": [np.float64("nan")], "t": {"value": np.datetime64("2024-01-02")}},
    ])

    rows = _serializable(_props(table))

    assert rows[0]["n"] == {"value": 3, "text": "three"} and rows[0]["t"] == {"value": None}
    assert rows[1]["n"] == [None] and rows[1]["t"] == {"value": "2024-01-02"}


def test_a_pandas_index_with_duplicates_falls_back_to_positions():
    df = pd.DataFrame({"a": [1, 2, 3]}, index=[0, 0, 1])

    rows = _props(Table(df))["object"]

    assert [r["id"] for r in rows] == ["0", "1", "2"]
