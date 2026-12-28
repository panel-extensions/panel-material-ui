import numpy as np
import param
import pytest

from panel_material_ui.widgets import (
    AutocompleteInput,
    CheckBoxGroup,
    CheckButtonGroup,
    CrossSelector,
    MultiChoice,
    RadioBoxGroup,
    RadioButtonGroup,
    Select,
    ToggleGroup,
)


def test_radio_button_group_active_tracks_value_and_options(document, comm):
    """Active exposes the selected index on both Python and the client model."""
    group = RadioButtonGroup(options={'Low': 2, 'Medium': 5, 'High': 10}, value=5)
    model = group.get_root(document, comm=comm)
    assert group.active == model.data.active == 1

    group.value = 10
    assert group.active == model.data.active == 2

    group.options = {'High': 10, 'Low': 2}
    assert group.active == model.data.active == 0

    group._process_events({'value': 'Low'})
    assert group.value == 2
    assert group.active == model.data.active == 1

    group.options = ['Other']
    assert group.value == 'Other'
    assert group.active == model.data.active == 0

    group.options = []
    assert group.active is None
    assert model.data.active is None


def test_check_button_group_active_tracks_value_and_options(document, comm):
    """Multiple selected values expose option-ordered indices to the client."""
    group = CheckButtonGroup(options={'Low': 2, 'Medium': 5, 'High': 10}, value=[10, 2])
    model = group.get_root(document, comm=comm)
    assert group.active == model.data.active == [0, 2]

    group.value = [5]
    assert group.active == model.data.active == [1]

    group.options = {'High': 10, 'Medium': 5}
    assert group.active == model.data.active == [1]

    group._process_events({'value': ['High', 'Medium']})
    assert group.value == [10, 5]
    assert group.active == model.data.active == [0, 1]

    group.value = []
    assert group.active == model.data.active == []


@pytest.mark.parametrize('widget_type', [RadioButtonGroup, CheckButtonGroup])
@pytest.mark.parametrize(('classic', 'material'), [('solid', 'contained'), ('outline', 'outlined')])
def test_button_group_classic_variant_constructor(widget_type, classic, material):
    """Classic button-group variants map to the corresponding Material appearance."""
    assert widget_type(variant=classic).variant == material
    assert widget_type(button_style=classic).variant == material
    assert widget_type(variant=material).variant == material


def test_cross_selector_filter_fn_and_selection_order(monkeypatch):
    """Custom filtering runs on the server and order is exposed to the client."""
    selector = CrossSelector(
        options={'Alpha': 1, 'Beta': 2, 'Alpine': 3}, value=[3, 1],
        definition_order=False, filter_fn=lambda query, label: label.startswith(query),
    )
    messages = []
    monkeypatch.setattr(selector, '_send_msg', messages.append)
    selector._handle_msg({'type': 'filter', 'side': 'left', 'query': 'Al'})
    assert messages == [{'type': 'filter_response', 'side': 'left', 'query': 'Al', 'matches': ['Alpha', 'Alpine']}]
    assert selector.definition_order is False
    assert 'filter_fn' not in selector._process_param_change({'filter_fn': selector.filter_fn})


def test_cross_selector_default_filter_and_invalid_pattern(monkeypatch):
    """Default regex filtering follows the classic selector, including invalid patterns."""
    selector = CrossSelector(options=['Alpha', 'Beta', 'Alpine'])
    messages = []
    monkeypatch.setattr(selector, '_send_msg', messages.append)
    selector._handle_msg({'type': 'filter', 'side': 'right', 'query': '^Al'})
    selector._handle_msg({'type': 'filter', 'side': 'right', 'query': '['})
    assert messages[0]['matches'] == ['Alpha', 'Alpine']
    assert messages[1]['matches'] == []


@pytest.mark.parametrize('widget', [AutocompleteInput, Select])
def test_list_constructor(widget):
    select = widget(options=['A', 1], value=1)
    assert select.options == ['A', 1]

@pytest.mark.parametrize('widget', [AutocompleteInput, Select])
def test_select_float_option_with_equality(widget):
    opts = {'A': 3.14, '1': 2.0}
    select = widget(options=opts, value=3.14, label='Select')
    assert select.value == 3.14

    select.value = 2
    assert select.value == 2.0

    select.value = 3.14
    assert select.value == 3.14

