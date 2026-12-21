import asyncio
import datetime as dt
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import pandas as pd
import panel as pn
import pytest

from panel_material_ui.pane import Table
from panel_material_ui.pane.table import KINDS, LOCALE_TEXT


ROWS = [
    {
        "id": "a",
        "name": {"text": "A", "action": "open"},
        "on": True,
        "tags": {"value": ["x"]},
        "go": {"icon": "launch", "action": "go"},
        "menu": [
            {"label": "Rename", "action": "rename"},
            {"label": "Copy"},
            {"label": "Remove", "action": "remove", "disabled": True},
        ],
    },
    {
        "id": "b",
        "name": "B",
        "on": {"value": False, "disabled": True},
        "tags": {"value": [], "disabled": True},
        "go": {"icon": "launch", "action": "go", "disabled": True},
        "menu": [],
    },
]

COLUMNS = [
    {"key": "name", "label": "Name", "kind": "link"},
    {"key": "on", "label": "On", "kind": "switch"},
    {"key": "tags", "label": "Tags", "kind": "tags"},
    {"key": "go", "label": "", "kind": "button"},
    {"key": "menu", "label": "", "kind": "actions"},
]


@pytest.fixture
def table():
    table = Table(ROWS, columns=COLUMNS, clickable=True, selectable=True)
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


def test_a_row_id_reaches_python_as_text():
    table = Table([{"id": 4}, {"id": 1.0}, {"id": True}, {"name": "no id"}], clickable=True)
    events = []
    table.on_click(events.append)

    for row in (4, "4", "1", "true", "3"):
        table._handle_msg({"type": "click", "row": row})

    assert events == ["4", "4", "1", "true", "3"]


@pytest.mark.parametrize("rows", [
    [{"id": 1}, {"id": "1"}],
    [{"id": "1"}, {"name": "no id"}],
    pd.DataFrame({"id": [1, 1]}),
    pd.DataFrame({"v": [1, 2]}, index=[1, "1"]),
])
def test_ambiguous_row_ids_are_rejected(rows):
    with pytest.raises(ValueError, match="Duplicate row id"):
        Table(rows).get_root()


@pytest.mark.parametrize("dtype", [int, Decimal])
def test_frame_row_ids_and_selection_do_not_lose_precision(dtype):
    ids = [dtype(2**53), dtype(2**53 + 1)]
    table = Table(pd.DataFrame({"key": ids}), row_key="key", selection=[ids[1]], selectable=True)
    model = table.get_root()

    assert model.data.selection == [str(ids[1])]
    assert model.data._row_ids == [str(i) for i in ids]
    assert model.data.object == [{"key": i if dtype is int else float(i)} for i in ids]


async def test_a_callback_may_be_a_coroutine_function():
    table = Table([{"id": "a"}], clickable=True)
    events = []

    async def on_click(row):
        events.append(row)

    table.on_click(on_click)
    table._handle_msg({"type": "click", "row": "a"})
    await asyncio.sleep(0.05)

    assert events == ["a"]


def test_the_actions_a_row_offers_reach_python(table):
    table, events = table

    for action in ("open", "go", "rename", "Copy"):
        table._handle_msg({"type": "action", "row": "a", "action": action})

    assert events == [("action", "a", a) for a in ("open", "go", "rename", "Copy")]


@pytest.mark.parametrize("row, action", [
    ("a", "remove"),
    ("a", "drop_all"),
    ("a", "launch"),
    ("b", "go"),
    ("b", "rename"),
    ("zzz", "open"),
    ("zzz", "drop_all"),
])
def test_an_action_a_row_does_not_offer_is_ignored(table, row, action):
    table, events = table

    table._handle_msg({"type": "action", "row": row, "action": action})

    assert events == []


def test_a_link_without_an_action_is_named_by_its_column():
    table = Table([{"id": "a", "name": "A"}], columns=[{"key": "name", "label": "Name", "kind": "link"}])
    events = []
    table.on_action(lambda row, action: events.append(action))

    table._handle_msg({"type": "action", "row": "a", "action": "name"})
    table._handle_msg({"type": "action", "row": "a", "action": "other"})

    assert events == ["name"]


