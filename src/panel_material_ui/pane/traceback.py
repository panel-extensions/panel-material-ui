from __future__ import annotations

import re
import traceback as _tb
import typing as t

import param
from panel._param import Margin
from panel.theme.base import Design

from ..theme import MaterialDesign
from .base import MaterialPaneBase

_ANSI_ESCAPE = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')


def _exception_line(exc: BaseException) -> str:
    name = type(exc).__name__
    text = str(exc)
    return f"{name}: {text}" if text else name


def _last_exception_line(text: str) -> str:
    # The exception line of a formatted traceback is the last line that is
    # not indented, e.g. "ValueError: bad value".
    for line in reversed(text.strip().splitlines()):
        if line.strip() and not line[0].isspace():
            return line.strip()
    return ""


class Traceback(MaterialPaneBase):
    """
    The `Traceback` displays an error as a Material UI alert, with a title,
    an optional message and a collapsible, copyable traceback.

    It accepts an exception or a formatted traceback as its object; the title
    and the traceback are derived from it unless given explicitly.

    :References:

    - https://mui.com/material-ui/react-alert/

    :Example:

    >>> try:
    ...     1 / 0
    ... except Exception as e:
    ...     Traceback(e, title="Stage 'Fit model' failed")
    """

    object = param.Parameter(default=None, doc="""
        The exception or formatted traceback string to display.""")

    closeable = param.Boolean(default=False, doc="""
        Whether the alert can be dismissed with a close button.""")

    closed = param.Boolean(default=False, doc="""
        Whether the alert has been dismissed.""")

    copy_button = param.Boolean(default=True, doc="""
        Whether to show a button that copies the error to the clipboard.""")

    expanded = param.Boolean(default=False, doc="""
        Whether the traceback is expanded.""")

    margin = Margin(default=(5, 10), doc="""
        Allows to create additional space around the component. May
        be specified as a two-tuple of the form (vertical, horizontal)
        or a four-tuple (top, right, bottom, left).""")

    message = param.String(default=None, allow_None=True, doc="""
        A short message displayed below the title.""")

    severity: t.Literal["error", "warning", "info"] = param.Selector(
        objects=["error", "warning", "info"], default="error", doc="""
        The severity of the alert."""
    )  # type: ignore[assignment]

    title = param.String(default=None, allow_None=True, doc="""
        The title of the alert. Defaults to the exception type and message;
        when a title is given, the exception line is shown below it.""")

    traceback = param.String(default=None, allow_None=True, doc="""
        The traceback to display. Defaults to the traceback of the
        exception, or the object itself if it is a string.""")

    variant: t.Literal["standard", "outlined", "filled"] = param.Selector(
        objects=["standard", "outlined", "filled"], default="standard", doc="""
        The variant of the alert."""
    )  # type: ignore[assignment]

    _summary = param.String(default="", doc="""
        The exception line shown below an explicit title.""")

    _title = param.String(default="", doc="""
        The title to display.""")

    _traceback = param.String(default="", doc="""
        The traceback to display.""")

    _esm_base = "Traceback.jsx"
    _rename = {"object": None, "title": None, "traceback": None}

    def __init__(self, object=None, **params):
        if not {'width', 'sizing_mode'} & set(params):
            params['sizing_mode'] = 'stretch_width'
        super().__init__(object=object, **params)

    @param.depends('object', 'title', 'traceback', watch=True, on_init=True)
    def _update_display(self):
        obj = self.object
        if isinstance(obj, BaseException):
            exception_line = _exception_line(obj)
            if obj.__traceback__ is None:
                trace = ""
            else:
                trace = "".join(_tb.format_exception(type(obj), obj, obj.__traceback__))
        elif obj is None:
            exception_line, trace = "", ""
        else:
            trace = str(obj)
            exception_line = _last_exception_line(trace)
        if self.traceback is not None:
            trace = self.traceback
            exception_line = exception_line or _last_exception_line(trace)
        exception_line = _ANSI_ESCAPE.sub('', exception_line)
        if self.title is None:
            title, summary = exception_line, ""
        else:
            title = self.title
            summary = "" if exception_line == title else exception_line
        self.param.update(
            _summary=summary,
            _title=title,
            _traceback=_ANSI_ESCAPE.sub('', trace).rstrip(),
        )


if hasattr(Design, 'component_roles'):
    MaterialDesign.component_roles = {**MaterialDesign.component_roles, 'traceback': Traceback}


__all__ = ["Traceback"]
