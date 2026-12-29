from __future__ import annotations

import re
import typing as t
from collections.abc import Mapping

import param
from panel.util import indexOf, isIn
from panel.util.parameters import get_params_to_inherit
from panel.widgets.base import Widget
from panel.widgets.select import NestedSelect as _PnNestedSelect
from panel.widgets.select import Select as _PnSelect
from panel.widgets.select import SingleSelectBase as _PnSingleSelectBase
from panel.widgets.select import ToggleGroup as _PnToggleGroup
from panel.widgets.select import _MultiSelectBase as _PnMultiSelectBase
from typing_extensions import Self

from .._utils import ICON_TOKEN_PATTERN, edit_readonly_params
from ..base import COLORS, ColorType, LoadingTransform, ThemedTransform
from .base import MaterialWidget, _NotchedLabelMixin
from .button import _ButtonLike, _ButtonVariant


class MaterialSingleSelectBase(MaterialWidget, _PnSingleSelectBase):
    """
    Base class for Material UI single-select widgets.

    This class combines Material UI styling with Panel's single select functionality.
    It provides the foundation for widgets that allow selecting a single value from
    a list of options, such as dropdown selects and autocomplete inputs.

    This is an abstract base class and should not be used directly.
    """

    value = param.Parameter(default=None, allow_None=True, doc="The selected value.")

    _allows_values = False
    _constants = {"loading_inset": -6}

    __abstract = True


class MaterialMultiSelectBase(MaterialWidget, _PnMultiSelectBase):
    """
    Base class for Material UI multi-select widgets.

    This class combines Material UI styling with Panel's multi-select functionality.
    It provides the foundation for widgets that allow selecting multiple values from
    a list of options, such as multi-select dropdowns and autocomplete inputs.

    This is an abstract base class and should not be used directly.
    """

    value = param.List(default=[], allow_None=True, doc="The selected values.")  # type: ignore[assignment]

    _constants = {"loading_inset": -6}

    _rename: t.ClassVar[Mapping[str, str | None]] = {"name": "name"}

    _allows_values = False

    __abstract = True

    def __init__(self, **params):
        if params.get('value') is None:
            params['value'] = []
        super().__init__(**params)


