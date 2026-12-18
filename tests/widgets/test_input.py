from datetime import date, datetime, time

import numpy as np
import param
import pytest
from panel import config
from panel.models.reactive_html import DOMEvent

from panel_material_ui.chat import ChatAreaInput
from panel_material_ui.widgets import (
    ArrayInput,
    DatePicker,
    DatetimeInput,
    DatetimeRangeInput,
    FloatInput,
    IntInput,
    PasswordInput,
    StaticText,
    Switch,
    TextAreaInput,
    TextInput,
    TimePicker,
)


def test_input_always_notched(document, comm):
    widget = DatetimeInput(label='Start')
    model = widget.get_root(document, comm=comm)
    assert not model.data.always_notched
    widget.always_notched = True
    assert model.data.always_notched


@pytest.mark.parametrize('widget_type', [TextInput, PasswordInput, TextAreaInput, IntInput, FloatInput])
def test_input_enter_key_hint(widget_type, document, comm):
    widget = widget_type()
    model = widget.get_root(document, comm=comm)
    assert model.data.enter_key_hint is None
    widget.enter_key_hint = 'search'
    assert model.data.enter_key_hint == 'search'
    with pytest.raises(ValueError):
        widget.enter_key_hint = 'submit'


@pytest.mark.from_panel
@pytest.mark.xfail(reason='')
def test_int_input(document, comm):
    int_input = IntInput(label='Int input')
    widget = int_input.get_root(document, comm=comm)

    assert widget.name == 'Int input'
    assert widget.step == 1
    assert widget.value == 0

    int_input._process_events({'value': 2})
    assert int_input.value == 2
    int_input._process_events({'value_throttled': 2})
    assert int_input.value_throttled == 2

    int_input.value = 0
    assert widget.value == 0

    # Testing throttled mode
    with config.set(throttled=True):
        int_input._process_events({'value': 1})
        assert int_input.value == 0  # no change
        int_input._process_events({'value_throttled': 1})
        assert int_input.value == 1

        int_input.value = 2
        assert widget.value == 2


@pytest.mark.from_panel
@pytest.mark.xfail(reason='')
def test_float_input(document, comm):
    float_input = FloatInput(value=0.4, label="Float input")
    widget = float_input.get_root(document, comm=comm)

    assert widget.name == 'Float input'
    assert widget.step == 0.1
    assert widget.value == 0.4

    float_input._process_events({'value': 0.2})
    assert float_input.value == 0.2
    float_input._process_events({'value_throttled': 0.2})
    assert float_input.value_throttled == 0.2

    float_input.value = 0.3
    assert widget.value == 0.3

    # Testing throttled mode
    with config.set(throttled=True):
        float_input._process_events({'value': 0.4})
        assert float_input.value == 0.3  # no change
        float_input._process_events({'value_throttled': 0.4})
        assert float_input.value == 0.4

        float_input.value = 0.5
        assert widget.value == 0.5


@pytest.mark.from_panel
def test_date_picker():
    date_picker = DatePicker(label='DatePicker', value=date(2018, 9, 2),
                             start=date(2018, 9, 1), end=date(2018, 9, 10))

    date_picker._process_events({'value': '2018-09-03'})
    assert date_picker.value == date(2018, 9, 3)

    date_picker._process_events({'value': date(2018, 9, 5)})
    assert date_picker.value == date(2018, 9, 5)

    date_picker._process_events({'value': date(2018, 9, 6)})
    assert date_picker.value == date(2018, 9, 6)


@pytest.mark.from_panel
def test_date_picker_options():
    options = [date(2018, 9, 1), date(2018, 9, 2), date(2018, 9, 3)]
    datetime_picker = DatePicker(
        label='DatetimePicker', value=date(2018, 9, 2),
        options=options
    )
    assert datetime_picker.value == date(2018, 9, 2)
    assert datetime_picker.enabled_dates == options

def test_datepicker_accepts_strings():
    DatePicker(
        label='Date Picker',
        start="2024-04-01",
        end="2024-04-07",
        value="2024-04-01"
    )


def test_array_input(document):
    widget = ArrayInput(label='Array', value=np.array([[1, 2], [3, 4]]))
    model = widget.get_root(document)

    assert model.data.value_input == '[[1, 2], [3, 4]]'
    widget._process_events({'value': '[[5, 6], [7, 8]]'})
    np.testing.assert_array_equal(widget.value, [[5, 6], [7, 8]])
    widget._process_events({'value': 'invalid'})
    np.testing.assert_array_equal(widget.value, [[5, 6], [7, 8]])
    assert widget._state == ' (invalid)'


def test_array_input_size_limit(document):
    widget = ArrayInput(value=np.arange(10), max_array_size=3)
    model = widget.get_root(document)

    assert widget.disabled and model.data.disabled
    assert model.data.value_input == np.array2string(widget.value, separator=',', threshold=3)
    widget.value = np.array([1, 2])
    assert not widget.disabled
    assert model.data.value_input == '[1, 2]'

    widget.disabled = True
    widget.value = np.arange(10)
    widget.value = np.array([3])
    assert widget.disabled


