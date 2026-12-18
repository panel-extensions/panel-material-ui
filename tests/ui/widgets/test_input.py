import re
import socket
import subprocess
import sys
import threading
import time
import urllib.request
from datetime import datetime

import numpy as np
import panel as pn
import param
import pytest
from bokeh.resources import INLINE

pytest.importorskip('playwright')

from panel.tests.util import serve_component, wait_until
from playwright.sync_api import expect

from panel_material_ui.widgets import (
    ArrayInput,
    AutocompleteInput,
    ColorPicker,
    DatePicker,
    DateRangePicker,
    DatetimeInput,
    DatetimePicker,
    DatetimeRangeInput,
    DatetimeRangePicker,
    FloatInput,
    IntInput,
    LiteralInput,
    MultiChoice,
    NumberInput,
    PasswordInput,
    Select,
    StaticText,
    TextAreaInput,
    TextInput,
    TimePicker,
)

pytestmark = pytest.mark.ui


@pytest.mark.parametrize('variant', ["filled", "outlined", "standard"])
def test_text_input_variant(page, variant):
    widget = TextInput(label='Name', placeholder='Enter your name here ...', variant=variant)
    serve_component(page, widget)
    expect(page.locator('.text-input')).to_have_count(1)
    if variant == "standard":
        expect(page.locator('.MuiInput-root')).to_have_count(1)
    else:
        expect(page.locator(f'.Mui{variant.capitalize()}Input-root')).to_have_count(1)

@pytest.mark.parametrize('widget_type', [
    TextInput, PasswordInput, TextAreaInput, AutocompleteInput, Select, MultiChoice, IntInput, FloatInput,
    ColorPicker, DatePicker, DateRangePicker, DatetimePicker, DatetimeRangePicker, TimePicker,
])
def test_input_always_notched(page, widget_type):
    widget = widget_type(label='Filter', always_notched=True)
    serve_component(page, widget)
    label = page.locator('label').filter(has_text='Filter')
    expect(label).to_have_attribute('data-shrink', 'true')
    legend = page.locator('fieldset legend')
    expect(legend).to_have_css('max-width', '100%')
    assert legend.bounding_box()['width'] > 10
    # MUI keeps the label above the stepper buttons and color swatch even by default.
    if widget_type not in (IntInput, FloatInput, ColorPicker):
        widget.always_notched = False
        expect(label).to_have_attribute('data-shrink', 'false')


def test_notched_multichoice_placeholder(page):
    widget = MultiChoice(label='City', options=['Oslo'], placeholder='All cities', always_notched=True)
    serve_component(page, widget)
    expect(page.get_by_role('combobox')).to_have_text('All cities')
    widget.value = ['Oslo']
    expect(page.get_by_role('combobox')).to_have_text('Oslo')


def test_notched_placeholder_and_variant(page):
    widget = TextInput(label='City', placeholder='Any city', always_notched=True)
    serve_component(page, widget)
    field = page.get_by_role('textbox', name='City')
    expect(field).to_have_attribute('placeholder', 'Any city')
    wait_until(lambda: float(field.evaluate("el => getComputedStyle(el, '::placeholder').opacity")) > 0, page)
    widget.variant = 'filled'
    expect(page.locator('label')).to_have_attribute('data-shrink', 'false')


def test_text_input_focus(page):
    widget = TextInput(label='Test', placeholder='Type something...')
    serve_component(page, widget)
    input = page.locator('.MuiInputBase-input')
    expect(input).to_have_count(1)
    widget.focus()
    expect(input).to_be_focused()