class AutocompleteInput(_NotchedLabelMixin, MaterialSingleSelectBase):
    """
    The `AutocompleteInput` widget allows searching and selecting a single value
    from a list of `options`.

    It falls into the broad category of single-value, option-selection widgets
    that provide a compatible API and include the  `Select`,
    `RadioBoxGroup` and `RadioButtonGroup` widgets.

    :References:

    - https://panel-material-ui.holoviz.org/reference/widgets/AutocompleteInput.html
    - https://panel.holoviz.org/reference/widgets/AutocompleteInput.html
    - https://mui.com/material-ui/react-autocomplete/

    :Example:

    >>> AutocompleteInput(
    ...     label='Study', options=['Biology', 'Chemistry', 'Physics'],
    ... )
    """

    case_sensitive = param.Boolean(default=True, doc="""
        Enable or disable case sensitivity.""")

    error_state = param.Boolean(
        default=False,
        doc="""
        Whether to display in error state.""",
    )

    helper_text = param.String(default="", doc="""
        Helper text displayed below the input field.""")

    color: ColorType = param.Selector(
        objects=COLORS, default="primary", doc="The color of the autocomplete input."
    )  # type: ignore[assignment]

    lazy_search = param.Boolean(default=False, doc="""
        If True, search queries are sent to the backend for processing.
        This is useful when options are large or need server-side filtering.""")

    min_characters = param.Integer(default=2, doc="""
        The number of characters a user must type before
        completions are presented.""")

    placeholder = param.String(default="", doc="""
        Placeholder for empty input field.""")

    restrict = param.Boolean(default=True, doc="""
        Set to False in order to allow users to enter text that is not
        present in the list of completion strings.""")

    search_strategy: t.Literal['starts_with', 'includes'] = param.Selector(default='starts_with',
        objects=['starts_with', 'includes'], doc="""
        Define how to search the list of completion strings. The default option
        `"starts_with"` means that the user's text must match the start of a
        completion string. Using `"includes"` means that the user's text can
        match any substring of a completion string.""")  # type: ignore[assignment]

    size: t.Literal['small', 'medium', 'large'] = param.Selector(objects=["small", "medium", "large"], default="medium", doc="""
        Size of the input field. Options:
        - 'small': Compact size for dense layouts
        - 'medium': Standard size (default  for most use cases)
        - 'large': Larger size for more visibility""")  # type: ignore[assignment]

    value_input = param.Parameter(default="", readonly=True, doc="""
        Initial or entered text value updated on every key press.""")

    variant: t.Literal['filled', 'outlined', 'standard'] = param.Selector(
        objects=["filled", "outlined", "standard"], default="outlined", doc="Variant style of the autocomplete input."
    )  # type: ignore[assignment]

    _allows_none = True

    _esm_base = "Autocomplete.jsx"

    _rename = {"name": "name"}

    def _process_property_change(self, msg):
        is_none = 'value' in msg and not msg['value']
        try:
            params = super()._process_property_change(msg)
        except Exception:
            params = Widget._process_property_change(self, msg)
        if is_none:
            params['value'] = None if self.restrict else ''
        return params

    def _process_param_change(self, msg):
        props = super()._process_param_change(msg)
        if 'value' in msg and not self.restrict and not isIn(msg['value'], self.values):
            with param.parameterized.discard_events(self):
                self.value = props['value'] = msg['value']
        elif self.lazy_search and "options" in props:
            del props['options']
        return props

    @param.depends('value', watch=True, on_init=True)
    def _sync_value_input(self):
        with edit_readonly_params(self, 'value_input'):
            if self.value is None:
                self.value_input = ''
            elif isIn(self.value, self.values):
                label = self.labels[indexOf(self.value, self.values)]
                if isinstance(label, str) and ICON_TOKEN_PATTERN.search(label):
                    text = ' '.join(ICON_TOKEN_PATTERN.sub('', label).split())
                    self.value_input = text or ' '.join(match.group(1).replace('_', ' ') for match in ICON_TOKEN_PATTERN.finditer(label))
                elif isinstance(self.options, dict):
                    self.value_input = label
                else:
                    self.value_input = self.value
            else:
                self.value_input = self.value

    def _handle_msg(self, msg: dict) -> None:
        """
        Process messages from the frontend.

        Parameters
        ----------
        msg : dict
            Message from the frontend. Expected keys:
            - type: "search" for search queries
            - id: unique message ID for response matching
            - query: search query string
            - case_sensitive: whether search should be case sensitive
            - search_strategy: "starts_with" or "includes"
        """
        if msg.get('type') != 'search':
            return
        query_id = msg.get('id')
        query = msg.get('query', '')
        case_sensitive = msg.get('case_sensitive', self.case_sensitive)
        search_strategy = msg.get('search_strategy', self.search_strategy)

        filtered = self._filter_options(query, case_sensitive, search_strategy)
        self._send_msg({
            'type': 'search_response',
            'id': query_id,
            'options': filtered
        })

    def _filter_options(self, query: str, case_sensitive: bool | None = None, search_strategy: str | None = None) -> list:
        """
        Filter options based on query string.

        Parameters
        ----------
        query : str
            Search query string
        case_sensitive : bool, optional
            Whether search should be case sensitive. Defaults to self.case_sensitive
        search_strategy : str, optional
            Search strategy: "starts_with" or "includes". Defaults to self.search_strategy

        Returns
        -------
        list
            Filtered list of options
        """
        if case_sensitive is None:
            case_sensitive = self.case_sensitive
        if search_strategy is None:
            search_strategy = self.search_strategy

        if not query or len(query) < self.min_characters:
            return []

        options = self.labels
        if not case_sensitive:
            query = query.lower()

        filtered = []
        for opt in options:
            opt_str = ICON_TOKEN_PATTERN.sub('', str(opt)).strip()
            if not case_sensitive:
                opt_str = opt_str.lower()

            if search_strategy == 'includes':
                if query in opt_str:
                    filtered.append(opt)
            else:  # starts_with
                if opt_str.startswith(query):
                    filtered.append(opt)

        return filtered

    def clone(self, **params) -> Self:
        """
        Makes a copy of the object sharing the same parameters.

        Parameters
        ----------
        params: Keyword arguments override the parameters on the clone.

        Returns
        -------
        Cloned Viewable object
        """
        inherited = get_params_to_inherit(self)
        if 'value_input' in inherited:
            del inherited['value_input']
        return type(self)(**dict(inherited, **params))


