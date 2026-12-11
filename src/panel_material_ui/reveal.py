from __future__ import annotations

import typing as t

import param

from .base import COLORS, ColorType, MaterialComponent


class Reveal(MaterialComponent):
    """
    The `Reveal` scrolls to the elements on the page carrying a CSS
    class and briefly outlines them, e.g. to point users at the cards
    that need their attention.

    It renders nothing itself; place it anywhere in the app and call
    `scroll_to` with a CSS class. Elements are found across Panel's
    shadow roots. Users who prefer reduced motion get an instant jump
    and an outline without a fade.

    :References:

    - https://panel-material-ui.holoviz.org/reference/global/Reveal.html

    :Example:

    >>> reveal = Reveal()
    >>> card = Card(..., css_classes=["needs-review"])
    >>> reveal.scroll_to("needs-review")
    """

    color: ColorType = param.Selector(default="primary", objects=COLORS, doc="""
        The theme color of the outline.""")  # type: ignore[assignment]

    duration = param.Integer(default=2200, bounds=(0, None), doc="""
        Milliseconds the outline is shown before it fades.""")

    settled = param.Boolean(default=False, doc="""
        Whether ``scroll_to`` waits until the target element stops moving or
        resizing before scrolling.""")

    settle_timeout = param.Integer(default=3000, bounds=(0, None), doc="""
        Maximum milliseconds to wait for the target element to settle before
        scrolling anyway when ``settled=True``.""")

    sticky_class = param.String(default="", doc="""
        Optional CSS class of sticky bars whose height should be cleared above
        the scrolled target so it does not land underneath them. This matters
        for ``block='start'`` or ``'nearest'``; with the default
        ``block='center'`` the target already lands below the bars.""")

    _esm_base = "Reveal.jsx"

    def __init__(self, **params):
        params.setdefault("margin", 0)
        params.setdefault("width", 0)
        params.setdefault("height", 0)
        super().__init__(**params)

    def scroll_to(
        self,
        css_class: str,
        highlight: bool = True,
        focus: bool = False,
        block: t.Literal["start", "center", "end", "nearest"] = "center",
        settled: bool | None = None,
        settle_timeout: int | None = None,
        sticky_class: str | None = None,
    ) -> None:
        """
        Scroll to the first element carrying `css_class` and outline every one.

        Parameters
        ----------
        css_class: str
            The CSS class marking the elements, e.g. set via `css_classes`.
        highlight: bool
            Whether to briefly outline the elements.
        focus: bool
            Whether to move keyboard focus to the first element, so screen
            reader users land on it too.
        block: str
            Where the first element is aligned in the scrolled area.
        settled: bool | None
            Whether to wait until the target element stops moving or resizing
            before scrolling. Defaults to the component's `settled` parameter.
        settle_timeout: int | None
            Maximum milliseconds to wait for the element to settle before
            scrolling anyway. Defaults to the component's `settle_timeout`
            parameter.
        sticky_class: str | None
            Optional CSS class of sticky bars to clear above the target when
            scrolling with `block='start'` or `'nearest'`. Defaults to the
            component's `sticky_class` parameter.
        """
        msg: dict[str, t.Any] = {
            "css_class": css_class,
            "highlight": highlight,
            "focus": focus,
            "block": block,
        }
        use_settled = self.settled if settled is None else settled
        if use_settled:
            msg["settled"] = True
            msg["timeout"] = self.settle_timeout if settle_timeout is None else settle_timeout
        use_sticky = self.sticky_class if sticky_class is None else sticky_class
        if use_sticky:
            msg["sticky_class"] = use_sticky
        self._send_msg(msg)


__all__ = ["Reveal"]