def test_text_input_typing(page):
    widget = TextInput(label='Test', placeholder='Type something...')
    serve_component(page, widget)

    # Find the input field and type into it
    input_field = page.locator('input').nth(0)
    input_field.click()
    input_field.type('Hello World', delay=50)

    # Check that the text appears as we type (value_input)
    expect(input_field).to_have_value('Hello World')

    # Check value_input is updated while typing
    wait_until(lambda: widget.value_input == 'Hello World', page)

    # But the main value should only be updated when we press Enter
    assert widget.value == ''

    # Press Enter to update the value
    input_field.press('Enter')
    wait_until(lambda: widget.value == 'Hello World', page)

    # Test that typing more updates the display and value_input but not the value
    input_field.type(' Again', delay=50)
    expect(input_field).to_have_value('Hello World Again')
    wait_until(lambda: widget.value_input == 'Hello World Again', page)
    assert widget.value == 'Hello World'

    # Press Enter to update the value
    input_field.press('Enter')
    wait_until(lambda: widget.value == 'Hello World Again', page)

@pytest.mark.from_panel
@pytest.mark.parametrize('widget_type', [TextInput, PasswordInput])
def test_textinput_enter_pressed(page, widget_type):
    widget = widget_type(value='old')
    submitted = []

    def on_enter(event):
        submitted.append((widget.value, widget.value_input))

    widget.param.watch(on_enter, 'enter_pressed')
    serve_component(page, widget)

    field = page.locator('input')
    field.fill('new')
    field.press('Enter')
    wait_until(lambda: len(submitted) == 1, page)
    assert submitted == [('new', 'new')]

    field.press('Enter')
    wait_until(lambda: len(submitted) == 2, page)
    assert submitted[1] == ('new', 'new')


@pytest.mark.parametrize('widget_type,submit_key', [
    (TextInput, 'Enter'), (TextAreaInput, 'Shift+Enter')
])
def test_textinput_enter_during_composition(page, widget_type, submit_key):
    """Confirming an IME candidate must not commit the draft or submit the field."""
    widget = widget_type()
    submitted = []
    widget.param.watch(lambda event: submitted.append(widget.value), 'enter_pressed')
    serve_component(page, widget)

    field = page.get_by_role('textbox')
    field.fill('draft')
    field.dispatch_event('compositionstart')
    field.dispatch_event('keydown', {'key': 'Enter', 'shiftKey': submit_key == 'Shift+Enter', 'isComposing': True, 'keyCode': 229})
    field.dispatch_event('compositionend')
    # Safari sends the confirming keydown after compositionend.
    field.dispatch_event('keydown', {'key': 'Enter', 'shiftKey': submit_key == 'Shift+Enter', 'keyCode': 229})

    field.fill('final')
    wait_until(lambda: widget.value_input == 'final', page)
    assert widget.value == ''
    assert submitted == []

    field.press(submit_key)
    wait_until(lambda: submitted == ['final'], page)


@pytest.mark.parametrize('widget_type,modifiers', [
    (TextInput, 0), (TextAreaInput, 8)
])
def test_textinput_enter_with_an_open_composition_submits(page, widget_type, modifiers):
    """Phone keyboards keep the typed word open as a composition; their Enter submits it."""
    widget = widget_type()
    submitted = []
    widget.param.watch(lambda event: submitted.append(widget.value), 'enter_pressed')
    serve_component(page, widget)

    page.get_by_role('textbox').click()
    cdp = page.context.new_cdp_session(page)
    cdp.send('Input.imeSetComposition', {'text': 'word', 'selectionStart': 4, 'selectionEnd': 4})
    key = {'key': 'Enter', 'code': 'Enter', 'modifiers': modifiers}
    cdp.send('Input.dispatchKeyEvent', {'type': 'rawKeyDown', 'windowsVirtualKeyCode': 229, **key})
    page.wait_for_timeout(300)
    assert submitted == []
    cdp.send('Input.dispatchKeyEvent', {'type': 'rawKeyDown', 'windowsVirtualKeyCode': 13, **key})
    wait_until(lambda: submitted == ['word'], page)


def test_textinput_max_length(page):
    widget = TextInput(max_length=2)
    serve_component(page, widget)

    # Find the input field and type into it
    input_area = page.locator('input').nth(0)
    input_area.click()
    # type more but only first max_length characters are allowed
    input_area.type("123")
    expect(input_area).to_have_value("12")
    wait_until(lambda: widget.value_input == "12", page)

