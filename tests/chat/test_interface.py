import asyncio
from unittest.mock import patch

import panel as pn
import pytest
from panel.layout import Column
from panel.pane import Image, Markdown
from panel.tests.util import async_wait_until

from panel_material_ui import ChatInterface
from panel_material_ui.chat.interface import _HAS_QUEUE

pn.extension()

@pytest.fixture
def loop():
    try:
        loop = asyncio.get_event_loop()
        is_new = False
    except (RuntimeError, DeprecationWarning):
        is_new = True
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    try:
        yield loop
    finally:
        if is_new:
            loop.close()


def test_chat_interface_basic_creation():
    """Test that ChatInterface can be created with basic parameters."""
    def on_click_send(event, instance):
        instance.send("Received new message.")

    chat_interface = ChatInterface(
        on_submit=on_click_send,
    )

    chat_interface._click_send(None, chat_interface)
    assert chat_interface.objects[0].object == "Received new message."


def test_chat_interface_auto_scroll_limit_default():
    """ChatInterface uses the same pre-update distance as ChatFeed."""
    chat = ChatInterface()
    assert chat.auto_scroll_limit == chat._chat_log.auto_scroll_limit == 200


def test_chat_interface_auto_scroll_limit_override():
    """User-provided auto_scroll_limit should not be overridden."""
    chat = ChatInterface(auto_scroll_limit=500)
    assert chat.auto_scroll_limit == 500


def test_chat_interface_chat_log_flex_stylesheet():
    """_chat_log should have the flex stylesheet for sticky input."""
    chat = ChatInterface()
    assert any("flex: 1 1 auto" in s for s in chat._chat_log.stylesheets)


def test_chat_area_input_focus():
    """ChatAreaInput.focus() should send a focus message."""
    chat = ChatInterface()
    with patch.object(chat._widget, '_send_msg') as mock_send:
        chat._widget.focus()
        mock_send.assert_called_once_with({"type": "focus"})


def test_chat_interface_focus_after_callback_state(loop):
    """_update_input_disabled should call focus() when callback finishes."""
    chat = ChatInterface()
    with patch.object(chat._widget, 'focus') as mock_focus:
        chat._widget.loading = True
        # Simulate callback finishing — loading goes to False and focus is called
        loop.run_until_complete(chat._update_input_disabled())
        mock_focus.assert_called_once()


def test_input_params_placeholder_init():
    """Placeholder set via input_params at init should propagate to the input widget."""
    chat = ChatInterface(input_params={"placeholder": "Type here..."})
    assert chat._widget.placeholder == "Type here..."


def test_input_params_dynamic_update():
    """Changing input_params after init should update the input widget."""
    chat = ChatInterface(input_params={"placeholder": "Initial"})
    assert chat._widget.placeholder == "Initial"
    chat.input_params = {"placeholder": "Updated placeholder"}
    assert chat._widget.placeholder == "Updated placeholder"


def test_input_params_multiple_keys():
    """Multiple input_params should all propagate to the input widget."""
    chat = ChatInterface(input_params={"placeholder": "Ask me...", "max_rows": 5})
    assert chat._widget.placeholder == "Ask me..."
    assert chat._widget.max_rows == 5


def test_input_params_ignores_managed_keys():
    """Managed keys (disabled, sizing_mode) in input_params should not crash."""
    chat = ChatInterface(input_params={"disabled": True, "placeholder": "Test"})
    # disabled is managed separately via self.param.disabled, so input_params value is ignored
    assert chat._widget.placeholder == "Test"
    # dynamic update should also skip managed keys
    chat.input_params = {"sizing_mode": "fixed", "placeholder": "Updated"}
    assert chat._widget.placeholder == "Updated"


def test_chat_interface_send_event_loop_is_closed_after_test():
    from tests.conftest import _current_event_loop, closing_leaked_event_loop

    before = _current_event_loop()
    with closing_leaked_event_loop():
        chat = ChatInterface(callback=lambda contents, user, instance: "Reply")
        chat.send("Hello")
        leaked = _current_event_loop()
    assert chat.objects[-1].object == "Reply"
    assert leaked is not before
    assert leaked.is_closed()
    assert _current_event_loop() is before


needs_queue = pytest.mark.skipif(not _HAS_QUEUE, reason="Panel has no ChatFeed.when_busy")


def _gated_interface(**params):
    gate = asyncio.Event()

    async def callback(contents, user, instance):
        await gate.wait()
        gate.clear()
        return "ok"

    return ChatInterface(callback=callback, **params), gate