class _SelectDropdownBase(_NotchedLabelMixin, MaterialWidget):
    """
    Base class for Material UI dropdown based select widgets.

    This is an abstract base class and should not be used directly.
    """

    bookmarks = param.List(default=[], doc="List of bookmarked options")

    disabled_options = param.List(default=[], nested_refs=True, doc="""
        Optional list of ``options`` that are disabled, i.e. unusable and
        un-clickable. If ``options`` is a dictionary the list items have to
        correspond to the values in the options dictionary..""")

    filter_str = param.String(default="", doc="Filter string for the dropdown")

    filter_on_search = param.Boolean(default=True, doc="""
        Whether options are filtered or merely highlighted on search.""")

    dropdown_height = param.Integer(default=500, doc="Height of the dropdown menu")

    dropdown_open = param.Boolean(default=False, doc="Whether the dropdown is open")

    searchable = param.Boolean(default=False, doc="Whether the dropdown is searchable")

    value_label = param.String(doc="Custom label to describe the current option(s).")

    def _process_param_change(self, params):
        props = super()._process_param_change(params)
        # The frontend identifies options by label, so disabled values must be
        # translated like the value itself.
        # MultiChoice shares this base but has no groups.
        if props.get('disabled_options') and (isinstance(self.options, dict) or getattr(self, 'groups', None)):
            labels, values = self.labels, self.values
            props['disabled_options'] = [
                labels[indexOf(v, values)] if isIn(v, values) else v
                for v in props['disabled_options']
            ]
        return props

    __abstract = True


class _SelectSize(param.Integer):
    """
    Number of visible rows, also accepting the legacy visual size strings.
    """

    _visual_sizes = ("small", "medium", "large")

    def __init__(self, default=1, **params):
        super().__init__(default=default, bounds=(1, None), **params)

    def _validate(self, val):
        if val in self._visual_sizes:
            return
        super()._validate(val)


class Select(MaterialSingleSelectBase, _PnSelect, _SelectDropdownBase):
    """
    The `Select` widget allows selecting a value from a list.

    It falls into the broad category of single-value, option-selection widgets
    that provide a compatible API and include the  `AutocompleteInput`,
    `RadioBoxGroup` and `RadioButtonGroup` widgets.

    :References:

    - https://panel-material-ui.holoviz.org/reference/widgets/Select.html
    - https://panel.holoviz.org/reference/widgets/Select.html
    - https://mui.com/material-ui/react-select/

    :Example:

    >>> Select(label='Study', options=['Biology', 'Chemistry', 'Physics'])
    """

    color: ColorType = param.Selector(
        objects=COLORS, default="primary", doc="The color of the select widget."
    )  # type: ignore[assignment]

    error_state = param.Boolean(
        default=False,
        doc="""
        Whether to display in error state.""",
    )

    helper_text = param.String(default="", doc="""
        Helper text displayed below the select field.""")

    groups = param.Dict(default=None, nested_refs=True, doc="""
        Dictionary whose keys are used to visually group the options
        and whose values are either a list or a dictionary of options
        to select from. Mutually exclusive with ``options``  and valid only
        if ``size`` is 1.""")

    size: int | t.Literal['small', 'medium', 'large'] = _SelectSize(default=1, doc="""
        Number of options displayed at the same time. If 1 the options are
        displayed in a dropdown, otherwise in a scrollable list. For
        backward compatibility one of 'small', 'medium' or 'large' is
        also accepted and sets the ``visual_size``.""")  # type: ignore[assignment]

    variant: t.Literal['filled', 'outlined', 'standard'] = param.Selector(
        objects=["filled", "outlined", "standard"], default="outlined", doc="The variant style of the select widget."
    )  # type: ignore[assignment]

    visual_size: t.Literal["small", "medium", "large"] = param.Selector(
        objects=["small", "medium", "large"], default="medium", doc="The visual size of the select control."
    )  # type: ignore[assignment]

    _constants = {"multi": False, "loading_inset": -6}
    _stylesheets: t.ClassVar[list[str]] = []
    _esm_base = "Select.jsx"
    _rename = {"name": None, "groups": None}

    def __init__(self, **params):
        if isinstance(params.get('size'), str):
            params.setdefault('visual_size', params['size'])
        super().__init__(**params)
        # Panel's Select freezes size=1 because it swaps Bokeh models on size,
        # this component renders both modes.
        self.param.size.constant = False

    @param.depends('size', watch=True)
    def _sync_visual_size(self):
        if isinstance(self.size, str):
            self.visual_size = self.size

    def _validate_options_groups(self, *events):
        if self.options and self.groups:
            raise ValueError(
                f'{type(self).__name__} options and groups parameters '
                'are mutually exclusive.'
            )
        if isinstance(self.size, int) and self.size > 1 and self.groups:
            raise ValueError(
                f'{type(self).__name__} with size > 1 does not support the '
                '`groups` parameter, use `options` instead.'
            )

    def _process_param_change(self, params):
        props = super()._process_param_change(params)
        if isinstance(props.get('size'), str):
            props['size'] = 1
        return props