def test_password_input_focus(page):
    widget = PasswordInput(label='Password', placeholder='Enter your password here ...')
    serve_component(page, widget)
    input = page.locator('.MuiInputBase-input')
    expect(input).to_have_count(1)
    widget.focus()
    expect(input).to_be_focused()

def test_password_show_hide(page):
    widget = PasswordInput(label='Password', placeholder='Enter your password here ...')
    serve_component(page, widget)
    expect(page.locator('.password-input')).to_have_count(1)
    expect(page.locator('input[type="password"]')).to_have_count(1)
    # click to show password
    eye_button = page.locator('button[aria-label="display the password"]')
    eye_button.click()
    # password is displayed
    expect(page.locator('input[type="text"]')).to_have_count(1)

def test_password_max_length(page):
    widget = PasswordInput(max_length=2)
    serve_component(page, widget)

    # Find the input field and type into it
    input_area = page.locator('input').nth(0)
    input_area.click()
    # type more but only first max_length characters are allowed
    input_area.type("123")
    expect(input_area).to_have_value("12")
    wait_until(lambda: widget.value_input == "12", page)

@pytest.mark.parametrize('widget_type,selector', [
    (TextInput, 'input'), (PasswordInput, 'input'), (TextAreaInput, 'textarea')
])
def test_text_input_server_transform_while_typing(page, widget_type, selector):
    widget = widget_type()

    def upper(event):
        time.sleep(0.03)
        widget.value = event.new.upper()

    widget.param.watch(upper, 'value_input')
    serve_component(page, widget)

    input_field = page.locator(selector).nth(0)
    input_field.click()
    page.keyboard.type('the quick brown fox', delay=10)

    expect(input_field).to_have_value('THE QUICK BROWN FOX')
    wait_until(lambda: widget.value == 'THE QUICK BROWN FOX', page)


def test_text_input_server_update_deferred_during_ime_composition(page):
    widget = TextInput()

    def upper(event):
        widget.value = event.new.upper()

    widget.param.watch(upper, 'value_input')
    serve_component(page, widget)

    input_field = page.locator('input').nth(0)
    input_field.click()
    input_field.dispatch_event('compositionstart', {'data': ''})
    page.keyboard.type('abc')
    wait_until(lambda: widget.value_input == 'ABC', page)
    page.wait_for_timeout(800)
    expect(input_field).to_have_value('abc')

    input_field.dispatch_event('compositionend', {'data': 'abc'})
    expect(input_field).to_have_value('ABC')


def test_text_input_server_update_when_idle(page):
    widget = TextInput()
    serve_component(page, widget)

    input_field = page.locator('input').nth(0)
    input_field.click()
    input_field.type('abc')
    wait_until(lambda: widget.value_input == 'abc', page)
    widget.value = 'xyz'
    expect(input_field).to_have_value('xyz')


def test_float_input_typing(page):
    widget = FloatInput()
    serve_component(page, widget)

    input_area = page.locator('input').nth(0)
    input_area.click()
    input_area.fill("")
    input_area.type("1.23")
    input_area.press("Enter")
    expect(input_area).to_have_value("1.23")
    wait_until(lambda: widget.value == 1.23, page)

def test_int_input_value_throttled(page):
    widget = IntInput(value=1)
    serve_component(page, widget)

    input_area = page.locator('input').nth(0)
    input_area.click()
    input_area.fill('42')
    input_area.press('Enter')
    wait_until(lambda: widget.value == 42 and widget.value_throttled == 42, page)

    page.locator('button').last.click()
    wait_until(lambda: widget.value == 43 and widget.value_throttled == 43, page)


def test_float_input_arrow_steps_small_exponential_values(page):
    widget = FloatInput(value=1e-7, step=1e-7)
    serve_component(page, widget)

    input_area = page.locator('input').nth(0)
    input_area.click()
    page.keyboard.press('ArrowUp')
    page.keyboard.press('ArrowUp')

    wait_until(lambda: widget.value == pytest.approx(3e-7), page)
    input_area.press('Tab')
    page.wait_for_timeout(300)
    assert widget.value == pytest.approx(3e-7)


