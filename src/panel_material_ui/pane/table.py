from __future__ import annotations

import decimal
import logging
import typing as t
from collections.abc import Callable
from functools import partial

import param
from panel.io.state import state
from panel.layout import Panel, Row
from panel.pane.base import PaneBase
from panel.viewable import Child, Children, Viewable

from ..base import ThemedTransform
from .base import MaterialPaneBase

log = logging.getLogger(__name__)

#: The cell kinds a column can have; see :class:`Table` for the value each one takes.
KINDS = (
    "text",
    "number",
    "date",
    "chip",
    "icons",
    "person",
    "status",
    "switch",
    "tags",
    "button",
    "link",
    "actions",
    "slot",
)

#: The text the table shows or reads out, keyed by what it is for. Placeholders
#: in braces are filled in by the browser.
LOCALE_TEXT = {
    "search": "Search",
    "clear_search": "Clear search",
    "empty": "Nothing here yet.",
    "no_match": 'Nothing matches "{query}".',
    "loading": "Loading…",
    "select_page": "Select the rows on this page",
    "select_row": "Select {label}",
    "row_actions": "More actions for {label}",
    "tags_placeholder": "Add",
    "set_in_code": "Set in code",
    "displayed_rows": "{from}–{to} of {count}",
    "first_page": "Go to first page",
    "previous_page": "Go to previous page",
    "next_page": "Go to next page",
    "last_page": "Go to last page",
}


def _js_string(value: t.Any) -> str:
    """Keep the existing spelling of boolean and integral float ids."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def _row_id(value: t.Any) -> str | None:
    # Decimal cells are sent as floats, but their ids must keep every digit.
    if isinstance(value, decimal.Decimal) and not value.is_nan():
        return str(value)
    value = _json_value(value)
    return None if value is None else _js_string(value)


def _as_list(value: t.Any) -> list:
    if value is None or (isinstance(value, str) and not value):
        return []
    return list(value) if isinstance(value, (list, tuple)) else [value]


def _row_actions(row: dict, columns: list[dict]) -> set[str]:
    """The actions the menu items, buttons and links of *row* offer, leaving out disabled ones."""
    actions = set()
    for column in columns:
        kind = column.get("kind") or "text"
        value = row.get(column.get("key"))
        if kind == "actions":
            for item in _as_list(value):
                if isinstance(item, dict) and not item.get("disabled"):
                    action = item.get("action")
                    actions.add(_js_string(item.get("label") if action is None else action))
        elif kind == "button" and value:
            spec = value if isinstance(value, dict) else {"icon": value}
            if not spec.get("disabled"):
                action = spec.get("action")
                actions.add(_js_string(spec.get("icon") if action is None else action))
        elif kind == "link":
            action = value.get("action") if isinstance(value, dict) else None
            actions.add(_js_string(column.get("key") if action is None else action))
    return actions


def _valid_edit(row: dict, columns: list[dict], key: t.Any, value: t.Any) -> bool:
    """Whether *row* has an enabled switch or tags cell at *key* that can take *value*."""
    for column in columns:
        if column.get("key") != key:
            continue
        kind = column.get("kind") or "text"
        cell = row.get(key)
        if kind == "switch" and cell is not None:
            spec = cell if isinstance(cell, dict) else {"value": cell}
            return not spec.get("disabled") and isinstance(value, bool)
        if kind == "tags":
            spec = cell if isinstance(cell, dict) else {}
            options = _as_list(spec.get("options"))
            return (
                not spec.get("disabled") and isinstance(value, list) and
                all(isinstance(tag, str) or tag in options for tag in value)
            )
    return False


def _as_frame(value: t.Any) -> t.Any:
    """The narwhals frame, lazy frame or series of *value*, or None if it isn't one."""
    if value is None or isinstance(value, (list, dict, str, bytes)):
        return None
    import narwhals.stable.v2 as nw
    try:
        return nw.from_native(value, allow_series=True)
    except TypeError:
        return None


def _infer_kind(value: t.Any) -> str:
    import datetime as dt
    if isinstance(value, bool):
        return "text"
    if isinstance(value, (int, float)):
        return "number"
    if isinstance(value, (dt.date, dt.datetime)):
        return "date"
    if type(value).__module__ == "numpy":
        kind = getattr(getattr(value, "dtype", None), "kind", "")
        return {"i": "number", "u": "number", "f": "number", "M": "date"}.get(kind, "text")
    if isinstance(value, Viewable):
        return "slot"
    return "text"