@pytest.mark.parametrize('widget', [AutocompleteInput, Select])
def test_select_text_option_with_equality(widget):
    opts = {'A': 'ABC', '1': 'DEF'}
    select = widget(options=opts, value='DEF', label='Select')
    assert select.value == 'DEF'

    select.value = 'ABC'
    assert select.value == 'ABC'

    select.value = 'DEF'
    assert select.value == 'DEF'

def test_autocomplete(document, comm):
    opts = {'A': 'a', '1': 1}
    select = AutocompleteInput(options=opts, value=opts['1'], label='Autocomplete')

    widget = select.get_root(document, comm=comm)

    assert widget.data.label == 'Autocomplete'
    assert widget.data.value == str(opts['1'])
    assert widget.data.options == list(opts)

    select._process_events({'value': 'A'})
    assert select.value == 'a'

    widget.data.value = '1'
    select.value = opts['1']
    assert select.value == opts['1']

    select.value = opts['A']
    assert widget.data.value == 'A'

def test_autocomplete_reset_none(document, comm):
    widget = AutocompleteInput(options=['A', 'B', 'C'], value='B')

    model = widget.get_root(document, comm=comm)

    assert widget.value == model.data.value == 'B'

    model.data.value = None

    assert widget.value is None

def test_autocomplete_unrestricted(document, comm):
    opts = {'A': 'a', '1': 1}
    select = AutocompleteInput(options=opts, value=opts['1'], label='Autocomplete', restrict=False)

    widget = select.get_root(document, comm=comm)

    assert widget.data.label == 'Autocomplete'
    assert widget.data.value == str(opts['1'])
    assert widget.data.options == list(opts)

    select._process_events({'value': str(opts['A'])})
    assert select.value == opts['A']

    select._process_events({'value': 'foo'})
    assert select.value == 'foo'

    select.value = 'bar'
    assert widget.data.value == 'bar'

def test_autocomplete_clone_with_value():
    autocomplete = AutocompleteInput(
        value='Biology', options=['Biology', 'Chemistry', 'Physics'],
    )
    autocomplete.clone(value='Mathematics', restrict=False)

def test_select(document, comm):
    opts = {'A': 'a', '1': 1}
    select = Select(options=opts, value=opts['1'], label='Select')

    widget = select.get_root(document, comm=comm)

    assert widget.data.label == 'Select'
    assert widget.data.value == str(opts['1'])
    assert widget.data.options == list(opts)

    select._process_events({'value': str(opts['A'])})
    assert select.value == opts['A']

    widget.data.value = str(opts['1'])
    select.value = opts['1']
    assert select.value == opts['1']

    select.value = opts['A']
    assert widget.data.value == 'A'

def test_select_groups_list_options(document, comm):
    groups = dict(a=[1, 2], b=[3])
    select = Select(value=groups['a'][0], groups=groups, label='Select')

    widget = select.get_root(document, comm=comm)

    assert widget.data.label == 'Select'
    assert widget.data.value == str(groups['a'][0])
    assert widget.data.options == {gr: [(str(v), str(v)) for v in values] for gr, values in groups.items()}

    select._process_events({'value': str(groups['a'][1])})
    assert select.value == groups['a'][1]

    select._process_events({'value': str(groups['a'][0])})
    assert select.value == groups['a'][0]

    select.value = groups['a'][1]
    assert widget.data.value == str(groups['a'][1])

def test_select_groups_dict_options(document, comm):
    groups = dict(A=dict(a=1, b=2), B=dict(c=3))
    select = Select(value=groups['A']['a'], groups=groups, label='Select')

    widget = select.get_root(document, comm=comm)

    assert widget.data.label == 'Select'
    assert widget.data.value == 'a'
    assert widget.data.options == {'A': [('1', 'a'), ('2', 'b')], 'B': [('3', 'c')]}

    select._process_events({'value': str(groups['B']['c'])})
    assert select.value == groups['B']['c']

    select._process_events({'value': str(groups['A']['b'])})
    assert select.value == groups['A']['b']

    select.value = groups['A']['a']
    assert widget.data.value == 'a'

@pytest.mark.parametrize('kwargs', [
    {'options': {'a': 1, 'b': 2, 'c': 3}},
    {'groups': {'A': {'a': 1, 'b': 2}, 'B': {'c': 3}}},
])
def test_select_dict_disabled_options_sent_as_labels(kwargs, document, comm):
    select = Select(value=1, disabled_options=[2], **kwargs)

    widget = select.get_root(document, comm=comm)

    assert widget.data.disabled_options == ['b']

    select.disabled_options = [3]
    assert widget.data.disabled_options == ['c']

