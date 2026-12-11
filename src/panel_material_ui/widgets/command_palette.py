from __future__ import annotations

import inspect
import logging
import typing as t
from collections import defaultdict
from collections.abc import Callable, Sequence

import param
from panel._param import Margin
from panel.io.state import state

from ..base import COLORS, ColorType
from .base import MaterialWidget

logger = logging.getLogger(__name__)

_ITEM_KEYS = ("id", "label", "description", "icon", "shortcut", "group", "disabled", "keywords", "hint")
_SHORTCUT_KEYS = ("id", "label", "keys", "group", "disabled", "allow_in_input", "prevent_default")

#: The text the palette shows or reads out, keyed by what it is for.
LOCALE_TEXT = {
    "commands": "Commands",
    "command_palette": "Command palette",
    "keyboard_shortcuts": "Keyboard shortcuts",
    "navigate": "to navigate",
    "select": "to select",
    "close": "to close",
    "show_shortcuts": "for shortcuts",
    "escape": "Esc",
    "enter": "Enter",
}


def _normalize_keys(keys: str | Sequence[str] | None) -> list[str]:
    """Normalize a key chord string (e.g. ``'Mod+Shift+Z'``) or sequence into a list of key tokens."""
    if keys is None:
        return []
    if isinstance(keys, str):
        text = keys.strip()
        if not text:
            return []
        if text == "+":
            return ["+"]
        parts: list[str] = []
        current = ""
        i = 0
        while i < len(text):
            ch = text[i]
            if ch == "+":
                if current.strip():
                    parts.append(current.strip())
                    current = ""
                elif i == len(text) - 1:
                    parts.append("+")
            else:
                current += ch
            i += 1
        if current.strip():
            parts.append(current.strip())
        return parts
    return [str(k).strip() for k in keys if str(k).strip()]


def _is_chord_string(key: t.Any) -> bool:
    return isinstance(key, str) and "+" in key.strip() and key.strip() != "+"


def _normalize_chords(keys: str | Sequence[t.Any] | None) -> list[list[str]]:
    """
    Normalize one key chord or several alternative chords into a list of chords.

    ``'Mod+K'`` and ``['Mod', 'K']`` are one chord. A sequence of chord strings
    (``['Mod+Shift+Z', 'Ctrl+Y']``) or of key sequences (``[['Mod', 'Shift', 'Z'], ['Ctrl', 'Y']]``)
    gives alternatives that all trigger the same shortcut.
    """
    if keys is None or isinstance(keys, str):
        chord = _normalize_keys(keys)
        return [chord] if chord else []
    keys = list(keys)
    if any(isinstance(k, (list, tuple)) or _is_chord_string(k) for k in keys):
        chords = [_normalize_keys(k) for k in keys]
        return [c for c in chords if c]
    chord = _normalize_keys(keys)
    return [chord] if chord else []