def test_int_input_blur_without_edit_does_not_commit(page):
    widget = IntInput(value=1)
    serve_component(page, widget)

    input_area = page.locator('input').nth(0)
    expect(input_area).to_have_value('1')
    widget.value = 5
    expect(input_area).to_have_value('5')

    input_area.click()
    input_area.press('Enter')
    input_area.press('Tab')
    page.wait_for_timeout(500)
    assert widget.value == 5
    assert widget.value_throttled == 1


def test_int_input_blur_flushes_pending_step(page):
    widget = IntInput(value=1, wheel_wait=5000)
    serve_component(page, widget)

    input_area = page.locator('input').nth(0)
    input_area.click()
    page.keyboard.press('ArrowUp')
    wait_until(lambda: widget.value == 2, page)
    assert widget.value_throttled == 1

    input_area.press('Tab')
    wait_until(lambda: widget.value_throttled == 2, page)


def test_int_input_arrow_steps_from_typed_value(page):
    widget = IntInput(value=3)
    serve_component(page, widget)

    input_area = page.locator('input').nth(0)
    input_area.click()
    input_area.press('End')
    page.keyboard.press('Backspace')
    page.keyboard.type('5')
    page.keyboard.press('ArrowUp')

    expect(input_area).to_have_value('6')
    wait_until(lambda: widget.value == 6, page)


@pytest.mark.parametrize('typed,expected', [('99', 10), ('-5', 0)])
def test_int_input_typed_value_clamped(page, typed, expected):
    widget = IntInput(value=3, start=0, end=10)
    serve_component(page, widget)

    input_area = page.locator('input').nth(0)
    input_area.click()
    input_area.fill(typed)
    input_area.press('Enter')

    expect(input_area).to_have_value(str(expected))
    wait_until(lambda: widget.value == expected, page)


def test_number_input_focus(page):
    widget = NumberInput(value=5, start=0, end=10)
    serve_component(page, widget)
    input_element = page.locator('.MuiInputBase-input')
    expect(input_element).to_have_count(1)
    widget.focus()
    expect(input_element).to_be_focused()


def test_array_input_editing(page):
    widget = ArrayInput(value=np.array([1, 2]), max_array_size=2)
    serve_component(page, widget)
    input_field = page.locator('.MuiInputBase-input')
    expect(input_field).to_have_value('[1, 2]')
    input_field.fill('[3, 4]')
    input_field.press('Enter')
    wait_until(lambda: np.array_equal(widget.value, [3, 4]), page)

    widget.value = np.arange(5)
    expect(input_field).to_be_disabled()
    expect(input_field).to_have_value(np.array2string(widget.value, separator=',', threshold=2))


@pytest.mark.parametrize(('widget_type', 'first', 'second'), [
    (ArrayInput, [3, 4], [5, 6]),
    (LiteralInput, [3, 4], [5, 6]),
    (DatetimeInput, datetime(2024, 1, 1), datetime(2024, 2, 1)),
])
def test_blur_restores_previous_value_after_enter(page, widget_type, first, second):
    """A blur is a new commit even if the server last saw that text on blur."""
    widget = widget_type()
    serve_component(page, widget)
    field = page.locator('input')
    for value, key in [(first, 'Tab'), (second, 'Enter'), (first, 'Tab')]:
        field.fill(str(value))
        field.press(key)
        wait_until(lambda: np.array_equal(widget.value, value), page)
        expect(field).to_have_value(str(value))


def test_datetime_range_input_editing(page):
    widget = DatetimeRangeInput(value=(datetime(2024, 1, 1), datetime(2024, 2, 1)))
    serve_component(page, widget)
    inputs = page.locator('.MuiInputBase-input')
    expect(inputs).to_have_count(2)
    inputs.nth(0).fill('2024-01-05 00:00:00')
    inputs.nth(0).press('Enter')
    wait_until(lambda: widget.value[0] == datetime(2024, 1, 5), page)