def test_without_columns_no_action_or_edit_is_accepted():
    table = Table([{"id": "a", "menu": [{"label": "Remove", "action": "remove"}], "on": True}])
    events = []
    table.on_action(lambda row, action: events.append(action))
    table.on_edit(lambda row, key, value: events.append(key))

    table._handle_msg({"type": "action", "row": "a", "action": "remove"})
    table._handle_msg({"type": "edit", "row": "a", "key": "on", "value": False})

    assert events == []


def test_a_click_needs_clickable(table):
    table, events = table
    table.clickable = False

    table._handle_msg({"type": "click", "row": "a"})

    assert events == []


def test_a_click_on_an_unknown_row_is_ignored(table):
    table, events = table

    table._handle_msg({"type": "click", "row": "zzz"})

    assert events == []


def test_tags_edits_reach_python(table):
    table, events = table

    table._handle_msg({"type": "edit", "row": "a", "key": "tags", "value": ["x", "new"]})

    assert events == [("edit", "a", "tags", ["x", "new"])]


@pytest.mark.parametrize("row, key, value", [
    ("a", "on", "yes"),
    ("a", "on", 1),
    ("a", "on", {"x": 1}),
    ("b", "on", True),
    ("a", "tags", "x"),
    ("a", "tags", [{"x": 1}]),
    ("b", "tags", ["x"]),
    ("a", "name", "renamed"),
    ("a", "ok", {"x": 1}),
    ("a", "menu", []),
    ("zzz", "on", True),
])
def test_an_edit_a_cell_does_not_allow_is_ignored(table, row, key, value):
    table, events = table

    table._handle_msg({"type": "edit", "row": row, "key": key, "value": value})

    assert events == []


def test_the_selection_only_holds_rows_that_exist(table):
    table, _ = table

    table._process_events({"selection": ["a", "nope", 3]})

    assert table.selection == ["a"]


def test_the_selection_can_only_shrink_when_rows_are_not_selectable(table):
    table, _ = table
    table.param.update(selectable=False, selection=["a"])

    table._process_events({"selection": ["a", "b"]})
    assert table.selection == ["a"]

    table._process_events({"selection": []})
    assert table.selection == []


def test_a_selection_that_is_not_a_list_is_ignored(table):
    table, _ = table
    table.selection = ["a"]

    table._process_events({"selection": "b"})

    assert table.selection == ["a"]


def test_messages_are_checked_against_a_dataframe_by_its_index():
    df = pd.DataFrame({"on": [True, False]}, index=["x", "y"])
    table = Table(df, columns=[{"key": "on", "label": "On", "kind": "switch"}], selectable=True)
    events = []
    table.on_edit(lambda row, key, value: events.append((row, key, value)))

    table._handle_msg({"type": "edit", "row": "y", "key": "on", "value": True})
    table._handle_msg({"type": "edit", "row": "0", "key": "on", "value": True})
    table._process_events({"selection": ["x", "0"]})

    assert events == [("y", "on", True)]
    assert table.selection == ["x"]


def test_messages_are_checked_against_the_current_rows(table):
    table, events = table
    table.object = [{"id": "c", "name": "C"}]

    table._handle_msg({"type": "click", "row": "a"})
    table._handle_msg({"type": "click", "row": "c"})

    assert events == [("click", "c")]


def test_the_rows_of_a_frame_are_read_again_when_it_changes():
    table = Table(pd.DataFrame({"id": ["a"]}), clickable=True)
    events = []
    table.on_click(events.append)

    table._handle_msg({"type": "click", "row": "a"})
    table.object = pd.DataFrame({"id": ["b"]})
    table._handle_msg({"type": "click", "row": "a"})
    table._handle_msg({"type": "click", "row": "b"})

    assert events == ["a", "b"]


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


def test_setting_columns_on_a_rendered_frame_keeps_the_rows():
    table = Table(pd.DataFrame({"x": [1]}))
    model = table.get_root()
    rows = model.data.object

    table.columns = [{"key": "x", "label": "NEW"}]
    assert model.data.columns == table.columns
    assert model.data.object is rows

    table.columns = []
    assert model.data.columns == [{"key": "x", "label": "x", "kind": "number"}]
    assert model.data.object is rows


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
    assert Table.applies([{"a": 1}]) is None
    assert Table.applies([]) is None
    assert Table.applies([1, 2]) is False
    assert Table.applies({"a": 1}) is False
    assert type(pn.panel(df)) is pn.pane.DataFrame
    assert type(pn.panel([{"a": 1}])) is pn.pane.JSON