class CommandPalette(MaterialWidget):
    """
    The `CommandPalette` widget renders a search trigger that opens a keyboard-driven
    command palette dialog (⌘K / Ctrl+K by default) with fuzzy search, grouped
    commands, and optional standalone application keyboard shortcuts.

    Commands are passed in ``items`` as dictionaries (or strings) and filtered
    client-side. When the user selects a command, ``value`` is updated and any
    ``on_click`` callbacks are invoked with the original item. Standalone keyboard
    shortcuts declared in ``shortcuts`` (or registered via ``register_shortcut``)
    trigger ``on_shortcut`` callbacks in Python when pressed outside text inputs.
    When ``query_label`` is set, the typed query is also offered as an item and
    sent to ``on_query`` callbacks.

    Only one palette per page should keep the global ``shortcut``; set it to
    ``None`` on the others, otherwise they all open together.

    :References:

    - https://panel-material-ui.holoviz.org/reference/menus/CommandPalette.html

    :Example:

    >>> pmui.CommandPalette(
    ...     items=[
    ...         {"id": "save", "label": "Save", "icon": "save", "group": "Actions", "shortcut": ["Mod", "S"]},
    ...         {"id": "theme", "label": "Toggle dark mode", "icon": "dark_mode", "group": "Actions"},
    ...     ]
    ... )
    """

    color: ColorType = param.Selector(
        default="primary",
        objects=COLORS,
        doc="The theme color used for active highlights and focus outlines.",
    )  # type: ignore[assignment]

    compact = param.Boolean(
        default=False,
        doc="Whether to render the trigger as a compact icon button instead of a search field.",
    )

    empty_text = param.String(
        default="No matching commands",
        doc="Text displayed in the palette when no commands match the current query.",
    )

    help_shortcut = param.String(
        default="?",
        allow_None=True,
        doc="""
        Single-key shortcut (outside text inputs, or when the palette search query is empty)
        that opens the keyboard shortcuts reference view when ``shortcuts`` is non-empty.
        Set to ``None`` or ``''`` to disable.""",
    )

    items = param.List(
        default=[],
        doc="""
        Command entries shown in the palette. Each entry may be a string or a dict with
        ``label`` (required) and optional ``id``, ``description``, ``icon``, ``shortcut``
        (key sequence or ``'Mod+S'`` string), ``group``, ``disabled``, ``keywords``, and
        ``hint`` keys. Any additional keys are preserved on ``value`` and in ``on_click``
        callbacks.""",
    )

    locale_text = param.Dict(default={}, doc="""
        Text the palette shows or reads out, overriding the defaults in
        ``panel_material_ui.widgets.command_palette.LOCALE_TEXT``, e.g. to translate it.""")

    margin = Margin(default=0)

    max_results_per_group = param.Integer(
        default=None,
        bounds=(1, None),
        allow_None=True,
        doc="Maximum number of matching commands displayed per group (``None`` shows all).",
    )

    open = param.Boolean(
        default=False,
        doc="Whether the command palette dialog is currently open.",
    )

    placeholder = param.String(
        default="Search commands...",
        doc="Placeholder text shown in the trigger field and dialog search input.",
    )

    query_icon = param.String(
        default="search",
        allow_None=True,
        doc="Icon of the item that offers the typed query when ``query_label`` is set.",
    )

    query_label = param.String(
        default=None,
        allow_None=True,
        doc="""
        When set, the typed query is also offered as an item titled
        ``'<query_label>: "<query>"'``. It comes first when nothing matches or the
        query has three or more words, and last otherwise. Choosing it calls the
        ``on_query`` callbacks with the query.""",
    )

    shortcut = param.ClassSelector(
        default=["Mod", "K"],
        class_=(list, str),
        allow_None=True,
        doc="""
        Global keyboard shortcut that toggles the command palette, given as a list of keys
        (e.g. ``['Mod', 'K']``) or a ``+``-separated string (e.g. ``'Mod+K'``). ``'Mod'``
        maps to Command on macOS and Control on Windows/Linux. Set to ``None`` to disable.""",
    )

    shortcuts = param.List(
        default=[],
        doc="""
        Application keyboard shortcuts listed in the shortcuts panel and optionally bound
        globally. Each entry is a dict with ``keys`` (list or ``+``-separated string, or a
        list of such chords as alternatives, e.g. ``['Mod+Shift+Z', 'Ctrl+Y']``) and
        ``label``, plus optional ``id`` (when set, pressing the shortcut invokes Python
        callbacks), ``group``, ``disabled``, ``allow_in_input``, and ``prevent_default``.""",
    )

    show_shortcuts = param.Boolean(
        default=True,
        doc="Whether to show the keyboard shortcuts reference column beside results when ``shortcuts`` is non-empty.",
    )

    show_trigger = param.Boolean(
        default=True,
        doc="Whether to render the trigger button. Set to ``False`` for a keyboard-only command palette.",
    )

    size: t.Literal["small", "medium", "large"] = param.Selector(
        default="medium",
        objects=["small", "medium", "large"],
        doc="Visual size of the trigger button.",
    )  # type: ignore[assignment]

    value = param.ClassSelector(
        default=None,
        class_=(dict, str),
        allow_None=True,
        doc="The most recently selected command item from ``items``.",
    )

    width = param.Integer(
        default=None,
        doc="Optional explicit width of the trigger button in pixels.",
    )

    _esm_base = "CommandPalette.jsx"

    _rename = {"value": None}

    _source_transforms = {"value": None, "items": None, "shortcuts": None}

    def __init__(
        self,
        *,
        on_click: Callable[[t.Any], t.Any] | None = None,
        on_open: Callable[[], t.Any] | None = None,
        on_query: Callable[[str], t.Any] | None = None,
        on_shortcut: Callable[[dict[str, t.Any]], t.Any] | None = None,
        **params,
    ):
        super().__init__(**params)
        self._on_click_callbacks: list[Callable[[t.Any], t.Any]] = []
        self._on_open_callbacks: list[Callable[[], t.Any]] = []
        self._on_query_callbacks: list[Callable[[str], t.Any]] = []
        self._on_shortcut_callbacks: list[Callable[[dict[str, t.Any]], t.Any]] = []
        self._shortcut_id_callbacks: dict[str, list[Callable[[dict[str, t.Any]], t.Any]]] = defaultdict(list)
        if on_click is not None:
            self.on_click(on_click)
        if on_open is not None:
            self.on_open(on_open)
        if on_query is not None:
            self.on_query(on_query)
        if on_shortcut is not None:
            self.on_shortcut(on_shortcut)
        self.param.watch(self._prune_shortcut_callbacks, "shortcuts")
        self.param.watch(self._open_changed, "open")

    @staticmethod
    def _serialize_item(item: t.Any) -> dict[str, t.Any]:
        if isinstance(item, str):
            return {"label": item}
        if not isinstance(item, dict):
            return {"label": str(item)}
        out: dict[str, t.Any] = {}
        for key in _ITEM_KEYS:
            if key not in item or item[key] is None:
                continue
            val = item[key]
            if key == "shortcut":
                chords = _normalize_chords(val)
                if chords:
                    out["shortcut"] = chords
            elif key == "keywords":
                if isinstance(val, (list, tuple, set)):
                    out["keywords"] = " ".join(str(k) for k in val)
                else:
                    out["keywords"] = str(val)
            elif key == "disabled":
                if val:
                    out["disabled"] = True
            else:
                out[key] = str(val) if key in ("id", "label", "description", "icon", "group", "hint") else val
        if "label" not in out:
            out["label"] = ""
        return out

    @staticmethod
    def _serialize_shortcut(entry: t.Any) -> dict[str, t.Any]:
        if not isinstance(entry, dict):
            return {}
        out: dict[str, t.Any] = {}
        for key in _SHORTCUT_KEYS:
            if key not in entry or entry[key] is None:
                continue
            val = entry[key]
            if key == "keys":
                chords = _normalize_chords(val)
                if chords:
                    out["keys"] = chords
            elif key in ("disabled", "allow_in_input", "prevent_default"):
                out[key] = bool(val)
            else:
                out[key] = str(val)
        return out

    def _process_param_change(self, params: dict[str, t.Any]) -> dict[str, t.Any]:
        props = super()._process_param_change(params)
        if "items" in props:
            props["items"] = [self._serialize_item(item) for item in (props["items"] or [])]
        if "shortcuts" in props:
            serialized = [self._serialize_shortcut(s) for s in (props["shortcuts"] or [])]
            props["shortcuts"] = [s for s in serialized if s.get("keys")]
        if "shortcut" in props:
            props["shortcut"] = _normalize_keys(props["shortcut"])
        if "locale_text" in props:
            props["locale_text"] = {**LOCALE_TEXT, **(props["locale_text"] or {})}
        return props

    def on_click(self, callback: Callable[[t.Any], t.Any]) -> None:
        """
        Register a callback invoked with the chosen item when a command is selected.

        Parameters
        ----------
        callback: callable
            Function accepting the selected item (dict or string from ``items``).
        """
        self._on_click_callbacks.append(callback)

    def remove_on_click(self, callback: Callable[[t.Any], t.Any]) -> None:
        """
        Remove a previously registered ``on_click`` callback.

        Parameters
        ----------
        callback: callable
            The callback to remove.
        """
        self._on_click_callbacks.remove(callback)

    def on_open(self, callback: Callable[[], t.Any]) -> None:
        """
        Register a callback invoked whenever the command palette opens.

        If the callback returns a list, ``items`` is updated with the returned list.

        Parameters
        ----------
        callback: callable
            Zero-argument callable, optionally returning an updated list of items.
        """
        self._on_open_callbacks.append(callback)

    def remove_on_open(self, callback: Callable[[], t.Any]) -> None:
        """
        Remove a previously registered ``on_open`` callback.

        Parameters
        ----------
        callback: callable
            The callback to remove.
        """
        self._on_open_callbacks.remove(callback)

    def on_query(self, callback: Callable[[str], t.Any]) -> None:
        """
        Register a callback invoked with the typed query when the user chooses
        the query item offered when ``query_label`` is set.

        Parameters
        ----------
        callback: callable
            Function accepting the query string.
        """
        self._on_query_callbacks.append(callback)

    def remove_on_query(self, callback: Callable[[str], t.Any]) -> None:
        """
        Remove a previously registered ``on_query`` callback.

        Parameters
        ----------
        callback: callable
            The callback to remove.
        """
        self._on_query_callbacks.remove(callback)

    def on_shortcut(self, callback: Callable[[dict[str, t.Any]], t.Any]) -> None:
        """
        Register a callback invoked when any registered standalone keyboard shortcut fires.

        Parameters
        ----------
        callback: callable
            Function accepting the matched shortcut dictionary from ``shortcuts``.
        """
        self._on_shortcut_callbacks.append(callback)

    def remove_on_shortcut(self, callback: Callable[[dict[str, t.Any]], t.Any]) -> None:
        """
        Remove a previously registered ``on_shortcut`` callback.

        Parameters
        ----------
        callback: callable
            The callback to remove.
        """
        self._on_shortcut_callbacks.remove(callback)

    def register_shortcut(
        self,
        keys: str | Sequence[str],
        label: str,
        callback: Callable[[dict[str, t.Any]], t.Any] | None = None,
        *,
        id: str | None = None,
        group: str = "",
        disabled: bool = False,
        allow_in_input: bool = False,
        prevent_default: bool = True,
    ) -> str:
        """
        Register a standalone keyboard shortcut on this palette.

        Parameters
        ----------
        keys: str or sequence
            Key chord such as ``'Mod+S'`` or ``['Mod', 'Shift', 'Z']``, or a list of
            alternative chords such as ``['Mod+Shift+Z', 'Ctrl+Y']``.
        label: str
            Human-readable description shown in the shortcuts panel.
        callback: callable, optional
            Optional callback invoked with the shortcut entry when triggered. It
            replaces any callback registered earlier under the same ``id``.
        id: str, optional
            Unique identifier for the shortcut; defaults to the normalized (first) key chord.
        group: str, optional
            Section heading in the shortcuts panel.
        disabled: bool, default False
            Whether the shortcut starts disabled.
        allow_in_input: bool, default False
            Whether the shortcut fires while focus is inside an input element.
        prevent_default: bool, default True
            Whether to call ``event.preventDefault()`` when the shortcut matches.

        Returns
        -------
        str
            The shortcut identifier.
        """
        chords = _normalize_chords(keys)
        if not chords:
            raise ValueError("Shortcut keys must not be empty.")
        shortcut_id = id if id is not None else "+".join(chords[0])
        entry: dict[str, t.Any] = {
            "id": shortcut_id,
            "keys": chords[0] if len(chords) == 1 else chords,
            "label": label,
            "disabled": disabled,
            "allow_in_input": allow_in_input,
            "prevent_default": prevent_default,
        }
        if group:
            entry["group"] = group
        self._shortcut_id_callbacks.pop(shortcut_id, None)
        if callback is not None:
            self._shortcut_id_callbacks[shortcut_id].append(callback)
        updated = [s for s in self.shortcuts if not (isinstance(s, dict) and s.get("id") == shortcut_id)]
        updated.append(entry)
        self.shortcuts = updated
        return shortcut_id

    def unregister_shortcut(self, shortcut_id: str) -> None:
        """
        Remove a previously registered shortcut and its per-id callbacks.

        Parameters
        ----------
        shortcut_id: str
            Identifier of the shortcut to remove.
        """
        self._shortcut_id_callbacks.pop(shortcut_id, None)
        self.shortcuts = [
            s for s in self.shortcuts if not (isinstance(s, dict) and s.get("id") == shortcut_id)
        ]

    def _prune_shortcut_callbacks(self, event: param.parameterized.Event) -> None:
        ids = {str(s["id"]) for s in event.new or [] if isinstance(s, dict) and s.get("id") is not None}
        for shortcut_id in list(self._shortcut_id_callbacks):
            if shortcut_id not in ids:
                del self._shortcut_id_callbacks[shortcut_id]

    def _run_callback(
        self, fn: Callable[..., t.Any], *args: t.Any, on_result: Callable[[t.Any], None] | None = None
    ) -> None:
        if inspect.iscoroutinefunction(fn):
            async def run() -> None:
                try:
                    result = await fn(*args)
                except Exception as exc:
                    logger.exception("CommandPalette callback errored: %s", exc)
                    return
                if on_result is not None:
                    on_result(result)
        else:
            def run() -> None:
                try:
                    result = fn(*args)
                except Exception as exc:
                    logger.exception("CommandPalette callback errored: %s", exc)
                    return
                if on_result is not None:
                    on_result(result)
        state.execute(run)

    def _update_items(self, result: t.Any) -> None:
        if isinstance(result, list) and result != self.items:
            self.items = result

    def _open_changed(self, event: param.parameterized.Event) -> None:
        if event.new and not event.old:
            self._handle_open()

    def _handle_open(self) -> None:
        for fn in list(self._on_open_callbacks):
            self._run_callback(fn, on_result=self._update_items)

    def _handle_select(self, msg: dict[str, t.Any]) -> None:
        idx = msg.get("index")
        if not isinstance(idx, int) or isinstance(idx, bool) or not (0 <= idx < len(self.items)):
            return
        item = self.items[idx]
        serialized = self._serialize_item(item)
        # The browser may still show an older list, so check it chose the item now at that index.
        if serialized.get("disabled") or serialized["label"] != msg.get("label"):
            return
        msg_id = msg.get("id")
        if serialized.get("id") != (None if msg_id is None else str(msg_id)):
            return
        self.value = item
        for fn in list(self._on_click_callbacks):
            self._run_callback(fn, item)

    def _handle_query(self, msg: dict[str, t.Any]) -> None:
        query = msg.get("query")
        if not self.query_label or not isinstance(query, str) or not query.strip():
            return
        for fn in list(self._on_query_callbacks):
            self._run_callback(fn, query.strip())

    def _handle_shortcut(self, msg: dict[str, t.Any]) -> None:
        shortcut_id = msg.get("id")
        if not isinstance(shortcut_id, str) or not shortcut_id:
            return
        matched = next(
            (
                s for s in self.shortcuts
                if isinstance(s, dict) and s.get("id") == shortcut_id and not s.get("disabled")
            ),
            None,
        )
        if matched is None:
            return
        for fn in list(self._shortcut_id_callbacks.get(shortcut_id, ())):
            self._run_callback(fn, matched)
        for fn in list(self._on_shortcut_callbacks):
            self._run_callback(fn, matched)

    def _handle_msg(self, msg: t.Any) -> None:
        if self.disabled or not isinstance(msg, dict):
            return
        kind = msg.get("type")
        if kind == "open":
            self._handle_open()
        elif kind == "select":
            self._handle_select(msg)
        elif kind == "query":
            self._handle_query(msg)
        elif kind == "shortcut":
            self._handle_shortcut(msg)


__all__ = ["CommandPalette"]