@pytest.mark.parametrize('typed,expected', [('1e-3', 0.001), ('-2.5E2', -250), ('.5e1', 5)])
def test_float_input_typed_exponent(page, typed, expected):
    widget = FloatInput(value=1)
    serve_component(page, widget)

    input_area = page.locator('input').nth(0)
    input_area.click()
    input_area.fill(typed)
    input_area.press('Enter')
    wait_until(lambda: widget.value == expected, page)


@pytest.mark.parametrize('widget_type', [TextInput, PasswordInput, TextAreaInput, IntInput, FloatInput])
def test_input_enter_key_hint(page, widget_type):
    widget = widget_type(enter_key_hint='send')
    serve_component(page, widget)

    field = page.locator('input:not([type=hidden]), textarea:not([aria-hidden=true])')
    expect(field).to_have_attribute('enterkeyhint', 'send')
    widget.enter_key_hint = None
    expect(field).not_to_have_attribute('enterkeyhint', re.compile('.*'))


def _free_port():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        return sock.getsockname()[1]


def _wait_server(url, proc, timeout=15):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(proc.stderr.read().decode())
        try:
            with urllib.request.urlopen(url, timeout=1) as resp:
                if resp.status == 200:
                    return
        except OSError:
            time.sleep(0.1)
    raise TimeoutError(f'Server did not start at {url}')


@pytest.mark.parametrize('threaded', [False, True], ids=['default', 'threaded'])
@pytest.mark.parametrize(
    ('widget_name', 'submit_key', 'selector'),
    [
        ('TextInput', 'Enter', 'input'),
        ('PasswordInput', 'Enter', 'input'),
        ('TextAreaInput', 'Shift+Enter', 'textarea:not([aria-hidden=true])'),
    ],
    ids=['TextInput', 'PasswordInput', 'TextAreaInput'],
)
def test_text_input_enter_committed_draft_server_modes(page, tmp_path, threaded, widget_name, submit_key, selector):
    """Submitting Enter across default and threaded panel serve must expose the committed draft without double-firing."""
    app_file = tmp_path / 'app.py'
    app_file.write_text(
        f"import panel_material_ui as pmui\n"
        f"field = pmui.{widget_name}(value='old')\n"
        f"out = pmui.Typography('Waiting')\n"
        f"seen = []\n"
        f"changes = []\n"
        f"field.param.watch(lambda e: changes.append(e.new), 'value')\n"
        f"def typed(event):\n"
        f"    seen.append((field.value, field.value_input))\n"
        f"    out.object = f'Submit{{len(seen)}}: {{seen[-1]}} | changes={{len(changes)}}'\n"
        f"field.param.watch(typed, 'enter_pressed')\n"
        f"pmui.Page(main=[field, out]).servable()\n"
    )
    port = _free_port()
    cmd = [
        sys.executable, '-m', 'panel', 'serve', str(app_file),
        '--port', str(port), '--address', 'localhost',
    ]
    if threaded:
        cmd += ['--num-threads', '4']
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        url = f'http://localhost:{port}/app'
        _wait_server(url, proc)
        page.goto(url)
        box = page.locator(selector).first
        box.wait_for(timeout=10000)
        for i in range(15):
            box.fill(f'new{i}')
            box.press(submit_key)
            line = page.get_by_text(re.compile(f'^Submit{i + 1}:'))
            line.wait_for(timeout=10000)
            assert line.text_content() == f"Submit{i + 1}: ('new{i}', 'new{i}') | changes={i + 1}"
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
        if proc.stdout:
            proc.stdout.close()
        if proc.stderr:
            proc.stderr.close()


