import copy
import gc
import pickle
import threading
from datetime import date, datetime, time

import numpy as np
import param
import pytest
from bokeh.document import Document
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
    """Out-of-order threaded updates must serialize in arrival order without clobbering clears or losing newer drafts."""
    widget = widget_type(value='old')
    model = widget.get_root(document)
    ref = model.ref['id']

    # Prevent _server_change/_server_event from immediately dispatching so we can
    # replay the worker-thread callbacks in the exact racing order.
    monkeypatch.setattr(widget, '_change_event', lambda doc: None)
    monkeypatch.setattr(widget, '_comm_event', lambda doc, event: None)

    # Case 1: Enter worker runs before the pre-Enter change worker; watcher clears the field.
    seen = []
    def clear_on_enter(event):
        seen.append((widget.value, widget.value_input))
        widget.value = ''

    watcher = widget.param.watch(clear_on_enter, 'enter_pressed')
    widget._server_change(document, ref, None, 'value_input', 'old', 'first')
    enter_event = DOMEvent(model, node='enter', data={'detail': {'value': 'first'}})
    widget._server_event(document, enter_event)

    # Even when Enter's worker executes first, it drains the preceding change first.
    widget._process_bokeh_event(document, enter_event)
    assert seen == [('first', 'first')]
    assert widget.value == ''
    assert widget.value_input == ''

    # Delayed pre-Enter change worker finds nothing left to replay.
    _TextInputBase_change = type(widget)._change_event
    _TextInputBase_change(widget, document)
    assert widget.value == ''
    assert widget.value_input == ''

    # Case 2: A newer draft typed after Enter is queued behind Enter even if its
    # change worker wakes up before Enter's worker.
    widget.param.unwatch(watcher)
    seen2 = []
    widget.param.watch(lambda e: seen2.append((widget.value, widget.value_input)), 'enter_pressed')

    widget._server_change(document, ref, None, 'value_input', '', 'draft1')
    enter_event2 = DOMEvent(model, node='enter', data={'detail': {'value': 'draft1'}})
    widget._server_event(document, enter_event2)
    widget._server_change(document, ref, None, 'value_input', 'draft1', 'draft2')

    # Only the event dispatcher may run the Enter callback.
    _TextInputBase_change(widget, document)
    assert seen2 == []
    assert widget.value_input == 'draft1'
    widget._process_bokeh_event(document, enter_event2)
    assert seen2 == [('draft1', 'draft1')]
    assert widget.value == 'draft1'
    assert widget.value_input == 'draft2'


@pytest.mark.parametrize('widget_type', [TextInput, PasswordInput, TextAreaInput])
def test_text_input_overlapping_enter_and_blur_preserve_arrival_order(widget_type, document, monkeypatch):
    """Delaying the first Enter worker until a second Enter or blur runs must preserve arrival order."""
    widget = widget_type(value='old')
    model = widget.get_root(document)
    ref = model.ref['id']

    monkeypatch.setattr(widget, '_change_event', lambda doc: None)
    monkeypatch.setattr(widget, '_comm_event', lambda doc, event: None)

    # Overlapping Enter 1 ('first') and Enter 2 ('second'): Enter 2's worker arrives first.
    seen = []
    widget.param.watch(lambda e: seen.append((widget.value, widget.value_input)), 'enter_pressed')

    widget._server_change(document, ref, None, 'value_input', 'old', 'first')
    enter1 = DOMEvent(model, node='enter', data={'detail': {'value': 'first'}})
    widget._server_event(document, enter1)
    widget._server_change(document, ref, None, 'value_input', 'first', 'second')
    enter2 = DOMEvent(model, node='enter', data={'detail': {'value': 'second'}})
    widget._server_event(document, enter2)

    # Run Enter 2's worker before Enter 1's worker.
    widget._process_bokeh_event(document, enter2)
    widget._process_bokeh_event(document, enter1)
    assert seen == [('first', 'first'), ('second', 'second')]
    assert widget.value == 'second'
    assert widget.value_input == 'second'

    # Overlapping Enter ('third') followed by blur ('fourth'): blur's worker arrives first.
    seen.clear()
    widget._server_change(document, ref, None, 'value_input', 'second', 'third')
    enter3 = DOMEvent(model, node='enter', data={'detail': {'value': 'third'}})
    widget._server_event(document, enter3)
    widget._server_change(document, ref, None, 'value_input', 'third', 'fourth')
    widget._server_change(document, ref, None, 'value', 'third', 'fourth')

    type(widget)._change_event(widget, document)
    widget._process_bokeh_event(document, enter3)
    assert seen == [('third', 'third')]
    assert widget.value == 'fourth'
    assert widget.value_input == 'fourth'