def test_datetime_range_input(document):
    start, end = datetime(2024, 1, 1), datetime(2024, 2, 1)
    widget = DatetimeRangeInput(label='Range', start=start, end=end)
    widget.get_root(document)

    assert widget.value == (start, end)
    assert isinstance(widget._start, DatetimeInput)
    assert isinstance(widget._end, DatetimeInput)
    widget._start.value = datetime(2024, 1, 5)
    assert widget.value == (datetime(2024, 1, 5), end)
    widget._end.value = datetime(2024, 1, 3)
    assert widget.value == (datetime(2024, 1, 5), end)
    assert 'start of range must be <= end' in widget._text.value
    widget.value = (start, end)
    assert widget._start.value == start


# ChatAreaInput accept parameter validation tests
def test_chat_area_input_valid_accept_formats():
    """Test that valid accept formats don't raise errors."""
    # Valid file extensions
    ChatAreaInput(accept=".csv")
    ChatAreaInput(accept=".csv,.json")
    ChatAreaInput(accept=".pdf,.txt,.xlsx")

    # Valid MIME types
    ChatAreaInput(accept="text/csv")
    ChatAreaInput(accept="application/json")
    ChatAreaInput(accept="image/png,image/jpeg")
    ChatAreaInput(accept="text/csv,application/json")

    # Mixed formats
    ChatAreaInput(accept=".csv,text/plain")
    ChatAreaInput(accept="image/*,.pdf")

    # Wildcards
    ChatAreaInput(accept="image/*")
    ChatAreaInput(accept="text/*,image/*")

    # None should be allowed
    ChatAreaInput(accept=None)

    # Empty string should be allowed
    ChatAreaInput(accept="")


def test_chat_area_input_invalid_file_extensions():
    """Test that file extensions without dots raise appropriate errors."""
    with pytest.raises(ValueError, match="File extension 'csv' should start with a dot"):
        ChatAreaInput(accept="csv")

    with pytest.raises(ValueError, match="File extension 'json' should start with a dot"):
        ChatAreaInput(accept="json")

    with pytest.raises(ValueError, match="File extension 'csv' should start with a dot"):
        ChatAreaInput(accept="csv,txt")


def test_chat_area_input_invalid_mime_types():
    """Test that malformed MIME types raise appropriate errors."""
    # MIME type with dot in subtype
    with pytest.raises(ValueError, match="Invalid MIME type 'text/.csv'. The subtype '.csv' should not start with a dot"):
        ChatAreaInput(accept="text/.csv")

    with pytest.raises(ValueError, match="Invalid MIME type 'application/.json'"):
        ChatAreaInput(accept="application/.json")

    # Malformed MIME types - missing subtype
    with pytest.raises(ValueError, match="Invalid MIME type 'text/'. MIME types should be in format 'type/subtype'"):
        ChatAreaInput(accept="text/")

    # Malformed MIME types - missing type
    with pytest.raises(ValueError, match="Invalid MIME type '/csv'. MIME types should be in format 'type/subtype'"):
        ChatAreaInput(accept="/csv")

    # Too many slashes
    with pytest.raises(ValueError, match="Invalid MIME type 'text/csv/extra'. MIME types should be in format 'type/subtype'"):
        ChatAreaInput(accept="text/csv/extra")


def test_chat_area_input_mixed_valid_invalid():
    """Test that one invalid entry in a list causes the whole thing to fail."""
    with pytest.raises(ValueError, match="File extension 'csv' should start with a dot"):
        ChatAreaInput(accept=".json,csv")

    with pytest.raises(ValueError, match="Invalid MIME type 'text/.pdf'"):
        ChatAreaInput(accept="text/csv,text/.pdf")


def test_chat_area_input_edge_cases():
    """Test edge cases in accept parameter validation."""
    # Whitespace should be handled
    ChatAreaInput(accept=" .csv , .json ")
    ChatAreaInput(accept=" text/csv , application/json ")

    # Empty entries should be skipped
    ChatAreaInput(accept=".csv,,,.json")

    # Long extensions (>10 chars) should not be flagged as missing dot
    ChatAreaInput(accept="verylongextensionname")


def test_chat_area_input_basic_functionality():
    """Test basic ChatAreaInput functionality without accept parameter."""
    chat_input = ChatAreaInput(placeholder="Test placeholder")
    assert chat_input.placeholder == "Test placeholder"
    assert chat_input.accept is None
    assert chat_input.enable_upload is True
    assert chat_input.enter_sends is True


def test_static_text_escapes_non_string_values(document, comm):
    widget = StaticText(label='Text', value=['<b>'])
    model = widget.get_root(document, comm=comm)
    assert model.data.value == "[&#x27;&lt;b&gt;&#x27;]"

    widget.value = '<b>bold</b>'
    assert model.data.value == '<b>bold</b>'

    widget.value = None
    assert model.data.value == ''