def test_text_input_enter_preserves_newer_draft_and_clears_on_watcher(page):
    """Typing right after Enter must not be overwritten by a server echo, and blurring after a clearing watcher must not restore the old draft."""
    widget = TextInput(value='old')
    submitted = []
    widget.param.watch(lambda e: submitted.append((widget.value, widget.value_input)), 'enter_pressed')
    serve_component(page, widget)

    field = page.locator('input').first
    field.fill('first')
    field.press('Enter')
    field.fill('second')
    wait_until(lambda: len(submitted) == 1, page)
    assert submitted == [('first', 'first')]
    # Wait past TYPING_IDLE_MS so any stale value_input echo would overwrite the draft.
    page.wait_for_timeout(500)
    expect(field).to_have_value('second')
    wait_until(lambda: widget.value == 'first' and widget.value_input == 'second', page)

    # Now clear value inside enter_pressed and blur immediately.
    def clear_on_enter(event):
        widget.value = ''

    widget.param.watch(clear_on_enter, 'enter_pressed')
    field.fill('third')
    field.press('Enter')
    field.press('Tab')
    wait_until(lambda: len(submitted) == 2 and widget.value == '', page)
    page.wait_for_timeout(300)
    expect(field).to_have_value('')
    assert widget.value == ''


def test_enter_watcher_does_not_block_server(page):
    """Panel must dispatch Enter off the event loop even during a debounced edit."""
    widget = TextInput()
    widget._debounce = 1000
    started = threading.Event()
    release = threading.Event()
    finished = threading.Event()

    def on_enter(event):
        started.set()
        release.wait(timeout=5)
        finished.set()

    widget.param.watch(on_enter, 'enter_pressed')
    _, port = serve_component(page, widget)
    field = page.locator('input')
    field.fill('first')
    field.press('Enter')
    try:
        assert started.wait(timeout=5)
        assert page.request.get(f'http://127.0.0.1:{port}/liveness').ok
        assert not finished.is_set()
    finally:
        release.set()
        finished.wait(timeout=5)


@pytest.mark.parametrize('blur', [True, False], ids=['clear-and-blur', 'type-after-submit'])
def test_edit_while_enter_is_pending(page, blur):
    """A delayed Enter must neither drop a later empty commit nor clear a newer draft."""
    widget = TextInput()
    started = threading.Event()
    release = threading.Event()
    submitted = []

    def slow_edit(event):
        if event.new == 'first':
            started.set()
            release.wait(timeout=5)

    def on_enter(event):
        submitted.append((widget.value, widget.value_input))
        if not blur:
            widget.value = ''

    widget.param.watch(slow_edit, 'value_input')
    widget.param.watch(on_enter, 'enter_pressed')
    serve_component(page, widget)
    with pn.config.set(nthreads=4):
        field = page.locator('input')
        field.fill('first')
        try:
            assert started.wait(timeout=5)
            field.press('Enter')
            field.fill('' if blur else 'second')
            if blur:
                field.press('Tab')
        finally:
            release.set()
        expected = '' if blur else 'second'
        wait_until(lambda: bool(submitted) and widget.value == '' and widget.value_input == expected, page)
        assert submitted == [('first', 'first')]
        # A stale clear can be deferred until TYPING_IDLE_MS after the last edit.
        page.wait_for_timeout(500)
        expect(field).to_have_value(expected)