class _RadioGroup(MaterialWidget):
    """
    Base class for Material UI radio groups.

    This class combines Material UI styling with Panel's radio group functionality.
    It provides the foundation for widgets that allow selecting a single value from
    a list of options, such as radio buttons and checkboxes.
    """

    if t.TYPE_CHECKING:
        labels: list[str]
        options: dict | list
        values: list[t.Any]

    color: ColorType = param.Selector(default="primary", objects=COLORS, doc="""
        The color of the widget.""")  # type: ignore[assignment]

    descriptions = param.ClassSelector(default=None, class_=(dict, list), allow_None=True, doc="""
        Optional secondary description text for each option, given either as a
        list aligned with ``options`` or a dictionary keyed by option label or value.""")

    disabled_options = param.List(default=[], nested_refs=True, doc="""
        Optional list of ``options`` that are disabled, i.e. unusable and
        un-clickable. If ``options`` is a dictionary the list items may
        correspond to the values or labels in the options dictionary.""")

    icons = param.ClassSelector(default=None, class_=(dict, list), allow_None=True, doc="""
        Optional icon name (Material icon or SVG) for each option, given either
        as a list aligned with ``options`` or a dictionary keyed by option label or value.""")

    label_placement: t.Literal['bottom', 'start', 'top', 'end'] = param.Selector(default="end", objects=["bottom", "start", "top", "end"], doc="""
        Placement of the option labels.""")  # type: ignore[assignment]

    size: t.Literal["small", "medium", "large"] = param.Selector(
        objects=["small", "medium", "large"], default="medium", doc="The visual size of the group controls."
    )  # type: ignore[assignment]

    inline = param.Boolean(default=False, doc="""
        Whether the items be arranged vertically (``False``) or
        horizontally in-line (``True``).""")

    variant: t.Literal["standard", "card"] = param.Selector(
        default="standard", objects=["standard", "card"], doc="""
        Visual appearance of the options: ``'standard'`` renders Material radio
        or checkbox controls; ``'card'`` renders each option as a selectable card.""")  # type: ignore[assignment]

    width = param.Integer(default=None)

    _esm_base = "RadioGroup.jsx"

    _rename = {"name": "name"}

    __abstract = True

    def _resolve_option_metadata(self, meta: dict | list | None) -> list[str | None]:
        if not meta:
            return []
        labels, values = self.labels, self.values
        if isinstance(meta, dict):
            resolved: list[str | None] = []
            for label, val in zip(labels, values, strict=False):
                if label in meta:
                    resolved.append(meta[label])
                else:
                    matched = None
                    try:
                        if val in meta:
                            matched = meta[val]
                    except TypeError:
                        pass
                    resolved.append(matched)
            return resolved
        return [meta[i] if i < len(meta) else None for i in range(len(labels))]

    def _resolve_disabled_options(self, disabled_opts: list) -> list[str]:
        if not disabled_opts:
            return []
        labels, values = self.labels, self.values
        resolved: list[str] = []
        for opt in disabled_opts:
            if isIn(opt, values):
                resolved.append(labels[indexOf(opt, values)])
            elif isinstance(opt, str) and opt in labels:
                resolved.append(opt)
            else:
                resolved.append(str(opt))
        return resolved

    def _process_param_change(self, params):
        props = super()._process_param_change(params)
        options_changed = 'options' in params
        if 'descriptions' in props or (options_changed and self.descriptions):
            props['descriptions'] = self._resolve_option_metadata(self.descriptions)
        if 'icons' in props or (options_changed and self.icons):
            props['icons'] = self._resolve_option_metadata(self.icons)
        if 'disabled_options' in props or (options_changed and self.disabled_options):
            props['disabled_options'] = self._resolve_disabled_options(self.disabled_options)
        return props

    def _process_property_change(self, msg):
        if 'value' in msg and self.disabled_options:
            blocked = set(self._resolve_disabled_options(self.disabled_options))
            current = self.value if isinstance(self.value, list) else [self.value]
            allowed = {
                self.labels[indexOf(v, self.values)] for v in current if isIn(v, self.values)
            }
            value = msg['value']
            if isinstance(value, list):
                msg = dict(msg, value=[v for v in value if v not in blocked or v in allowed])
            elif value in blocked and value not in allowed:
                msg = {k: v for k, v in msg.items() if k != 'value'}
        return super()._process_property_change(msg)


class RadioBoxGroup(_RadioGroup, MaterialSingleSelectBase):
    """
    The `RadioBoxGroup` widget allows selecting a value from a list of options.

    It falls into the broad category of single-value, option-selection widgets
    that provide a compatible API and include the  `AutocompleteInput`,
    `Select` and `RadioButtonGroup` widgets.

    :References:

    - https://panel-material-ui.holoviz.org/reference/widgets/RadioBoxGroup.html
    - https://panel.holoviz.org/reference/widgets/RadioBoxGroup.html
    - https://mui.com/material-ui/react-radio-button/

    :Example:

    >>> RadioBoxGroup(
    ...     label='Study', options=['Biology', 'Chemistry', 'Physics'],
    ... )
    """

    value = param.Parameter(default=None, allow_None=True)

    _constants = {"exclusive": True, "loading_inset": -6}


