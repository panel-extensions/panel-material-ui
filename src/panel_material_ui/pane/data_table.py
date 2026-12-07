from __future__ import annotations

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

#: The cell kinds a column can have; see :class:`DataTable` for the value each one takes.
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


def _is_frame(value: t.Any) -> bool:
    """Whether narwhals takes *value* as a frame, lazy frame or series."""
    if value is None or isinstance(value, (list, dict, str, bytes)):
        return False
    import narwhals.stable.v2 as nw
    try:
        nw.from_native(value, allow_series=True)
    except TypeError:
        return False
    return True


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


def _frame_records(obj: t.Any, row_key: str, show_index: bool) -> tuple[list[dict], list[dict]]:
    import narwhals.stable.v2 as nw
    ids = None
    if type(obj).__module__.startswith("pandas"):
        # Only pandas has an index: it identifies the rows and can be shown.
        if obj.ndim == 1:
            obj = obj.to_frame()
        ids = [str(i) for i in obj.index]
        obj = obj.reset_index() if show_index else obj.reset_index(drop=True)
        obj = obj.rename(columns=str)
    df = nw.from_native(obj, allow_series=True)
    if isinstance(df, nw.Series):
        df = df.to_frame()
    if isinstance(df, nw.LazyFrame):
        df = df.collect()
    df = df.rename({c: str(c) for c in df.columns})
    records = [{k: _json_value(v) for k, v in row.items()} for row in df.rows(named=True)]
    if row_key not in df.columns:
        for i, record in enumerate(records):
            record[row_key] = ids[i] if ids is not None else str(i)
    columns = [
        {"key": key, "label": key, "kind": _frame_kind(dtype)}
        for key, dtype in df.schema.items()
    ]
    return records, columns


def _json_value(value: t.Any) -> t.Any:
    import datetime as dt
    name = type(value).__name__
    if name in ("NaTType", "NAType"):
        return None
    if type(value).__module__ == "numpy" and hasattr(value, "item"):
        if getattr(value, "dtype", None) is not None and value.dtype.kind == "M":
            return None if value != value else str(value)
        value = value.item()
    if isinstance(value, float) and value != value:
        return None
    if isinstance(value, (dt.date, dt.datetime, dt.time)):
        return value.isoformat()
    return value


class DataTable(MaterialPaneBase, PaneBase):
    """
    The `DataTable` displays rows of data with search, sorting, paging and
    selection that all run in the browser, plus rich cells: chips, icons,
    avatars, status dots, switches, editable tags, links, buttons and a
    per-row action menu.

    The ``object`` holds the rows, as a list of dicts or any data frame or
    series narwhals supports (pandas, polars, pyarrow, lazy frames...); they
    travel to the browser once. Typing in the search box, sorting and paging don't make a
    round trip; Python hears only about actions: a menu item, a button, a
    switch or tags edit, a row click and the selection. Since every row lives
    in the browser, the `DataTable` suits tables of up to a few thousand rows;
    for larger data, or for editing cells in place, use Panel's ``Tabulator``.

    Each column is a dict with a ``key`` into the rows, a ``label``, a
    ``width`` (``"64px"`` or a share of what is left, ``"2fr"``), an optional
    ``align``, an optional ``hide_below`` width in px under which the table
    leaves the column out, and a ``kind``:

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

    A row's ``"_search"`` text is searched as well as its cells. Any cell
    may carry ``"sort"`` to sort by. Columns sort unless they say
    ``"sortable": False``, and are searched unless ``"searchable": False``.

    Without ``columns``, the table shows every key of the rows (or column of
    the data frame), with numbers and dates as such.

    :References:

    - https://panel-material-ui.holoviz.org/reference/panes/DataTable.html

    :Example:

    >>> DataTable(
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
        panel_material_ui.pane.data_table.LOCALE_TEXT, e.g. to translate it.
        Placeholders in braces, such as {query} or {label}, are filled in.""")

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
        index.""")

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

    _slots = Children(default=[], doc="""
        The components of the slot cells.""")

    priority: t.ClassVar[float | bool | None] = None

    _esm_base = "DataTable.jsx"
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
        self._update_slots()
        self.param.watch(self._update_slots, ["object", "columns", "show_index"])

    @classmethod
    def applies(cls, obj: t.Any) -> float | bool | None:
        # Below Panel's DataFrame (0.3) and JSON (0.1) panes, so pn.panel
        # keeps choosing those; DataTable is picked when asked for.
        if _is_frame(obj):
            return 0.29
        if isinstance(obj, list) and all(isinstance(row, dict) for row in obj):
            return 0.09
        return False

    def _normalized(self) -> tuple[list[dict], list[dict]]:
        rows = self.object
        if _is_frame(rows):
            records, inferred = _frame_records(rows, self.row_key, self.show_index)
        else:
            records = [
                {k: _json_value(v) for k, v in row.items()} for row in (rows or [])
            ]
            inferred = []
            if not self.columns:
                kinds: dict[str, str | None] = {}
                for row in rows or []:
                    for key, value in row.items():
                        if not str(key).startswith("_") and kinds.get(key) is None:
                            kinds[key] = None if value is None else _infer_kind(value)
                inferred = [
                    {"key": key, "label": str(key), "kind": kind or "text"} for key, kind in kinds.items()
                ]
        return records, list(self.columns) or inferred

    def _slot_cells(self, rows: list[dict], columns: list[dict]) -> list[tuple[int, str]]:
        keys = [c["key"] for c in columns if c.get("kind") == "slot"]
        return [
            (i, key) for i, row in enumerate(rows) for key in keys
            if isinstance(row.get(key), Viewable)
        ]

    def _update_slots(self, *events):
        if _is_frame(self.object):
            self._slots = []
            return
        rows, columns = self._normalized()
        self._slots = [rows[i][key] for i, key in self._slot_cells(rows, columns)]

    def _process_param_change(self, params):
        changed = {"object", "columns", "row_key", "show_index"} & set(params)
        locale = params.pop("locale_text", None)
        empty = params.pop("empty", None)
        placeholder = params.pop("search_placeholder", None)
        props = super()._process_param_change(params)
        if changed:
            rows, columns = self._normalized()
            for slot, (i, key) in enumerate(self._slot_cells(rows, columns)):
                rows[i] = {**rows[i], key: {"slot": slot}}
            if changed - {"columns"}:
                props["object"] = rows
            props["columns"] = columns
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
        if not isinstance(msg, dict):
            return
        row = str(msg.get("row", ""))
        kind = msg.get("type")
        if kind == "action":
            calls = [partial(cb, row, str(msg.get("action", ""))) for cb in self._action_callbacks]
        elif kind == "click":
            calls = [partial(cb, row) for cb in self._click_callbacks]
        elif kind == "edit":
            calls = [partial(cb, row, str(msg.get("key", "")), msg.get("value")) for cb in self._edit_callbacks]
        else:
            return
        for call in calls:
            state.execute(call, schedule=False)


__all__ = ["DataTable"]