@pytest.mark.parametrize('widget_type', [TextInput, PasswordInput, TextAreaInput])
def test_text_input_enter_keeps_param_link_and_propagates_watcher_clear(widget_type, document, comm):
    """Enter must keep reactive parameter links active and allow nested value watchers to clear value_input."""
    class Source(param.Parameterized):
        text = param.String(default='initial')

    source = Source()
    widget = widget_type(value=source.param.text)
    model = widget.get_root(document, comm=comm)

    widget._handle_enter(DOMEvent(model, node='enter', data={'detail': {'value': 'typed'}}))
    assert widget.value == 'typed'
    assert widget.value_input == 'typed'

    source.text = 'from_source'
    assert widget.value == 'from_source'
    assert widget.value_input == 'from_source'

    # A value watcher clearing the widget must update value_input and the Bokeh data model too.
    widget2 = widget_type(value='')
    model2 = widget2.get_root(document, comm=comm)

    def clear_on_value(event):
        if event.new:
            widget2.value = ''

    widget2.param.watch(clear_on_value, 'value')
    widget2._server_change(document, model2.ref['id'], None, 'value_input', '', 'submitted')
    widget2._handle_enter(DOMEvent(model2, node='enter', data={'detail': {'value': 'submitted'}}))
    assert widget2.value == ''
    assert widget2.value_input == ''
    assert model2.data.value == ''
    assert model2.data.value_input == ''


def test_password_input_does_not_retain_plaintext_and_handles_repeated_text(document, comm):
    """Pending operation tracking must discard completed drafts and handle repeated submissions."""
    widget = PasswordInput(value='')
    model = widget.get_root(document, comm=comm)
    ref = model.ref['id']
    seen = []

    def handle(event):
        seen.append((widget.value, widget.value_input))
        widget.value = ''

    widget.param.watch(handle, 'enter_pressed')

    secret = 's3cr3t-password-value'
    for _ in range(2):
        widget._server_change(document, ref, None, 'value_input', '', secret)
        enter = DOMEvent(model, node='enter', data={'detail': {'value': secret}})
        widget._server_event(document, enter)
        del enter

    gc.collect()
    assert seen == [(secret, secret), (secret, secret)]
    assert widget.value == ''
    assert widget.value_input == ''
    assert secret not in repr(widget.__dict__)


def test_text_input_commit_from_comm(document, comm):
    """Notebook commits and legacy Enter events use the same order as server events."""
    widget = TextInput()
    model = widget.get_root(document, comm=comm)
    submitted = []
    widget.param.watch(lambda e: submitted.append(widget.value), 'enter_pressed')
    widget._comm_change(document, model.ref['id'], comm, None, 'value_input', '', 'draft')
    widget._comm_event(document, DOMEvent(model, node='commit', data={'detail': {'value': 'draft', 'id': 1}}))
    assert widget.value == 'draft'
    assert submitted == []

    widget._comm_event(document, DOMEvent(model, node='enter', data={'target': {'value': 'new'}}))
    widget._comm_event(document, DOMEvent(model, node='enter'))
    assert submitted == ['new', 'new']


@pytest.mark.parametrize('events', [(), (None,), ({},), ({'value': 'x'},)])
def test_text_input_change_event_accepts_optional_events(document, events):
    """Panel >=1.12 passes the pending events to _change_event."""
    widget = TextInput()
    widget.get_root(document)
    widget._enqueue_change(document, 'value_input', 'queued')
    widget._events[document] = {'value': 'ignored'}
    widget._change_event(document, *events)
    assert widget.value_input == 'queued'
    assert widget.value == ''
    assert document not in widget._events


def test_text_input_server_event_without_thread_pool(document):
    """Direct dispatch without a thread pool must deliver each Enter exactly once."""
    widget = TextInput()
    model = widget.get_root(document)
    seen = []
    widget.param.watch(lambda e: seen.append(widget.value), 'enter_pressed')
    for value in ('first', 'second'):
        event = DOMEvent(model, node='enter', data={'detail': {'value': value}})
        widget._server_event(document, event)
    assert seen == ['first', 'second']


@pytest.mark.parametrize('widget_type', [TextInput, PasswordInput, TextAreaInput])
def test_text_input_deepcopy_and_pickle_roundtrip(widget_type, document, comm):
    """TextInput subclasses must support deepcopy and pickle and recreate transient state on restore."""
    widget = widget_type(value='hello')

    for clone in (copy.deepcopy(widget), pickle.loads(pickle.dumps(widget))):
        assert clone.value == 'hello'
        assert clone.value_input == 'hello'
        seen = []
        clone.param.watch(lambda e: seen.append((clone.value, clone.value_input)), 'enter_pressed')
        clone_model = clone.get_root(document, comm=comm)
        clone._handle_enter(DOMEvent(clone_model, node='enter', data={'detail': {'value': 'again'}}))
        assert seen == [('again', 'again')]
        assert clone.value == 'again'