class CheckBoxGroup(_RadioGroup, MaterialMultiSelectBase):
    """
    The `CheckBoxGroup` widget allows selecting between a list of options by
    ticking the corresponding checkboxes.

    It falls into the broad category of multi-option selection widgets that
    provide a compatible API that also include the `CheckButtonGroup` widget.

    :References:

    - https://panel-material-ui.holoviz.org/reference/widgets/CheckBoxGroup.html
    - https://panel.holoviz.org/reference/widgets/CheckBoxGroup.html
    - https://mui.com/material-ui/react-checkbox/#formgroup

    :Example:

    >>> CheckBoxGroup(
    ...     name='Fruits', value=['Apple', 'Pear'], options=['Apple', 'Banana', 'Pear', 'Strawberry'],
    ... )
    """

    value = param.List(default=None, allow_None=True)

    _constants = {"exclusive": False, "loading_inset": -6}


class _ButtonGroup(_ButtonLike):
    """
    Base class for Material UI button groups.

    This class combines Material UI styling with Panel's button group functionality.
    It provides the foundation for widgets that allow selecting a single or multiple
    values from a list of options, such as toggle buttons and checkboxes.

    This is an abstract base class and should not be used directly.
    """

    orientation: t.Literal['horizontal', 'vertical'] = param.Selector(default="horizontal", objects=["horizontal", "vertical"], doc="""
        Button group orientation, either 'horizontal' (default) or 'vertical'.""")  # type: ignore[assignment]

    size: t.Literal['small', 'medium', 'large'] = param.Selector(
        objects=["small", "medium", "large"], default="medium", doc="The size of the button group."
    )  # type: ignore[assignment]

    variant: t.Literal['contained', 'outlined'] = _ButtonVariant(
        objects=['contained', 'outlined'], default='contained', doc="Appearance of the button group."
    )  # type: ignore[assignment]

    width = param.Integer(default=None)

    _esm_base = "ButtonGroup.jsx"

    _esm_transforms = [LoadingTransform, ThemedTransform]

    _rename = {"name": "name"}

    __abstract = True

    def __init__(self, **params):
        variant = params.get('variant', params.get('button_style'))
        if variant is not None:
            params['variant'] = {'solid': 'contained', 'outline': 'outlined'}.get(variant, variant)
        if 'button_style' in params:
            params['button_style'] = params['variant']
        super().__init__(**params)

    def _process_param_change(self, params):
        params = super()._process_param_change(params)
        params.pop('button_style', None)
        return params


class RadioButtonGroup(_ButtonGroup, MaterialSingleSelectBase):
    """
    The `RadioButtonGroup` widget allows selecting from a list or dictionary
    of values using a set of toggle buttons.

    It falls into the broad category of single-value, option-selection widgets
    that provide a compatible API and include the `AutocompleteInput`, `Select`,
    and `RadioBoxGroup` widgets.

    :References:

    - https://panel-material-ui.holoviz.org/reference/widgets/RadioButtonGroup.html
    - https://panel.holoviz.org/reference/widgets/RadioButtonGroup.html
    - https://mui.com/material-ui/react-toggle-button/

    :Example:

    >>> RadioButtonGroup(
    ...     label='Plotting library', options=['Matplotlib', 'Bokeh', 'Plotly'],
    ... )
    """

    active = param.Integer(default=None, readonly=True, doc="""
        Zero-based index of the selected option, or None if none is selected.""")

    value = param.Parameter()

    _constants = {"exclusive": True, "loading_inset": -6}

    @param.depends('value', 'options', watch=True, on_init=True)
    def _sync_active(self):
        with edit_readonly_params(self, 'active'):
            self.active = indexOf(self.value, self.values) if isIn(self.value, self.values) else None


class CheckButtonGroup(_ButtonGroup, MaterialMultiSelectBase):
    """
    The `CheckButtonGroup` widget allows selecting from a list or dictionary
    of values using a set of toggle buttons.

    It falls into the broad category of multi-option selection widgets that
    provide a compatible API that also include the `CheckBoxGroup` widget.

    :References:

    - https://panel-material-ui.holoviz.org/reference/widgets/CheckButtonGroup.html
    - https://panel.holoviz.org/reference/widgets/CheckButtonGroup.html
    - https://mui.com/material-ui/react-toggle-button/

    :Example:

    >>> CheckButtonGroup(
    ...     label='Regression Models', value=['Lasso', 'Ridge'],
    ...     options=['Lasso', 'Linear', 'Ridge', 'Polynomial']
    ... )

    """

    active = param.List(default=[], item_type=int, readonly=True, doc="""
        Zero-based indices of the selected options in option order.""")

    _constants = {"exclusive": False, "loading_inset": -6}

    @param.depends('value', 'options', watch=True, on_init=True)
    def _sync_active(self):
        with edit_readonly_params(self, 'active'):
            self.active = [i for i, value in enumerate(self.values) if isIn(value, self.value)]