@pytest.mark.parametrize("value", [Path("a.txt"), uuid4(), object(), len])
def test_non_json_records_still_render_as_text(value, document):
    pane = pn.panel([{"id": value}])
    document.add_root(pane.get_root(document))
    document.to_json()
    assert type(pane) is pn.pane.Str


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


def test_lazy_frame_messages_use_the_rendered_rows():
    pl = pytest.importorskip("polars")
    runs = []

    def fetch(df):
        runs.append(len(runs) + 1)
        return pl.DataFrame({"id": [str(len(runs))], "alt": [f"alt{len(runs)}"]})

    def query():
        return pl.LazyFrame({"id": [""], "alt": [""]}).map_batches(fetch)

    table = Table(query(), clickable=True, selectable=True)
    clicked = []
    table.on_click(clicked.append)
    model = table.get_root()
    table._handle_msg({"type": "click", "row": model.data.object[0]["id"]})
    assert runs == [1]
    assert clicked == ["1"]

    table.columns = [{"key": "alt"}]
    table.columns = []
    assert runs == [1]

    table.object = query()
    table._handle_msg({"type": "click", "row": "1"})
    table._handle_msg({"type": "click", "row": model.data.object[0]["id"]})
    assert clicked == ["1", "2"]
    assert runs == [1, 2]

    table.row_key = "alt"
    table._process_events({"selection": ["2", model.data.object[0]["alt"]]})
    assert table.selection == ["alt3"]
    table.show_index = True
    table._handle_msg({"type": "click", "row": model.data.object[0]["alt"]})
    assert clicked == ["1", "2", "alt4"]
    assert runs == [1, 2, 3, 4]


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


def test_it_applies_to_every_eager_frame_narwhals_takes_below_panels_dataframe_pane():
    pl = pytest.importorskip("polars")
    pa = pytest.importorskip("pyarrow")
    frames = [
        pd.DataFrame({"a": [1]}),
        pd.Series([1]),
        pl.DataFrame({"a": [1]}),
        pl.Series([1]),
        pa.table({"a": [1]}),
        pa.chunked_array([[1]]),
    ]

    assert [Table.applies(f) for f in frames] == [0.29] * len(frames)
    assert type(pn.panel(pl.DataFrame({"a": [1]}))) is pn.pane.DataFrame


def test_pn_panel_does_not_pick_it_for_a_polars_lazy_frame():
    pl = pytest.importorskip("polars")
    lazy = pl.LazyFrame({"a": [1]})

    assert Table.applies(lazy) is None
    assert type(pn.panel(lazy)) is pn.pane.HTML


@pytest.mark.filterwarnings("ignore:`duckdb.typing` is deprecated:DeprecationWarning")
def test_pn_panel_does_not_pick_it_for_a_duckdb_relation():
    duckdb = pytest.importorskip("duckdb")
    relation = duckdb.sql("select 1 as a")

    assert Table.applies(relation) is None
    assert type(pn.panel(relation)) is pn.pane.Str


@pytest.mark.filterwarnings("ignore:`duckdb.typing` is deprecated:DeprecationWarning")
def test_a_duckdb_relation_is_collected_on_request():
    duckdb = pytest.importorskip("duckdb")

    props = _props(Table(duckdb.sql("select 1 as a")))

    assert props["object"] == [{"a": 1, "id": "0"}]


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


@pytest.mark.parametrize("use_comm", [True, False])
def test_table_keeps_its_data_frame_when_rendered_rows_come_back_from_the_model(document, comm, use_comm):
    df = pd.DataFrame({"a": [1, 2]})
    table = Table(df)
    model = table.get_root(document, comm=comm if use_comm else None)

    model.data.object = [{"a": 1}]

    assert table.object is df


def test_no_column_cap_reaches_the_browser_as_zero():
    table = Table([{"id": "a"}], max_column_width=None)
    model = table.get_root()
    assert model.data.max_column_width == 0
    table.max_column_width = 200
    assert model.data.max_column_width == 200
    table.max_column_width = None
    assert model.data.max_column_width == 0
