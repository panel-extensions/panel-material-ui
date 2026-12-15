import typing as t

import param
from panel.util.parameters import get_params_to_inherit
from typing_extensions import Self

from ..base import COLORS, ColorType, ThemedTransform
from .base import MaterialWidget


class _ValueVariant(MaterialWidget):
    """
    Keeps the `variant` in sync with the `value` unless the user
    explicitly chose one of the `_explicit_variants` or bound `variant`
    to a reference.
    """

    _explicit_variants: t.ClassVar[tuple[str, ...]] = ()

    __abstract = True

    def __init__(self, **params):
        self._syncing_variant = False
        super().__init__(**params)
        self._variant_explicit = self._variant_bound or (
            "variant" in params and self.variant in self._explicit_variants
        )
        if self._derive_on_init(params):
            self._sync_variant()
        self.param.watch(self._value_or_variant_changed, ["value", "variant"], onlychanged=False)

    @property
    def _variant_bound(self) -> bool:
        return "variant" in self._param__private.refs

    def _derive_on_init(self, params) -> bool:
        return True

    def _derived_variant(self) -> str:
        raise NotImplementedError

    def _value_or_variant_changed(self, *events):
        if self._syncing_variant:
            return
        events = [event for event in events if event.type != "triggered"]
        for event in events:
            if event.name == "variant":
                self._variant_explicit = self._variant_bound or event.new in self._explicit_variants
        if any(event.name == "value" for event in events):
            self._sync_variant()

    def _sync_variant(self):
        if self._variant_explicit or self._variant_bound:
            return
        self._syncing_variant = True
        try:
            self.variant = self._derived_variant()
        finally:
            self._syncing_variant = False

    def clone(self, **params) -> Self:
        inherited = get_params_to_inherit(self)
        inherited.pop("variant", None)
        if self._variant_bound:
            inherited["variant"] = self._param__private.refs["variant"]
        elif self._variant_explicit:
            inherited["variant"] = self.variant
        elif self.variant == "determinate":
            # A value equal to the default is not inherited but must still be
            # passed for the clone to derive the same variant.
            inherited.setdefault("value", self.value)
        return type(self)(**dict(inherited, **params))


class CircularProgress(_ValueVariant):
    """
    The `CircularProgress` provides a visual representation as a spinner of the loading status.

    :References:

    - https://panel-material-ui.holoviz.org/reference/indicators/CircularProgress.html
    - https://panel.holoviz.org/reference/indicators/CircularProgress.html
    - https://mui.com/material-ui/react-progress/#circular

    A boolean `value` spins (`True`) or idles (`False`) in the
    indeterminate variant, a number shows determinate progress, unless
    `variant` is set explicitly.

    :Example:

    >>> CircularProgress(color='success')
    """

    bgcolor: t.Literal["light", "dark"] | None = param.Selector(default=None, objects=[None, "light", "dark"], doc="""
        The background color of the loading spinner.""")  # type: ignore[assignment]

    color: ColorType = param.Selector(objects=COLORS, default="primary", doc="""
        The color of the loading indicator.""")  # type: ignore[assignment]

    size = param.Integer(default=40, doc="""
        The size of the loading spinner.""")

    thickness = param.Number(default=3.6, doc="""
        The thickness of the loading spinner.""")

    value = param.Number(default=0, bounds=(0, 100), doc="""
        The value of the loading indicator.""")

    variant: t.Literal["determinate", "indeterminate"] = param.Selector(default="indeterminate", objects=["determinate", "indeterminate"], doc="""
        The variant of the loading indicator.""")  # type: ignore[assignment]

    width = param.Integer(default=None)

    with_label = param.Boolean(default=False, doc="""
        Whether to show a label indicating the progress.""")

    # Bokeh treats True == 1 and False == 0 as unchanged, so the type of the
    # value is synced separately.
    _boolean_value = param.Boolean(default=False)

    _esm_base = "CircularProgress.jsx"
    _esm_transforms = [ThemedTransform]

    _explicit_variants = ("determinate", "indeterminate")

    def __init__(self, **params):
        super().__init__(**params)
        self._sync_value_type()
        self.param.watch(self._sync_value_type, "value", onlychanged=False)

    def _sync_value_type(self, *events):
        self._boolean_value = isinstance(self.value, bool)

    def _derive_on_init(self, params) -> bool:
        return "value" in params

    def _derived_variant(self) -> str:
        return "indeterminate" if isinstance(self.value, bool) else "determinate"


class LinearProgress(_ValueVariant):
    """
    The `LinearProgress` widget displays the progress towards some target
    based on the current `value` and the `max` value.

    :References:

    - https://panel-material-ui.holoviz.org/reference/indicators/Progress.html
    - https://panel.holoviz.org/reference/indicators/LinearProgress.html
    - https://mui.com/material-ui/react-progress/#linear

    A `value` of `None` or -1 shows the indeterminate variant and any
    other value the determinate variant, unless `variant` is set
    explicitly to "indeterminate", "buffer" or "query".

    :Example:

    >>> LinearProgress(value=20, color="primary")
    """

    active = param.Boolean(default=True, doc="""
        Whether to animate the bar when in indeterminate mode.""")

    color: ColorType = param.Selector(objects=COLORS, default="primary", doc="""
        The color of the progress bar.""")  # type: ignore[assignment]

    max = param.Number(default=100, bounds=(0, None), inclusive_bounds=(False, True), doc="Maximum progress value.")

    value = param.Number(default=-1, bounds=(-1, None), allow_None=True, doc="""
        The value of the progress bar; None or -1 make it indeterminate.""")

    value_buffer = param.Number(default=-1, bounds=(-1, None), doc="""
        The buffer of the progress bar (if variant="buffer").""")

    variant: t.Literal["determinate", "indeterminate", "buffer", "query"] = param.Selector(
        default="determinate", objects=["determinate", "indeterminate", "buffer", "query"], doc="""
        The variant of the progress bar.""")  # type: ignore[assignment]

    _esm_base = "LinearProgress.jsx"
    _esm_transforms = [ThemedTransform]

    _explicit_variants = ("indeterminate", "buffer", "query")

    def _derived_variant(self) -> str:
        return "indeterminate" if self.value is None or self.value == -1 else "determinate"


Progress = LinearProgress
LoadingSpinner = CircularProgress

__all__ = [
    "CircularProgress",
    "LinearProgress",
    "LoadingSpinner",
    "Progress"
]