@pytest.mark.parametrize('widget_type', [Select, MultiChoice])
def test_list_disabled_options_sent_unchanged(widget_type, document, comm):
    select = widget_type(options=['a', 'b', 'c'], disabled_options=['b'])

    widget = select.get_root(document, comm=comm)

    assert widget.data.disabled_options == ['b']

def test_multi_choice_dict_disabled_options_sent_as_labels(document, comm):
    select = MultiChoice(options={'a': 1, 'b': 2, 'c': 3}, disabled_options=[2])

    widget = select.get_root(document, comm=comm)

    assert widget.data.disabled_options == ['b']

def test_select_change_groups(document, comm):
    groups = dict(A=dict(a=1, b=2), B=dict(c=3))
    select = Select(value=groups['A']['a'], groups=groups, label='Select')

    widget = select.get_root(document, comm=comm)

    new_groups = dict(C=dict(d=4), D=dict(e=5, f=6))
    select.groups = new_groups
    assert select.value == new_groups['C']['d']
    assert widget.data.value == 'd'
    assert widget.data.options == {'C': [('4', 'd')], 'D': [('5', 'e'), ('6', 'f')]}

    select.groups = {}
    assert select.value is None
    assert widget.data.value is None

def test_select_size_rows(document, comm):
    select = Select(options=['Biology', 'Chemistry', 'Physics'], size=2)

    widget = select.get_root(document, comm=comm)

    assert widget.data.size == 2
    assert widget.data.visual_size == 'medium'
    assert select.value == 'Biology'

    select.size = 1
    assert widget.data.size == 1
    select.size = 3
    assert widget.data.size == 3


@pytest.mark.parametrize('size', ['small', 'large'])
def test_select_size_string_sets_visual_size(size, document, comm):
    select = Select(options=['A', 'B'], size=size)

    widget = select.get_root(document, comm=comm)

    assert select.size == size
    assert select.visual_size == size
    assert widget.data.size == 1
    assert widget.data.visual_size == size

    select.size = 'medium'
    assert select.visual_size == 'medium'
    assert widget.data.visual_size == 'medium'


@pytest.mark.parametrize('size', [0, 'huge', 1.5])
def test_select_size_invalid(size):
    with pytest.raises(ValueError):
        Select(options=['A', 'B'], size=size)


def test_select_size_rows_error_with_groups():
    with pytest.raises(ValueError):
        Select(groups=dict(a=[1], b=[2]), size=2)


def test_select_groups_error_with_options():
    # Instantiate with groups and options
    with pytest.raises(ValueError):
        Select(options=[1, 2], groups=dict(a=[1], b=[2]), label='Select')

    opts = [1, 2, 3]
    groups = dict(a=[1, 2], b=[3])

    # Instamtiate with options and then update groups
    select = Select(options=opts, label='Select')
    with pytest.raises(ValueError):
        select.groups = groups

    # Instantiate with groups and then update options
    select = Select(groups=groups, label='Select')
    with pytest.raises(ValueError):
        select.options = opts

@pytest.mark.parametrize('widget', [AutocompleteInput, Select])
def test_select_change_options(widget, document, comm):
    opts = {'A': 'a', '1': 1}
    select = widget(options=opts, value=opts['1'], label='Select')

    widget = select.get_root(document, comm=comm)

    select.options = {'A': 'a'}
    if select._allows_none:
        assert select.value is None
        assert widget.data.value is None
    else:
        assert select.value == opts['A']
        assert widget.data.value == 'A'

    select.options = {}
    assert select.value is select.param['value'].default
    assert widget.data.value == select.param['value'].default

@pytest.mark.parametrize('widget', [AutocompleteInput, Select])
def test_select_non_hashable_options(widget, document, comm):
    opts = {'A': np.array([1, 2, 3]), '1': np.array([3, 4, 5])}
    select = widget(options=opts, value=opts['1'], label='Select')

    widget = select.get_root(document, comm=comm)

    if select._allows_none:
        select.value = None
        assert select.value is None
        assert widget.data.value is None
    else:
        select.value = opts['A']
        assert select.value is opts['A']
        assert widget.data.value == (str(opts['A']) if select._allows_values else 'A')

    opts.pop('A')
    select.options = opts
    if select._allows_none:
        assert select.value is None
        assert widget.data.value is None
    else:
        assert select.value is opts['1']
        assert widget.data.value == '1'