def _frame_kind(dtype: t.Any) -> str:
    import narwhals.stable.v2 as nw
    if dtype.is_numeric():
        return "number"
    if isinstance(dtype, (nw.Date, nw.Datetime)):
        return "date"
    return "text"


def _frame_table(obj: t.Any, show_index: bool) -> tuple[t.Any, list[str] | None]:
    """The narwhals frame of *obj* with string column names, and the row ids its index gives."""
    import narwhals.stable.v2 as nw
    ids = None
    if type(obj).__module__.startswith("pandas"):
        # Only pandas has an index: it identifies the rows and can be shown.
        if obj.ndim == 1:
            obj = obj.to_frame()
        if obj.index.is_unique:
            ids = [str(i) for i in obj.index]
        obj = obj.reset_index() if show_index else obj.reset_index(drop=True)
        obj = obj.rename(columns=str)
    df = nw.from_native(obj, allow_series=True)
    if isinstance(df, nw.Series):
        df = df.to_frame()
    names = df.collect_schema().names() if isinstance(df, nw.LazyFrame) else df.columns
    return df.rename({c: str(c) for c in names}), ids


def _frame_columns(df: t.Any) -> list[dict]:
    schema = df.collect_schema()
    return [{"key": key, "label": key, "kind": _frame_kind(dtype)} for key, dtype in schema.items()]


def _frame_records(df: t.Any, ids: list[str] | None, row_key: str) -> list[dict]:
    import narwhals.stable.v2 as nw
    if isinstance(df, nw.LazyFrame):
        df = df.collect()
    records = df.rows(named=True)
    if row_key not in df.columns:
        for i, record in enumerate(records):
            record[row_key] = ids[i] if ids is not None else str(i)
    return records