@needs_queue
async def test_chat_interface_queue_keeps_input_enabled():
    chat, gate = _gated_interface(when_busy="queue")
    chat.send("A")
    await async_wait_until(lambda: chat.disabled)
    assert not chat._widget.disabled
    assert chat._widget.send_while_loading
    gate.set()
    await async_wait_until(lambda: not chat.disabled)
    chat.disabled = True
    assert chat._widget.disabled


@needs_queue
async def test_chat_interface_block_disables_input():
    chat, gate = _gated_interface()
    chat.send("A")
    await async_wait_until(lambda: chat.disabled)
    assert chat._widget.disabled
    assert not chat._widget.send_while_loading
    gate.set()
    await async_wait_until(lambda: not chat._widget.disabled)


@needs_queue
@pytest.mark.parametrize("caption", ["", "Look"])
async def test_chat_interface_queue_syncs_and_requeues_with_attachments(caption):
    chat, gate = _gated_interface(when_busy="queue")
    chat.send("A")
    await async_wait_until(lambda: chat.disabled)
    image = Image("https://panel.holoviz.org/_static/logo_horizontal.png")
    chat.send(Column(image, Markdown(caption)) if caption else image)
    chat.send(Markdown("B"))
    entry_id = chat.queued[0].id
    assert chat._widget.queued == [
        {"id": entry_id, "text": caption, "attachments": 1},
        {"id": chat.queued[1].id, "text": "B", "attachments": 0},
    ]

    assert not any("Queued" in str(getattr(o, "object", "")) for o in chat._card.select())

    assert chat._handle_queue_msg("dequeue", entry_id) == {
        "type": "dequeued", "id": entry_id, "state": "editing"
    }
    assert [q["text"] for q in chat._widget.queued] == ["B"]

    chat._widget._handle_msg({"type": "input", "value": "Look again", "requeue": entry_id})
    assert [e.text for e in chat.queued] == ["Look again", "B"]
    attachment, text = chat.queued[0].value.objects
    assert attachment is image
    assert text.object == "Look again"
    assert chat._editing == {}

    assert chat._handle_queue_msg("dequeue", "missing") == {
        "type": "dequeued", "id": "missing", "state": "sent"
    }
    chat._handle_queue_msg("remove", chat.queued[1].id)
    assert [e.text for e in chat.queued] == ["Look again"]
    gate.set()
    await async_wait_until(lambda: len(chat.objects) >= 3)
    gate.set()


@needs_queue
async def test_chat_interface_queue_keeps_text_upload_separate_from_caption():
    chat, gate = _gated_interface(when_busy="queue")
    chat.send("A")
    await async_wait_until(lambda: chat.disabled)
    widget = chat._widget
    widget._update_file("notes.txt", "text/plain", b"File contents")
    upload = widget.views[0]
    widget._handle_msg({"type": "input", "value": ""})
    entry_id = chat.queued[0].id
    assert widget.queued == [{"id": entry_id, "text": "", "attachments": 1}]

    chat._handle_queue_msg("dequeue", entry_id)
    widget._handle_msg({"type": "input", "value": "Caption", "requeue": entry_id})
    assert widget.queued == [{"id": chat.queued[0].id, "text": "Caption", "attachments": 1}]
    attachment, caption = chat.queued[0].value.objects
    assert attachment is upload
    assert attachment.object == "File contents"
    assert caption.object == "Caption"
    gate.set()
    await async_wait_until(lambda: len(chat.objects) >= 3)
    gate.set()


@needs_queue
async def test_chat_interface_queue_restore_keeps_position():
    chat, gate = _gated_interface(when_busy="queue")
    chat.send("A")
    await async_wait_until(lambda: chat.disabled)
    chat.send("B")
    chat.send("C")
    entry_id = chat.queued[0].id
    chat._handle_queue_msg("dequeue", entry_id)
    chat._handle_queue_msg("restore", entry_id)
    assert [e.text for e in chat.queued] == ["B", "C"]
    chat._handle_queue_msg("restore", entry_id)
    assert [e.text for e in chat.queued] == ["B", "C"]
    gate.set()
    await async_wait_until(lambda: len(chat.objects) >= 3)
    gate.set()


def test_chat_interface_without_panel_queue():
    with patch("panel_material_ui.chat.interface._HAS_QUEUE", False):
        chat = ChatInterface()
    assert chat._widget.queued == []
    chat.disabled = True
    assert chat._widget.disabled