def test_select_mutables(document, comm):
    opts = {'A': [1,2,3], 'B': [2,4,6], 'C': dict(a=1,b=2)}
    select = Select(options=opts, value=opts['B'], label='Select')

    widget = select.get_root(document, comm=comm)

    assert widget.data.label == 'Select'
    assert widget.data.value == 'B'
    assert widget.data.options == list(opts)

    widget.data.value = str(opts['B'])
    select._process_events({'value': str(opts['A'])})
    assert select.value == opts['A']

    widget.data.value = str(opts['B'])
    select._process_events({'value': str(opts['B'])})
    assert select.value == opts['B']

    select.value = opts['A']
    assert widget.data.value == 'A'

def test_select_change_options_on_watch(document, comm):
    select = Select(options={'A': 'A', '1': 1, 'C': object},
                    value='A', label='Select')

    def set_options(event):
        if event.new == 1:
            select.options = {'D': 2, 'E': 'a'}
    select.param.watch(set_options, 'value')

    model = select.get_root(document, comm=comm)

    select.value = 1
    assert select.value == 2
    assert model.data.value == 'D'
    assert model.data.options == list(select.options)

def test_autocomplete_dict_options_value_input():
    w = AutocompleteInput(
        options={"Biology": 1, "Chemistry": 2, "Physics": 3},
        value=1,
    )
    assert w.value == 1
    assert w.value_input == "Biology"

    w.value = 2
    assert w.value_input == "Chemistry"

    w.value = None
    assert w.value_input == ""


def test_autocomplete_icon_option_value_input():
    widget = AutocompleteInput(options={
        ':material/zoom_out_map: Full screen': 'fullscreen',
        ':material/zoom_in: Zoom in': 'zoom_in',
    }, value='fullscreen')
    assert widget.value_input == 'Full screen'

    widget.value = 'zoom_in'
    assert widget.value_input == 'Zoom in'

    widget.options = [':material/zoom_out: Zoom out']
    widget.value = widget.options[0]
    assert widget.value_input == 'Zoom out'


def test_autocomplete_icon_option_lazy_search():
    widget = AutocompleteInput(
        options={':material/zoom_out_map: Full screen': 'fullscreen'},
        lazy_search=True,
    )
    assert widget._filter_options('Full') == [':material/zoom_out_map: Full screen']


def test_autocomplete_lazy_search_options_empty(document, comm):
    """Test that when lazy_search is True, model.data.options is None"""
    opts = {'A': 'a', '1': 1, 'B': 'b'}
    select = AutocompleteInput(options=opts, value=opts['1'], label='Autocomplete', lazy_search=True)

    model = select.get_root(document, comm=comm)

    assert model.data.label == 'Autocomplete'
    assert model.data.value == str(opts['1'])
    # Options should be None when lazy_search is True to prevent sending all options to frontend
    assert model.data.options == []

def test_autocomplete_lazy_search_options_present(document, comm):
    """Test that when lazy_search is False, model.data.options is present"""
    opts = {'A': 'a', '1': 1, 'B': 'b'}
    select = AutocompleteInput(options=opts, value=opts['1'], label='Autocomplete', lazy_search=False)

    model = select.get_root(document, comm=comm)

    assert model.data.label == 'Autocomplete'
    assert model.data.value == str(opts['1'])
    # Options should be present when lazy_search is False
    assert model.data.options == list(opts)


@pytest.mark.parametrize(('widget_type', 'behavior', 'expected'), [
    ('button', 'check', CheckButtonGroup),
    ('box', 'check', CheckBoxGroup),
    ('button', 'radio', RadioButtonGroup),
    ('box', 'radio', RadioBoxGroup),
])
def test_toggle_group_builds_material_widgets(widget_type, behavior, expected):
    group = ToggleGroup(options=['a', 'b'], widget_type=widget_type, behavior=behavior)
    assert type(group) is expected


def test_toggle_group_validates_arguments():
    with pytest.raises(ValueError, match='widget_type'):
        ToggleGroup(options=['a'], widget_type='switch')
    with pytest.raises(ValueError, match='behavior'):
        ToggleGroup(options=['a'], behavior='toggle')
    with pytest.raises(ValueError, match='single value'):
        ToggleGroup(options=['a'], behavior='radio', value=['a'])


class _ToggleParams(param.Parameterized):
    single = param.Selector(default='b', objects=['a', 'b', 'c'])
    multi = param.ListSelector(default=['b'], objects=['a', 'b', 'c'])