def _json_value(value: t.Any) -> t.Any:
    """*value* as something Bokeh can send; dicts and lists of cell specs are converted too."""
    import datetime as dt
    if isinstance(value, dict):
        return {k: _json_value(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_value(v) for v in value]
    name = type(value).__name__
    if name in ("NaTType", "NAType"):
        return None
    if type(value).__module__ == "numpy" and hasattr(value, "item"):
        kind = getattr(getattr(value, "dtype", None), "kind", "")
        if kind in ("M", "m"):
            return None if value != value else str(value)
        value = value.item()
    if isinstance(value, float) and value != value:
        return None
    if isinstance(value, decimal.Decimal):
        return None if value.is_nan() else float(value)
    if isinstance(value, (dt.date, dt.datetime, dt.time)):
        return value.isoformat()
    if isinstance(value, dt.timedelta):
        return str(value)
    return value


class Table(MaterialPaneBase, PaneBase):
    """
    The `Table` shows rows of records with search, sorting, paging and
    selection, plus rich cells: chips, icons, avatars, status dots, switches,
    editable tags, links, buttons and a per-row action menu. Every row lives
    in the browser, so it suits up to a few thousand rows; for large data use
    Panel's ``Tabulator``.

    The ``object`` holds the rows, as a list of dicts or any data frame or
    series narwhals supports (pandas, polars, pyarrow, lazy frames...); they
    travel to the browser once. Typing in the search box, sorting and paging
    don't make a round trip; Python hears only about actions: a menu item, a button, a
    switch or tags edit, a row click and the selection. Editing cells in
    place is also ``Tabulator``'s job. Each of these is checked against the
    current rows and columns: a callback only hears of an action a row
    offers and that is not disabled, of an edit to an enabled switch or tags
    cell, of a click when ``clickable``, and the selection only holds rows
    that exist and can be selected.

    Each column is a dict with a ``key`` into the rows, a ``label``, a
    ``width`` (``"64px"`` or a share of what is left, ``"2fr"``), an optional
    ``align``, an optional ``hide_below`` width in px under which the table
    leaves the column out, an optional ``max_width`` and a ``kind``:

    - ``text``: a string, or ``{"text", "secondary", "mono", "code", "muted",
      "badges", "icon", "bar", "tone", "title"}`` for a second line, chips
      after the text, an icon before it, a bar ``{"share", "tone"}`` under it,
      a colour (``error``, ``warning``, ``success``, ``primary``) and a tooltip.
    - ``number`` and ``date``: a value, or ``{"value", "text", "secondary"}``
      that shows *text* and sorts by *value*.
    - ``chip``: a label, ``{"label", "tone", "title"}`` or a list of them; a
      tone is ``primary``, ``success``, ``warning``, ``error`` or ``outlined``.
      ``{"lock": text, "title": where}`` is the lock of a setting made in code
      and ``{"text": text}`` plain secondary text.
    - ``icons``: Material icon names or ``{"icon", "label", "title", "tone", "off"}``,
      each with an optional label such as a count after it.
    - ``person``: a name, or ``{"name", "color", "secondary"}``, with an avatar.
    - ``status``: ``{"tone", "text", "title"}``, a coloured dot and its text.
    - ``switch``: a bool or ``{"value", "disabled", "title"}``; toggling it
      calls the :meth:`on_edit` callbacks.
    - ``tags``: ``{"value", "options", "fixed", "disabled", "placeholder"}``,
      an editable list of tags after the *fixed* ones; also calls :meth:`on_edit`.
    - ``button``: ``{"icon", "action", "title", "color", "disabled"}``.
    - ``link``: like ``text`` with an ``action``; clicking either calls the
      :meth:`on_action` callbacks.
    - ``actions``: a list of menu items ``{"label", "icon", "action", "disabled"}``.
    - ``slot``: a Panel component, rendered in the cell.

    A ``text``, ``person``, ``link`` or plain-text ``slot`` column without a
    ``width`` shows its text at most ``max_column_width`` px wide, so a long
    value can't stretch a table sized to its content, and longer text wraps;
    the column's own ``"max_width"`` (px, or None for no cap) overrides the
    table's. Text without a cap stays on one line, cut off with an ellipsis.

    A row's ``"_search"`` text is searched as well as its cells. Any cell
    may carry ``"sort"`` to sort by. Columns sort unless they say
    ``"sortable": False``, and are searched unless ``"searchable": False``.

    Without ``columns``, the table shows every key of the rows (or column of
    the data frame), with numbers and dates as such.

    :References:

    - https://panel-material-ui.holoviz.org/reference/panes/Table.html

    :Example:

    >>> Table(
    ...     [
    ...         {"id": "a", "name": "Alice", "visits": 12, "active": True},
    ...         {"id": "b", "name": "Bob", "visits": 3, "active": False},
    ...     ],
    ...     columns=[
    ...         {"key": "name", "label": "Name", "kind": "person", "width": "2fr"},
    ...         {"key": "visits", "label": "Visits", "kind": "number"},
    ...         {"key": "active", "label": "Active", "kind": "switch", "width": "80px"},
    ...     ],
    ...     searchable=True,
    ... )
    """

    object = param.Parameter(default=None, doc="""
        The rows, as a list of dicts keyed by the column keys, or a data
        frame or series narwhals supports, such as pandas, polars or
        pyarrow; a lazy frame is collected.""")

    clickable = param.Boolean(default=False, doc="""
        Whether clicking a row calls the on_click callbacks.""")

    columns = param.List(default=[], doc="""
        The columns, one dict each with a key, label, width, align and kind.
        Empty shows every key of the rows.""")

    density: t.Literal["compact", "standard", "comfortable"] = param.Selector(default="standard", objects=["compact", "standard", "comfortable"], doc="""
        How much vertical space each row takes.""")  # type: ignore[assignment]

    empty = param.String(default=LOCALE_TEXT["empty"], doc="""
        What an empty table says.""")

    footer = Child(doc="""
        A component below the rows and pager.""")

    label_key = param.String(default="", doc="""
        The key of the rows' names, used in the labels of their checkbox and
        action menu.""")

    locale_text = param.Dict(default={}, doc="""
        Text the table shows or reads out, overriding the defaults in
        panel_material_ui.pane.table.LOCALE_TEXT, e.g. to translate it.
        Placeholders in braces, such as {query} or {label}, are filled in.""")

    max_column_width = param.Integer(default=320, allow_None=True, bounds=(1, None), doc="""
        The widest, in px, a text column without a width shows its text;
        longer text wraps. None lets such a column grow to its longest
        value and keeps text on one line.""")

    page = param.Integer(default=0, bounds=(0, None), doc="""
        The current page, from 0.""")

    page_size = param.Integer(default=None, allow_None=True, bounds=(1, None), doc="""
        Rows per page, or None to show all rows.""")

    row_class = param.String(default="", doc="""
        The CSS class of each row; it also gets this class suffixed with
        its id. Defaults to pmui-table-row.""")

    row_key = param.String(default="id", doc="""
        The key of the rows' unique ids. Rows without one are identified by
        their position, and the rows of a pandas DataFrame or Series by its
        index if that is unique. The resulting ids must be unique as strings,
        including any positions used for missing ids.""")

    search = param.String(default="", doc="""
        What the rows are searched for.""")

    search_placeholder = param.String(default=LOCALE_TEXT["search"], doc="""
        The placeholder and label of the search box.""")

    searchable = param.Boolean(default=False, doc="""
        Whether to show a search box.""")

    selectable = param.Boolean(default=False, doc="""
        Whether rows have a selection checkbox.""")

    selection = param.List(default=[], doc="""
        The ids of the selected rows.""")

    show_index = param.Boolean(default=False, doc="""
        Whether to show the index of a pandas DataFrame or Series as a column.""")

    size: t.Literal["small", "medium"] = param.Selector(default="small", objects=["small", "medium"], doc="""
        The size of the controls in the table: checkboxes, switches, buttons,
        chips and the search box.""")  # type: ignore[assignment]

    sort = param.List(default=[], doc="""
        The column key and direction, asc or desc, if sorted.""")

    toolbar = Child(doc="""
        A component above the header.""")

    variant: t.Literal["outlined", "elevation", "flat"] = param.Selector(default="outlined", objects=["outlined", "elevation", "flat"], doc="""
        Whether the table sits in an outlined box, on a raised paper or
        directly on the page.""")  # type: ignore[assignment]

    default_layout = param.ClassSelector(default=Row, class_=Panel, is_instance=False, precedence=-1, doc="""
        The layout the pane is wrapped in when it is unpacked.""")

    _row_ids = param.List(default=[], item_type=str, doc="""
        String ids in display data order, independent of browser number precision.""")

    _slots = Children(default=[], doc="""
        The components of the slot cells.""")

    priority: t.ClassVar[float | bool | None] = None

    _esm_base = "Table.jsx"
    _rename = {"object": "object"}
    _esm_transforms = [ThemedTransform]
    _constants = {"class_prefix": "pmui"}

    def __init__(self, object=None, **params):
        params.setdefault("sizing_mode", "stretch_width")
        params.setdefault("margin", 0)
        super().__init__(object=object, **params)
        self._action_callbacks: list[Callable[[str, str], t.Any]] = []
        self._click_callbacks: list[Callable[[str], t.Any]] = []
        self._edit_callbacks: list[Callable[[str, str, t.Any], t.Any]] = []
        self._rows_by_id: dict[str, dict] | None = None
        self._update_slots()
        self.param.watch(self._update_slots, ["object"])

    @classmethod
    def applies(cls, obj: t.Any) -> float | bool | None:
        # Leave lists to JSON or Str and never run a lazy query implicitly.
        # None still allows an explicit Table(obj).
        frame = _as_frame(obj)
        if frame is not None:
            import narwhals.stable.v2 as nw
            return None if isinstance(frame, nw.LazyFrame) else 0.29
        if isinstance(obj, list) and all(isinstance(row, dict) for row in obj):
            return None
        return False

    def _list_columns(self, rows: list[dict]) -> list[dict]:
        kinds: dict[str, str | None] = {}
        for row in rows:
            for key, value in row.items():
                if not str(key).startswith("_") and kinds.get(key) is None:
                    kinds[key] = None if value is None else _infer_kind(value)
        return [{"key": key, "label": str(key), "kind": kind or "text"} for key, kind in kinds.items()]

    @staticmethod
    def _slot_cells(rows: list[dict]) -> list[tuple[int, str]]:
        return [
            (i, key) for i, row in enumerate(rows) for key, value in row.items()
            if isinstance(value, Viewable)
        ]

    def _update_slots(self, *events):
        rows = self.object if isinstance(self.object, list) else []
        self._slots = [rows[i][key] for i, key in self._slot_cells(rows)]

    def _param_change(self, *events):
        # Invalidate before Panel sends the new rows, not after it has cached them.
        if any(event.name in ("object", "row_key", "show_index") for event in events):
            self._rows_by_id = None
        super()._param_change(*events)

    def _rows(self, frame: tuple[t.Any, list[str] | None] | None = None) -> dict[str, dict]:
        """The same snapshot serves every model and validates browser messages."""
        if self._rows_by_id is not None:
            return self._rows_by_id
        if isinstance(self.object, list) or self.object is None:
            rows = self.object or []
        else:
            df, ids = frame if frame is not None else _frame_table(self.object, self.show_index)
            rows = _frame_records(df, ids, self.row_key)
        keyed: dict[str, dict] = {}
        for i, row in enumerate(rows):
            key = _row_id(row.get(self.row_key))
            if key is None:
                key = str(i)
            if key in keyed:
                raise ValueError(f"Duplicate row id {key!r}. Choose a row_key with unique values.")
            keyed[key] = _json_value(row)
        if isinstance(self.object, list) and (slots := self._slot_cells(rows)):
            records = list(keyed.values())
            for slot, (i, column) in enumerate(slots):
                records[i][column] = {"slot": slot}
        self._rows_by_id = keyed
        return keyed

    def _process_property_change(self, msg):
        msg = super()._process_property_change(msg)
        if "selection" in msg:
            selection = msg["selection"]
            if not isinstance(selection, list):
                del msg["selection"]
                return msg
            # Without checkboxes the browser may only drop rows from the selection.
            allowed = set(self._rows())
            if not self.selectable:
                allowed &= {_row_id(key) for key in self.selection}
            kept = [key for key in selection if isinstance(key, str) and key in allowed]
            if len(kept) != len(selection):
                log.debug("Table ignored unknown or unselectable rows in %r", selection)
            msg["selection"] = kept
        return msg

    def _init_params(self):
        params = super()._init_params()
        params.setdefault("max_column_width", self.max_column_width)
        return params

    def _process_param_change(self, params):
        changed = {"object", "columns", "row_key", "show_index"} & set(params)
        locale = params.pop("locale_text", None)
        empty = params.pop("empty", None)
        placeholder = params.pop("search_placeholder", None)
        props = super()._process_param_change(params)
        # Panel leaves a None out of the model, which would keep the
        # default, so 0 stands for no cap.
        if "max_column_width" in props and props["max_column_width"] is None:
            props["max_column_width"] = 0
        if "selection" in props:
            props["selection"] = [key for value in self.selection if (key := _row_id(value)) is not None]
        if changed:
            frame = None
            if self.columns:
                props["columns"] = list(self.columns)
            elif _as_frame(self.object) is not None:
                frame = _frame_table(self.object, self.show_index)
                props["columns"] = _frame_columns(frame[0])
            else:
                props["columns"] = self._list_columns(self.object or [])
            if changed - {"columns"}:
                rows = self._rows(frame)
                props["object"] = list(rows.values())
                props["_row_ids"] = list(rows)
        if locale is not None or empty is not None or placeholder is not None:
            props["locale_text"] = {
                **LOCALE_TEXT,
                "empty": self.empty,
                "search": self.search_placeholder,
                **self.locale_text,
            }
        return props

    def on_action(self, callback: Callable[[str, str], t.Any]):
        """
        Call ``callback(row_id, action)`` when a menu item, button or link is clicked.

        Parameters
        ----------
        callback: (callable)
            The callback to run; it may be a coroutine function.
        """
        self._action_callbacks.append(callback)

    def on_click(self, callback: Callable[[str], t.Any]):
        """
        Call ``callback(row_id)`` when a row is clicked; needs ``clickable``.

        Parameters
        ----------
        callback: (callable)
            The callback to run; it may be a coroutine function.
        """
        self._click_callbacks.append(callback)

    def on_edit(self, callback: Callable[[str, str, t.Any], t.Any]):
        """
        Call ``callback(row_id, key, value)`` when a switch or tags cell changes.

        Parameters
        ----------
        callback: (callable)
            The callback to run; it may be a coroutine function.
        """
        self._edit_callbacks.append(callback)

    def reset_edits(self):
        """
        Show the rows' own values again in the switch and tags cells.

        A cell shows an edit as soon as it is made; call this when an
        :meth:`on_edit` callback refuses one without changing the rows.
        """
        self._send_msg({"type": "reset"})

    def _handle_msg(self, msg: t.Any):
        # The browser only sends what the rows offer, but a message can be
        # crafted, so each one is checked against the current rows and
        # columns before a callback sees it.
        if not isinstance(msg, dict) or msg.get("type") not in ("action", "click", "edit"):
            return
        kind = msg["type"]
        row = _row_id(msg.get("row"))
        if row is None:
            return
        record = self._rows().get(row)
        if record is None:
            log.debug("Table ignored a %s message for unknown row %r", kind, row)
            return
        if kind == "action":
            action = _js_string(msg.get("action", ""))
            if action not in _row_actions(record, self.columns):
                log.debug("Table ignored action %r, which row %r does not offer", action, row)
                return
            calls = [partial(cb, row, action) for cb in self._action_callbacks]
        elif kind == "click":
            if not self.clickable:
                log.debug("Table ignored a click on row %r as it is not clickable", row)
                return
            calls = [partial(cb, row) for cb in self._click_callbacks]
        else:
            key, value = msg.get("key"), msg.get("value")
            if not _valid_edit(record, self.columns, key, value):
                log.debug("Table ignored an edit of %r on row %r", key, row)
                return
            calls = [partial(cb, row, str(key), value) for cb in self._edit_callbacks]
        for call in calls:
            state.execute(call, schedule=False)


__all__ = ["Table"]