def test_switch_width():
    assert isinstance(Switch.param.width, param.Integer)
    assert Switch().width is None
    assert Switch(width=100).width == 100
    with pytest.raises(ValueError):
        Switch(width=-1)


@pytest.mark.parametrize('invalid', ['Invalid Date', '12:xx:00', '12', 'aa:bb'])
def test_time_picker_ignores_invalid_frontend_value(invalid):
    widget = TimePicker(value=time(10, 30))
    msg = widget._process_property_change({'value': invalid})
    assert 'value' not in msg


def test_time_picker_parses_frontend_value():
    widget = TimePicker()
    assert widget._process_property_change({'value': '09:05:07'}) == {'value': time(9, 5, 7)}
    assert widget._process_property_change({'value': None}) == {'value': None}


@pytest.mark.parametrize('widget_type', [TextInput, PasswordInput, TextAreaInput])
def test_text_input_enter_applies_committed_value_before_watcher(widget_type, document, comm):
    """Submitting Enter with committed text must update value and value_input before enter_pressed fires."""
    widget = widget_type(value='old')
    model = widget.get_root(document, comm=comm)
    order = []
    seen = []

    widget.param.watch(lambda e: order.append(('value_input', e.new)), 'value_input')
    widget.param.watch(lambda e: order.append(('value', e.new)), 'value')
    widget.param.watch(
        lambda e: (order.append(('enter', widget.value)), seen.append((widget.value, widget.value_input))),
        'enter_pressed',
    )

    widget._handle_enter(DOMEvent(model, node='enter', data={'detail': {'value': 'new'}}))
    assert seen == [('new', 'new')]
    assert order == [('value_input', 'new'), ('value', 'new'), ('enter', 'new')]

    # Re-submitting the same value fires enter_pressed once without re-firing value watchers.
    widget._handle_enter(DOMEvent(model, node='enter', data={'detail': {'value': 'new'}}))
    assert seen == [('new', 'new'), ('new', 'new')]
    assert order == [('value_input', 'new'), ('value', 'new'), ('enter', 'new'), ('enter', 'new')]


@pytest.mark.parametrize('widget_type', [TextInput, PasswordInput, TextAreaInput])
def test_text_input_enter_drops_stale_change_and_preserves_newer_draft(widget_type, document, monkeypatch):
    """Out-of-order threaded updates must neither clobber a cleared value nor overwrite a newer draft."""
    widget = widget_type(value='old')
    model = widget.get_root(document)
    ref = model.ref['id']

    # Prevent _server_change/_server_event from immediately dispatching so we can
    # replay the worker-thread callbacks in the exact racing order.
    monkeypatch.setattr(widget, '_change_event', lambda doc: None)
    monkeypatch.setattr(widget, '_comm_event', lambda doc, event: None)

    # Case 1: Enter runs before the pre-Enter value_input change; watcher clears the field.
    seen = []
    def clear_on_enter(event):
        seen.append((widget.value, widget.value_input))
        widget.value = ''

    watcher = widget.param.watch(clear_on_enter, 'enter_pressed')
    widget._server_change(document, ref, None, 'value_input', 'old', 'first')
    enter_event = DOMEvent(model, node='enter', data={'detail': {'value': 'first'}})
    widget._server_event(document, enter_event)

    widget._handle_enter(enter_event)
    assert seen == [('first', 'first')]
    assert widget.value == ''
    assert widget.value_input == ''

    # Delayed pre-Enter value_input must be ignored as stale.
    widget._process_events({'value_input': 'first'})
    assert widget.value == ''
    assert widget.value_input == ''

    # Case 2: A newer draft typed after Enter arrives before Enter runs.
    widget.param.unwatch(watcher)
    seen2 = []
    widget.param.watch(lambda e: seen2.append((widget.value, widget.value_input)), 'enter_pressed')

    widget._server_change(document, ref, None, 'value_input', '', 'draft1')
    enter_event2 = DOMEvent(model, node='enter', data={'detail': {'value': 'draft1'}})
    widget._server_event(document, enter_event2)
    widget._server_change(document, ref, None, 'value_input', 'draft1', 'draft2')

    widget._process_events({'value_input': 'draft2'})
    widget._handle_enter(enter_event2)
    assert seen2 == [('draft1', 'draft2')]
    assert widget.value == 'draft1'
    assert widget.value_input == 'draft2'


def test_array_input_enter_parses_committed_value(document, comm):
    """Subclasses overriding _process_property_change must parse the committed text on Enter."""
    widget = ArrayInput(value=np.array([1, 2]))
    model = widget.get_root(document, comm=comm)
    seen = []
    widget.param.watch(lambda e: seen.append(widget.value.copy()), 'enter_pressed')

    widget._handle_enter(DOMEvent(model, node='enter', data={'detail': {'value': '[3, 4]'}}))
    assert len(seen) == 1
    np.testing.assert_array_equal(seen[0], [3, 4])