class ToggleGroup(_PnToggleGroup):
    """
    A factory of Material toggle groups, a group of widgets which can be
    switched on or off.

    The `widget_type` selects between `'button'` (default) and `'box'` widgets
    and the `behavior` between `'check'` (default), where any number of
    options may be selected and the value is a list, and `'radio'`, where
    exactly one option is selected.

    :References:

    - https://panel.holoviz.org/reference/widgets/ToggleGroup.html

    :Example:

    >>> ToggleGroup(
    ...     label='Fruits', options=['Apple', 'Banana', 'Pear'], behavior='radio'
    ... )
    """

    def __new__(cls, widget_type='button', behavior='check', **params):
        widget_cls = cls._widget_class(widget_type, behavior)
        if behavior == 'radio' and isinstance(params.get('value'), list):
            raise ValueError(f'Radio buttons require a single value, found: {params["value"]}')
        return widget_cls(**params)

    @classmethod
    def _widget_class(cls, widget_type: str, behavior: str) -> type[Widget]:
        if widget_type not in cls._widgets_type:
            raise ValueError(f'widget_type {widget_type!r} is not valid. Valid options are {cls._widgets_type}')
        if behavior not in cls._behaviors:
            raise ValueError(f'behavior {behavior!r} is not valid. Valid options are {cls._behaviors}')
        if behavior == 'check':
            return CheckButtonGroup if widget_type == 'button' else CheckBoxGroup
        return RadioButtonGroup if widget_type == 'button' else RadioBoxGroup

    @classmethod
    def from_param(cls, parameter: param.Parameter, widget_type='button', behavior=None, **params) -> Widget:  # type: ignore[override]
        """
        Construct a toggle group from a Parameter and link the two
        bi-directionally.

        If no `behavior` is given it is inferred from the parameter,
        `'check'` for `List` and `ListSelector` parameters and `'radio'`
        otherwise.

        Parameters
        ----------
        parameter: param.Parameter
          A parameter to create the widget from.
        widget_type: str
          Either `'button'` (default) or `'box'`.
        behavior: str | None
          Either `'check'` or `'radio'`.

        Returns
        -------
        Widget instance linked to the supplied parameter
        """
        if behavior is None:
            behavior = 'check' if isinstance(parameter, (param.List, param.ListSelector)) else 'radio'
        return cls._widget_class(widget_type, behavior).from_param(parameter, **params)


class MultiSelect(MaterialMultiSelectBase):
    """
    The `MultiSelect` widget allows selecting multiple values from a list of
    `options`.

    It falls into the broad category of multi-value, option-selection widgets
    that provide a compatible API and include the `MultiSelect`,
    `CrossSelector`, `CheckBoxGroup` and `CheckButtonGroup` widgets.

    :References:

    - https://panel-material-ui.holoviz.org/reference/widgets/MultiSelect.html
    - https://panel.holoviz.org/reference/widgets/MultiSelect.html
    - https://mui.com/material-ui/react-select/#multiple-select

    >>> pmui.MultiSelect(label='MultiSelect', value=['Apple', 'Pear'],
    ...     options=['Apple', 'Banana', 'Pear', 'Strawberry'], size=8)
    """

    color: ColorType = param.Selector(
        objects=COLORS, default="primary", doc="Color of the multi-select component."
    )  # type: ignore[assignment]

    error_state = param.Boolean(
        default=False,
        doc="""
        Whether to display in error state.""",
    )

    helper_text = param.String(default="", doc="""
        Helper text displayed below the select field.""")

    max_items = param.Integer(default=None, bounds=(1, None), doc="""
        Maximum number of options that can be selected.""")

    size = param.Integer(default=None, doc="""
        The number of options to display at once. Controls the visible
        height of the list area.""")

    visual_size: t.Literal["small", "medium", "large"] = param.Selector(
        objects=["small", "medium", "large"], default="medium", doc="The visual size of the multi-select control."
    )  # type: ignore[assignment]

    value = param.List(default=[], allow_None=True)

    variant: t.Literal['filled', 'outlined', 'standard'] = param.Selector(
        objects=["filled", "outlined", "standard"], default="outlined", doc="Variant style of the multi-select component."
    )  # type: ignore[assignment]

    _esm_base = "MultiSelect.jsx"


