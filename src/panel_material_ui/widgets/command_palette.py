from __future__ import annotations

import inspect
import logging
import typing as t
from collections import defaultdict
from collections.abc import Callable, Sequence
from functools import partial

import param
from panel._param import Margin
from panel.io.state import state

from ..base import COLORS, ColorType
from .base import MaterialWidget

logger = logging.getLogger(__name__)

_ITEM_KEYS = ("id", "label", "description", "icon", "shortcut", "group", "disabled", "keywords", "hint")
_SHORTCUT_KEYS = ("id", "label", "keys", "group", "disabled", "allow_in_input", "prevent_default")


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
        globally. Each entry is a dict with ``keys`` (list or ``+``-separated string) and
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

    value = param.Parameter(
        default=None,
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
        on_shortcut: Callable[[dict[str, t.Any]], t.Any] | None = None,
        **params,
    ):
        super().__init__(**params)
        self._on_click_callbacks: list[Callable[[t.Any], t.Any]] = []
        self._on_open_callbacks: list[Callable[[], t.Any]] = []
        self._on_shortcut_callbacks: list[Callable[[dict[str, t.Any]], t.Any]] = []
        self._shortcut_id_callbacks: dict[str, list[Callable[[dict[str, t.Any]], t.Any]]] = defaultdict(list)
        if on_click is not None:
            self.on_click(on_click)
        if on_open is not None:
            self.on_open(on_open)
        if on_shortcut is not None:
            self.on_shortcut(on_shortcut)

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
                keys = _normalize_keys(val)
                if keys:
                    out["shortcut"] = keys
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
                keys = _normalize_keys(val)
                if keys:
                    out["keys"] = keys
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
        keys: str or sequence of str
            Key chord such as ``'Mod+S'`` or ``['Mod', 'Shift', 'Z']``.
        label: str
            Human-readable description shown in the shortcuts panel.
        callback: callable, optional
            Optional callback invoked with the shortcut entry when triggered.
        id: str, optional
            Unique identifier for the shortcut; defaults to the normalized key chord.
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
        normalized = _normalize_keys(keys)
        if not normalized:
            raise ValueError("Shortcut keys must not be empty.")
        shortcut_id = id if id is not None else "+".join(normalized)
        entry: dict[str, t.Any] = {
            "id": shortcut_id,
            "keys": normalized,
            "label": label,
            "disabled": disabled,
            "allow_in_input": allow_in_input,
            "prevent_default": prevent_default,
        }
        if group:
            entry["group"] = group
        updated = [s for s in self.shortcuts if not (isinstance(s, dict) and s.get("id") == shortcut_id)]
        updated.append(entry)
        self.shortcuts = updated
        if callback is not None:
            self._shortcut_id_callbacks[shortcut_id].append(callback)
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

    def _run_callback(self, fn: Callable[..., t.Any], *args: t.Any) -> None:
        try:
            state.execute(partial(fn, *args))
        except Exception as exc:
            logger.exception("CommandPalette callback errored: %s", exc)

    def _handle_open(self) -> None:
        for fn in list(self._on_open_callbacks):
            try:
                if inspect.iscoroutinefunction(fn):
                    async def _run_async(cb=fn):
                        result = await cb()
                        if isinstance(result, list) and result != self.items:
                            self.items = result

                    state.execute(_run_async)
                else:
                    result = fn()
                    if isinstance(result, list) and result != self.items:
                        self.items = result
            except Exception as exc:
                logger.exception("CommandPalette on_open callback errored: %s", exc)

    def _handle_select(self, msg: dict[str, t.Any]) -> None:
        idx = msg.get("index")
        if not isinstance(idx, int) or isinstance(idx, bool) or not (0 <= idx < len(self.items)):
            return
        item = self.items[idx]
        msg_id = msg.get("id")
        if isinstance(item, dict):
            if item.get("disabled"):
                return
            if msg_id is not None and "id" in item and str(item["id"]) != str(msg_id):
                return
        self.value = item
        for fn in list(self._on_click_callbacks):
            self._run_callback(fn, item)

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
        elif kind == "shortcut":
            self._handle_shortcut(msg)


__all__ = ["CommandPalette"]