def test_text_input_concurrent_threads_serialize_arrival_order(document):
    """Real concurrent threads draining queued ops must execute callbacks in strict arrival order."""
    widget = TextInput(value='old')
    model = widget.get_root(document)
    entered_first = threading.Event()
    release_first = threading.Event()
    seen = []

    def on_enter(event):
        seen.append((widget.value, widget.value_input))
        if len(seen) == 1:
            entered_first.set()
            release_first.wait(timeout=5)

    widget.param.watch(on_enter, 'enter_pressed')

    enter1 = DOMEvent(model, node='enter', data={'detail': {'value': 'first'}})
    enter2 = DOMEvent(model, node='enter', data={'detail': {'value': 'second'}})
    widget._enqueue_change(document, 'value_input', 'first')
    widget._enqueue_event(document, enter1)

    t1 = threading.Thread(target=widget._process_bokeh_event, args=(document, enter1))
    t1.start()
    assert entered_first.wait(timeout=5)

    widget._enqueue_change(document, 'value_input', 'second')
    widget._enqueue_event(document, enter2)
    t2 = threading.Thread(target=widget._process_bokeh_event, args=(document, enter2))
    t2.start()
    t2.join(timeout=5)
    assert not t2.is_alive()

    release_first.set()
    t1.join(timeout=5)
    assert not t1.is_alive()
    assert seen == [('first', 'first'), ('second', 'second')]
    assert widget.value == 'second'
    assert widget.value_input == 'second'


def test_text_input_recovers_after_failed_submit(document):
    """One failing callback must not prevent a later submission from running."""
    widget = TextInput()
    model = widget.get_root(document)
    seen = []

    def on_enter(event):
        if widget.value == 'first':
            raise ValueError('bad input')
        seen.append(widget.value)

    widget.param.watch(on_enter, 'enter_pressed')
    with pytest.raises(ValueError, match='bad input'):
        widget._process_bokeh_event(document, DOMEvent(model, node='enter', data={'detail': {'value': 'first'}}))
    widget._process_bokeh_event(document, DOMEvent(model, node='enter', data={'detail': {'value': 'second'}}))
    assert seen == ['second']


def test_array_input_enter_parses_committed_value(document, comm):
    """Subclasses overriding _process_property_change must parse the committed text on Enter."""
    widget = ArrayInput(value=np.array([1, 2]))
    model = widget.get_root(document, comm=comm)
    seen = []
    widget.param.watch(lambda e: seen.append(widget.value.copy()), 'enter_pressed')

    widget._handle_enter(DOMEvent(model, node='enter', data={'detail': {'value': '[3, 4]'}}))
    assert len(seen) == 1
    np.testing.assert_array_equal(seen[0], [3, 4])


def test_chat_area_input_enforces_max_file_size_on_server():
    chat_input = ChatAreaInput(max_file_size=4)
    sent = []
    chat_input._send_msg = sent.append
    chat_input._handle_msg({"type": "status", "status": "initializing"})
    chat_input._handle_msg({
        "type": "status", "status": "upload_event", "name": "big.txt", "chunk": 1,
        "total_chunks": 1, "mime_type": "text/plain", "data": b"too large",
    })
    chat_input._handle_msg({"type": "status", "status": "finished"})
    assert [msg["status"] for msg in sent] == ["error"]
    assert chat_input.value_uploaded == {}


@pytest.mark.parametrize("enabled", [False, True])
def test_chat_area_input_rejects_uploads_when_turned_off(enabled):
    """Refuse new files and discard incomplete uploads before accepting more chunks."""
    chat_input = ChatAreaInput(enable_upload=enabled, chunk_size=3)
    replies = []
    chat_input._send_msg = replies.append
    chat_input._handle_msg({"type": "status", "status": "initializing"})
    chunk = {
        "type": "status", "status": "upload_event", "name": "probe.txt",
        "total_chunks": 2, "mime_type": "text/plain",
    }
    chat_input._handle_msg(dict(chunk, chunk=1, data=b"sam"))
    if enabled:
        assert chat_input._upload_size == 3
        chat_input.enable_upload = False
    assert chat_input._upload_size == 0
    chat_input._handle_msg(dict(chunk, chunk=2, data=b"ple"))
    chat_input._handle_msg({"type": "status", "status": "finished"})
    assert [reply["status"] for reply in replies] == ["error"]
    assert chat_input.value_uploaded == {}
    assert chat_input.views == []


def test_chat_area_input_upload_policy_not_changed_by_client_sync():
    chat_input = ChatAreaInput(enable_upload=False, max_file_size=4, max_total_file_size=8, chunk_size=2)
    model = chat_input.get_root(Document())

    model.data.update(enable_upload=True, max_file_size=10**12, max_total_file_size=10**12, chunk_size=1)
    assert not chat_input.enable_upload
    assert chat_input.max_file_size == 4
    assert chat_input.max_total_file_size == 8
    assert chat_input.chunk_size == 2

    chat_input.param.update(max_file_size=6, max_total_file_size=12, chunk_size=3)
    assert model.data.max_file_size == 6
    assert model.data.max_total_file_size == 12
    assert model.data.chunk_size == 3

    model.data.value_input = "typed"
    assert chat_input.value_input == "typed"


def test_password_input_redacts_value_in_logs():
    widget = PasswordInput(value="hunter2", label="Password")
    if not hasattr(widget, "_redact"):
        pytest.skip("Panel version does not redact parameters from logs")
    redacted = widget._redact({"value": "hunter2", "value_input": "hunter2", "label": "Password"})
    assert redacted == {"value": "<redacted>", "value_input": "<redacted>", "label": "Password"}