class MultiChoice(_SelectDropdownBase, MultiSelect):
    """
    The `MultiChoice` widget allows selecting multiple values from a list of
    `options`.

    It falls into the broad category of multi-value, option-selection widgets
    that provide a compatible API and include the `MultiSelect`,
    `CrossSelector`, `CheckBoxGroup` and `CheckButtonGroup` widgets.

    The `MultiChoice` widget provides a much more compact UI than
    `MultiSelect`.

    :References:

    - https://panel-material-ui.holoviz.org/reference/widgets/MultiChoice.html
    - https://panel.holoviz.org/reference/widgets/MultiChoice.html
    - https://mui.com/material-ui/react-select/#multiple-select

    :Example:

    >>> MultiChoice(
    ...     label='Favourites', value=['Panel', 'hvPlot'],
    ...     options=['Panel', 'hvPlot', 'HoloViews', 'GeoViews', 'Datashader', 'Param', 'Colorcet'],
    ...     max_items=2
    ... )
    """

    chip = param.Boolean(default=True, doc="Whether to display a chip for each selected option")

    delete_button = param.Boolean(default=True, doc="""
        Whether to display a button to delete a selected option.""")

    option_limit = param.Integer(default=None, bounds=(1, None), doc="""
        Number of options the dropdown menu renders per page. Further options
        are summarized in a row that renders the next page when clicked.
        Bookmarked and selected options are always rendered. Defaults to
        pages of 200 options when searchable and all options otherwise.""")

    search_option_limit = param.Integer(default=None, bounds=(1, None), doc="""
        Number of matching options the dropdown menu renders per page while
        a search string is entered. Falls back to option_limit if unset.""")

    placeholder = param.String(default='', doc="""
        String displayed when no selection has been made.""")

    solid = param.Boolean(default=True, doc="""
        Whether to display chips with solid or outlined style.""")

    _constants = {"multi": True, "loading_inset": -6}
    _esm_base = "Select.jsx"
    _rename = {"name": None}


class Pill(MaterialSingleSelectBase):
    """
    The `Pill` widget allows selecting a single value from a list of `options`
    rendered as clickable pills.

    It falls into the broad category of single-value, option-selection widgets
    that provide a compatible API and include the `Select`, `AutocompleteInput`,
    `RadioBoxGroup` and `RadioButtonGroup` widgets.

    :References:

    - https://panel-material-ui.holoviz.org/reference/widgets/Pill.html
    - https://panel.holoviz.org/reference/widgets/Pill.html
    - https://mui.com/material-ui/react-chip/

    :Example:

    >>> Pill(label="Study", options=["Biology", "Chemistry", "Physics"])
    """

    color: ColorType = param.Selector(
        objects=COLORS, default="primary", doc="The color of the selected pill."
    )  # type: ignore[assignment]

    disabled_options = param.List(default=[], nested_refs=True, doc="""
        Optional list of ``options`` that are disabled, i.e. unusable and
        un-clickable. If ``options`` is a dictionary the list items have to
        correspond to the values in the options dictionary.""")

    size: t.Literal['small', 'medium', 'large'] = param.Selector(
        objects=["small", "medium", "large"], default="medium", doc="Size of the pills."
    )  # type: ignore[assignment]

    variant: t.Literal['filled', 'outlined'] = param.Selector(objects=["filled", "outlined"], default="outlined", doc="""
        Variant style of the pills.""")  # type: ignore[assignment]

    _constants = {"multi": False, "loading_inset": -6}
    _rename = {"name": "label"}
    _esm_base = "Pill.jsx"


class MultiPill(MaterialMultiSelectBase):
    """
    The `MultiPill` widget allows selecting multiple values from a list of
    `options` rendered as clickable pills.

    It falls into the broad category of multi-value, option-selection widgets
    that provide a compatible API and include the `MultiSelect`, `MultiChoice`,
    `CheckBoxGroup` and `CheckButtonGroup` widgets.

    :References:

    - https://panel-material-ui.holoviz.org/reference/widgets/MultiPill.html
    - https://panel.holoviz.org/reference/widgets/MultiPill.html
    - https://mui.com/material-ui/react-chip/

    :Example:

    >>> MultiPill(label="Favourites", value=["Panel", "hvPlot"],
    ...     options=["Panel", "hvPlot", "HoloViews", "GeoViews"])
    """

    color: ColorType = param.Selector(
        objects=COLORS, default="primary", doc="The color of selected pills."
    )  # type: ignore[assignment]

    disabled_options = param.List(default=[], nested_refs=True, doc="""
        Optional list of ``options`` that are disabled, i.e. unusable and
        un-clickable. If ``options`` is a dictionary the list items have to
        correspond to the values in the options dictionary.""")

    max_items = param.Integer(default=None, bounds=(1, None), doc="""
        Maximum number of options that can be selected.""")

    size: t.Literal['small', 'medium', 'large'] = param.Selector(
        objects=["small", "medium", "large"], default="medium", doc="Size of the pills."
    )  # type: ignore[assignment]

    variant: t.Literal['filled', 'outlined'] = param.Selector(objects=["filled", "outlined"], default="outlined", doc="""
        Variant style of the pills.""")  # type: ignore[assignment]

    _constants = {"multi": True, "loading_inset": -6}
    _esm_base = "Pill.jsx"