def test_text_input_threaded_overlapping_enter_and_blur(page, tmp_path):
    """Overlapping Enter+Enter and Enter+blur under --num-threads 4 must execute in arrival order."""
    app_file = tmp_path / 'overlap_app.py'
    app_file.write_text(
        "import time\n"
        "import panel_material_ui as pmui\n"
        "field = pmui.TextInput(value='old')\n"
        "out = pmui.Typography('Waiting')\n"
        "seen = []\n"
        "def update_out():\n"
        "    out.object = f'seen={seen} | final=({field.value!r}, {field.value_input!r})'\n"
        "def on_enter(event):\n"
        "    pair = (field.value, field.value_input)\n"
        "    if pair[0] in ('first', 'third'):\n"
        "        time.sleep(0.2)\n"
        "    seen.append(pair)\n"
        "    update_out()\n"
        "field.param.watch(on_enter, 'enter_pressed')\n"
        "field.param.watch(lambda e: update_out(), 'value')\n"
        "pmui.Page(main=[field, out]).servable()\n"
    )
    port = _free_port()
    cmd = [
        sys.executable, '-m', 'panel', 'serve', str(app_file),
        '--port', str(port), '--address', 'localhost', '--num-threads', '4',
    ]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        url = f'http://localhost:{port}/overlap_app'
        _wait_server(url, proc)
        page.goto(url)
        box = page.locator('input').first
        box.wait_for(timeout=10000)

        # Submit two Enters back-to-back without waiting for the first callback to finish.
        box.fill('first')
        box.press('Enter')
        box.fill('second')
        box.press('Enter')
        expect(page.get_by_text(
            "seen=[('first', 'first'), ('second', 'second')] | final=('second', 'second')"
        )).to_be_visible(timeout=10000)

        # Submit a slow Enter followed immediately by typing + Tab blur without waiting.
        box.fill('third')
        box.press('Enter')
        box.fill('fourth')
        box.press('Tab')
        expect(page.get_by_text(
            "seen=[('first', 'first'), ('second', 'second'), ('third', 'third')] | final=('fourth', 'fourth')"
        )).to_be_visible(timeout=10000)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
        if proc.stdout:
            proc.stdout.close()
        if proc.stderr:
            proc.stderr.close()


def test_password_input_visibility_button_keyboard_enter(page):
    """Pressing Enter on PasswordInput's visibility button must toggle visibility without clearing or submitting."""
    widget = PasswordInput(value='secret')
    enters = []
    widget.param.watch(lambda e: enters.append(widget.value), 'enter_pressed')
    serve_component(page, widget)

    field = page.locator('input').first
    toggle = page.get_by_role('button', name='display the password')
    expect(field).to_have_attribute('type', 'password')
    expect(field).to_have_value('secret')

    field.focus()
    page.keyboard.press('Tab')
    expect(toggle).to_be_focused()
    page.keyboard.press('Enter')

    expect(field).to_have_attribute('type', 'text')
    expect(field).to_have_value('secret')
    page.wait_for_timeout(300)
    assert widget.value == 'secret'
    assert widget.value_input == 'secret'
    assert enters == []


def test_text_input_enter_value_watcher_clear_and_param_link(page):
    """A value watcher clearing on Enter must clear the DOM input, and a linked param must keep following source."""
    class Source(param.Parameterized):
        text = param.String(default='init')

    source = Source()
    linked = TextInput(value=source.param.text, label='Linked')
    cleared = TextInput(value='', label='Cleared')

    def clear_on_value(event):
        if event.new:
            cleared.value = ''

    cleared.param.watch(clear_on_value, 'value')
    serve_component(page, pn.Column(linked, cleared))

    linked_input = page.get_by_label('Linked')
    cleared_input = page.get_by_label('Cleared')

    linked_input.fill('user_edit')
    linked_input.press('Enter')
    wait_until(lambda: linked.value == 'user_edit', page)

    source.text = 'from_source'
    wait_until(lambda: linked.value == 'from_source', page)
    expect(linked_input).to_have_value('from_source')

    cleared_input.fill('transient')
    cleared_input.press('Enter')
    wait_until(lambda: cleared.value == '' and cleared.value_input == '', page)
    expect(cleared_input).to_have_value('')


def test_text_input_standalone_html_enter_and_tab_jslink(page, tmp_path):
    """In a saved standalone HTML export, Enter and Tab must update client value and fire jslink."""
    src = TextInput(value='old', label='Source')
    dst = StaticText(value='old', label='Target')
    src.jslink(dst, value='value')

    out = tmp_path / 'standalone_jslink.html'
    pn.Row(src, dst).save(out, resources=INLINE)

    page.goto(out.as_uri())
    src_input = page.get_by_label('Source')
    expect(src_input).to_have_value('old')
    expect(page.get_by_text('old')).to_be_visible()

    src_input.fill('via_enter')
    src_input.press('Enter')
    expect(page.get_by_text('via_enter')).to_be_visible()

    src_input.fill('via_tab')
    src_input.press('Tab')
    expect(page.get_by_text('via_tab')).to_be_visible()