@pytest.mark.parametrize(('widget_cls', 'kwargs', 'expected'), [
    (RadioButtonGroup, {}, RadioButtonGroup),
    (RadioBoxGroup, {}, RadioBoxGroup),
    (ToggleGroup, {}, RadioButtonGroup),
    (ToggleGroup, {'widget_type': 'box'}, RadioBoxGroup),
    (ToggleGroup, {'behavior': 'radio', 'widget_type': 'box'}, RadioBoxGroup),
])
def test_single_select_group_from_param_selector(widget_cls, kwargs, expected):
    obj = _ToggleParams()
    group = widget_cls.from_param(obj.param.single, **kwargs)

    assert type(group) is expected
    assert list(group.options) == ['a', 'b', 'c']
    assert group.value == 'b'

    group.value = 'c'
    assert obj.single == 'c'
    obj.single = 'a'
    assert group.value == 'a'


@pytest.mark.parametrize(('kwargs', 'expected'), [
    ({}, CheckButtonGroup),
    ({'widget_type': 'box'}, CheckBoxGroup),
])
def test_toggle_group_from_param_list_selector_builds_check_group(kwargs, expected):
    obj = _ToggleParams()
    group = ToggleGroup.from_param(obj.param.multi, **kwargs)

    assert type(group) is expected
    assert group.value == ['b']

    group.value = ['a', 'c']
    assert obj.multi == ['a', 'c']


def test_toggle_group_from_param_validates_arguments():
    obj = _ToggleParams()
    with pytest.raises(ValueError, match='widget_type'):
        ToggleGroup.from_param(obj.param.single, widget_type='switch')
    with pytest.raises(ValueError, match='behavior'):
        ToggleGroup.from_param(obj.param.single, behavior='toggle')


@pytest.mark.parametrize('widget_cls', [RadioBoxGroup, CheckBoxGroup])
def test_radio_group_card_variant_and_metadata_lists(document, comm, widget_cls):
    group = widget_cls(
        label='Start from',
        options=['Blank', 'Overview', 'Report'],
        descriptions=['Empty canvas', 'KPIs and charts'],
        icons=['add', 'dashboard', 'article'],
        disabled_options=['Report'],
        variant='card',
    )
    model = group.get_root(document, comm=comm)

    assert model.data.variant == 'card'
    assert model.data.descriptions == ['Empty canvas', 'KPIs and charts', None]
    assert model.data.icons == ['add', 'dashboard', 'article']
    assert model.data.disabled_options == ['Report']


@pytest.mark.parametrize('widget_cls', [RadioBoxGroup, CheckBoxGroup])
def test_radio_group_metadata_dicts_by_label_and_value(document, comm, widget_cls):
    group = widget_cls(
        options={'Blank': 'blank', 'Overview': 'overview', 'Report': 'report'},
        descriptions={'Blank': 'Empty canvas', 'overview': 'KPIs and charts'},
        icons={'blank': 'add', 'Report': 'article'},
        disabled_options=['report'],
        variant='card',
    )
    model = group.get_root(document, comm=comm)

    assert model.data.descriptions == ['Empty canvas', 'KPIs and charts', None]
    assert model.data.icons == ['add', None, 'article']
    assert model.data.disabled_options == ['Report']

    # Re-resolves when options change dynamically
    group.options = {'Report': 'report', 'Blank': 'blank'}
    assert model.data.descriptions == [None, 'Empty canvas']
    assert model.data.icons == ['article', 'add']
    assert model.data.disabled_options == ['Report']


def test_radio_group_metadata_handles_unhashable_values(document, comm):
    group = RadioBoxGroup(
        options={'First': [1, 2], 'Second': [3, 4]},
        descriptions={'First': 'List one'},
        icons={'Second': 'list'},
        variant='card',
    )
    model = group.get_root(document, comm=comm)

    assert model.data.descriptions == ['List one', None]
    assert model.data.icons == [None, 'list']


def test_radio_box_group_ignores_disabled_option_from_browser():
    group = RadioBoxGroup(options={'A': 'a', 'B': 'b'}, value='a', disabled_options=['b'])
    group._process_events({'value': 'B'})
    assert group.value == 'a'

    # An option disabled after it was selected can still be sent back unchanged
    group.disabled_options = ['a']
    group._process_events({'value': 'A'})
    assert group.value == 'a'


def test_check_box_group_drops_disabled_options_from_browser():
    group = CheckBoxGroup(options=['A', 'B', 'C'], value=['C'], disabled_options=['B', 'C'])
    group._process_events({'value': ['A', 'B', 'C']})
    assert group.value == ['A', 'C']