class CrossSelector(MaterialMultiSelectBase):
    """
    The `CrossSelector` widget allows selecting multiple values from a list of
    `options`.

    It falls into the broad category of multi-value, option-selection widgets
    that provide a compatible API and include the `MultiSelect`,
    `CrossSelector`, `CheckBoxGroup` and `CheckButtonGroup` widgets.

    :References:

    - https://panel-material-ui.holoviz.org/reference/widgets/CrossSelector.html
    - https://panel.holoviz.org/reference/widgets/CrossSelector.html
    - https://mui.com/material-ui/react-select/#multiple-select

    :Example:

    >>> CrossSelector(
    ...     label='Favourites', value=['Panel', 'hvPlot'],
    ...     options=['Panel', 'hvPlot', 'HoloViews', 'GeoViews', 'Datashader', 'Param', 'Colorcet'],
    ...     max_items=2
    ... )
    """

    color: ColorType = param.Selector(
        objects=COLORS, default="primary", doc="The color of the cross selector widget."
    )  # type: ignore[assignment]

    definition_order = param.Boolean(default=True, doc="Preserve option order when selecting values.")

    filter_fn = param.Callable(default=re.search, doc="Function receiving a query and an option label.")

    searchable = param.Boolean(default=True, doc="Whether the dropdown is searchable")

    width = param.Integer(default=None, doc="Width of the widget")

    size = param.Integer(default=10, doc="""
        The number of options shown at once (note this is the only way
        to control the height of this widget)""")

    visual_size: t.Literal["small", "medium", "large"] = param.Selector(
        objects=["small", "medium", "large"], default="medium", doc="The visual size of the cross selector."
    )  # type: ignore[assignment]

    _esm_base = "CrossSelector.jsx"

    _rename = {"filter_fn": None}

    def _handle_msg(self, msg: dict) -> None:
        if msg.get('type') != 'filter':
            return
        query = msg['query']
        try:
            matches = [label for label in self.labels if self.filter_fn(query, label)]
        except Exception:
            matches = []
        self._send_msg({'type': 'filter_response', 'side': msg['side'], 'query': query, 'matches': matches})


class NestedSelect(_PnNestedSelect):
    """
    The `NestedSelect` widget is composed of multiple widgets, where subsequent select options
    depend on the parent's value.

    :References:

    - https://panel-material-ui.holoviz.org/reference/widgets/NestedSelect.html
    - https://panel.holoviz.org/reference/widgets/NestedSelect.html
    - https://mui.com/material-ui/react-select/

    :Example:

    >>> NestedSelect(
    ...     options={
    ...         "gfs": {"tmp": [1000, 500], "pcp": [1000]},
    ...         "name": {"tmp": [1000, 925, 850, 700, 500], "pcp": [1000]},
    ...     },
    ...     levels=["model", "var", "level"],
    ... )
    """

    def _extract_level_metadata(self, i):
        """
        Extract the widget type and keyword arguments from the level metadata.
        """
        level = self._levels[i]
        widget_kwargs = self._collect_layoutable_kwargs()
        widget_kwargs.pop("visible", None)  # this will be set dynamically
        if isinstance(level, int):
            return Select, widget_kwargs
        elif isinstance(level, str):
            return Select, {"label": level, **widget_kwargs}
        widget_type = level.get("type", Select)
        overrides = {k: v for k, v in level.items() if k != "type"}
        # Per-level sizing takes precedence over inherited layout kwargs to avoid
        # conflicts (e.g. a fixed width alongside an inherited responsive sizing_mode).
        if {"width", "height", "sizing_mode"} & overrides.keys():
            for k in ("sizing_mode", "width", "height"):
                widget_kwargs.pop(k, None)
        widget_kwargs.update(overrides)
        return widget_type, widget_kwargs


__all__ = [
    "AutocompleteInput",
    "CrossSelector",
    "Select",
    "RadioBoxGroup",
    "CheckBoxGroup",
    "RadioButtonGroup",
    "CheckButtonGroup",
    "ToggleGroup",
    "MultiSelect",
    "MultiChoice",
    "Pill",
    "MultiPill",
    "NestedSelect",
]
