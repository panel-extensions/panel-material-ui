import re
import time
import pytest

pytest.importorskip("playwright")

from panel.tests.util import serve_component, wait_until
from panel_material_ui.chat import ChatAreaInput
from playwright.sync_api import expect

pytestmark = pytest.mark.ui


def _drag_file(textarea, event="drop"):
    prevented = textarea.evaluate("""(el, event) => {
        const dataTransfer = new DataTransfer()
        dataTransfer.items.add(new File(["sample"], "probe.txt", {type: "text/plain"}))
        const drag = new DragEvent(event, {dataTransfer, bubbles: true, cancelable: true})
        el.dispatchEvent(drag)
        return drag.defaultPrevented
    }""", event)
    assert prevented


@pytest.mark.parametrize("sync", [False, True])
def test_chat_area_ignores_drops_when_uploads_off(page, sync):
    """Neither sending a caption nor explicit sync may transfer a hidden file."""
    widget = ChatAreaInput(enable_upload=False)
    frames, pending, sent = [], [], []
    page.on("websocket", lambda ws: ws.on("framesent", lambda frame: frames.append(frame)))
    widget.param.watch(lambda e: pending.append(e.new), "pending_uploads")
    widget.param.watch(lambda e: sent.append(widget.value), "enter_pressed")
    serve_component(page, widget)

    textarea = page.get_by_role("textbox")
    send = page.get_by_role("button", name="Send message")
    _drag_file(textarea, "dragenter")
    _drag_file(textarea, "dragover")
    _drag_file(textarea)
    _drag_file(textarea)
    file_only_enabled = send.is_enabled()
    if sync:
        widget.sync()
    textarea.fill("caption")
    send.click()
    wait_until(lambda: sent == ["caption"], page)

    assert not [f for f in frames if isinstance(f, bytes) or "upload_event" in f or "probe.txt" in f]
    assert not file_only_enabled
    assert not pending
    assert widget.value_uploaded == {}


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_chat_area_drag_across_children(page, theme):
    """Keep the drop hint until the pointer leaves the entire input."""
    page.emulate_media(color_scheme=theme)
    widget = ChatAreaInput()
    serve_component(page, widget)
    textarea = page.get_by_role("textbox")
    hint = page.get_by_text("Drop files to attach")
    _drag_file(textarea, "dragenter")
    expect(hint).to_be_visible()
    attach = page.get_by_role("button", name="Attach files")
    textarea.dispatch_event("dragleave", {"relatedTarget": attach.element_handle()})
    expect(hint).to_be_visible()
    attach.dispatch_event("dragleave")
    expect(hint).to_have_count(0)

    widget.enable_upload = False
    expect(attach).to_have_count(0)
    _drag_file(textarea, "dragenter")
    expect(hint).to_have_count(0)


def test_chat_area_turning_off_uploads_discards_files(page):
    """Re-enabling uploads must not revive the staged file on sync or send."""
    widget = ChatAreaInput()
    serve_component(page, widget)
    textarea = page.get_by_role("textbox")
    textarea.fill("caption")
    _drag_file(textarea)
    wait_until(lambda: widget.pending_uploads == 1, page)
    widget.enable_upload = False
    wait_until(lambda: widget.pending_uploads == 0, page)
    expect(textarea).to_have_value("caption")
    widget.enable_upload = True
    expect(page.get_by_role("button", name="Attach files")).to_be_visible()
    widget.sync()
    textarea.press("Enter")
    expect(textarea).to_have_value("")
    assert widget.value_uploaded == {}


def test_chat_area_turning_off_uploads_stops_remaining_chunks(page):
    """A read started before uploads were turned off must not send its bytes."""
    widget = ChatAreaInput(chunk_size=3)
    chunks = []
    page.on("websocket", lambda ws: ws.on("framesent", lambda f: chunks.append(f) if isinstance(f, bytes) else None))
    serve_component(page, widget)
    textarea = page.get_by_role("textbox")
    textarea.fill("caption")
    _drag_file(textarea)
    wait_until(lambda: widget.pending_uploads == 1, page)
    page.evaluate("""() => {
        const read = FileReader.prototype.readAsArrayBuffer
        let reads = 0
        FileReader.prototype.readAsArrayBuffer = function(blob) {
            if (++reads !== 2) return read.call(this, blob)
            window.resumeRead = () => new Promise(resolve => {
                this.addEventListener('loadend', resolve)
                read.call(this, blob)
            })
        }
    }""")
    textarea.press("Enter")
    page.wait_for_function("!!window.resumeRead")
    assert chunks == [b"sam"]
    widget.enable_upload = False
    expect(page.get_by_role("button", name="Attach files")).to_have_count(0)
    page.evaluate("window.resumeRead()")
    expect(page.get_by_role("button", name="Send message")).to_be_enabled()
    assert chunks == [b"sam"]
    expect(textarea).to_have_value("caption")
    assert widget.value_uploaded == {}
    textarea.press("Enter")
    expect(textarea).to_have_value("")


def test_chat_area_pending_uploads(page):
    widget = ChatAreaInput()
    serve_component(page, widget)

    # Initially no pending uploads
    assert widget.pending_uploads == 0

    file_input = page.locator('input[type="file"]')

    # Upload first file
    file_input.set_input_files({"name": "file1.txt", "mimeType": "text/plain", "buffer": b"content1"})
    wait_until(lambda: widget.pending_uploads == 1, page)

    # Upload second file
    file_input.set_input_files({"name": "file2.txt", "mimeType": "text/plain", "buffer": b"content2"})
    wait_until(lambda: widget.pending_uploads == 2, page)


def test_chat_area_pending_uploads_reset_after_sync(page):
    widget = ChatAreaInput()
    serve_component(page, widget)

    file_input = page.locator('input[type="file"]')
    file_input.set_input_files({"name": "test.txt", "mimeType": "text/plain", "buffer": b"content"})

    wait_until(lambda: widget.pending_uploads == 1, page)

    # Sync files
    widget.sync()

    # Pending uploads should reset to 0 after sync
    wait_until(lambda: widget.pending_uploads == 0, page)
    assert "test.txt" in widget.value_uploaded


def test_chat_area_transfer(page):
    widget = ChatAreaInput()
    serve_component(page, widget)

    file_input = page.locator('input[type="file"]')
    file_name = "test_file.txt"
    file_content = b"Hello world"

    file_input.set_input_files({"name": file_name, "mimeType": "text/plain", "buffer": file_content})

    # Wait for the file to be processed by the client
    expect(page.locator('.MuiChip-label .MuiTypography-root')).to_have_text(f"{file_name} (11 B)")

    # Verify value_uploaded is initially empty
    assert widget.value_uploaded == {}

    # Trigger sync programmatically
    widget.sync()

    # Wait for the upload to complete and sync back to python
    wait_until(lambda: file_name in widget.value_uploaded, page)

    # Verify content
    assert widget.value_uploaded[file_name]['value'] == file_content
    assert widget.value_uploaded[file_name]['mime_type'] == "text/plain"


def test_chat_area_sync_uploads_files_while_disabled(page):
    widget = ChatAreaInput(enable_upload=True)
    serve_component(page, widget)
    page.locator('input[type="file"]').set_input_files({
        "name": "note.txt", "mimeType": "text/plain", "buffer": b"note"
    })
    wait_until(lambda: widget.pending_uploads == 1, page)

    widget.disabled = True
    expect(page.locator("textarea").first).to_be_disabled()
    widget.sync()
    wait_until(lambda: "note.txt" in widget.value_uploaded, page)


def test_chat_area_send_syncs_files(page):
    widget = ChatAreaInput()
    serve_component(page, widget)

    file_input = page.locator('input[type="file"]')
    file_name = "test_send.txt"
    file_content = b"Send me"

    file_input.set_input_files({"name": file_name, "mimeType": "text/plain", "buffer": file_content})
    expect(page.locator('.MuiChip-label')).to_contain_text(file_name)

    # Click send button
    page.locator('button').last.click()

    wait_until(lambda: file_name in widget.value_uploaded, page)
    assert widget.value_uploaded[file_name]['value'] == file_content



def test_chat_area_clears_on_send_button_click(page):
    """Test that ChatAreaInput clears after clicking the send button."""
    widget = ChatAreaInput()
    serve_component(page, widget)

    # Locate the textarea (first one is the actual input, second is hidden for measuring)
    textarea = page.locator('textarea').first

    # Type a message
    test_message = "Hello, this is a test message"
    textarea.fill(test_message)

    # Verify the message is in the textarea
    expect(textarea).to_have_value(test_message)

    # Click the send button (last button is the send button)
    send_button = page.locator('button').last
    send_button.click()

    # Verify the textarea is cleared
    expect(textarea).to_have_value("")


def test_chat_area_clears_on_enter_key(page):
    """Test that ChatAreaInput clears after pressing Enter."""
    widget = ChatAreaInput(enter_sends=True)
    serve_component(page, widget)

    # Locate the textarea (first one is the actual input)
    textarea = page.locator('textarea').first

    # Type a message
    test_message = "Testing enter key submission"
    textarea.fill(test_message)

    # Verify the message is in the textarea
    expect(textarea).to_have_value(test_message)

    # Press Enter to send
    textarea.press("Enter")

    # Verify the textarea is cleared
    expect(textarea).to_have_value("")


def test_chat_area_clears_on_ctrl_enter_key(page):
    """Test that ChatAreaInput clears after pressing Ctrl+Enter when enter_sends is False."""
    widget = ChatAreaInput(enter_sends=False)
    serve_component(page, widget)

    # Locate the textarea (first one is the actual input)
    textarea = page.locator('textarea').first

    # Type a message
    test_message = "Testing Ctrl+Enter submission"
    textarea.fill(test_message)

    # Verify the message is in the textarea
    expect(textarea).to_have_value(test_message)

    # Press Ctrl+Enter to send
    textarea.press("Control+Enter")

    # Verify the textarea is cleared
    expect(textarea).to_have_value("")


def test_chat_area_clears_value_input_on_send(page):
    """Test that both value and value_input are cleared after sending."""
    widget = ChatAreaInput()
    serve_component(page, widget)

    # Locate the textarea (first one is the actual input)
    textarea = page.locator('textarea').first

    # Type a message
    test_message = "Check value_input clearing"
    textarea.fill(test_message)

    # Wait for value_input to update
    wait_until(lambda: widget.value_input == test_message, page)

    # Click send
    send_button = page.locator('button').last
    send_button.click()

    # Wait for clearing to happen
    wait_until(lambda: widget.value_input == "", page)

    # Verify both value and value_input are cleared
    assert widget.value_input == ""
    assert widget.value == ""


def test_chat_area_keeps_text_typed_while_sending(page):
    """
    Text typed after pressing Enter but before the server has processed
    the message, e.g. on a high latency connection, belongs to the next
    message and must not be cleared along with the sent one.
    """
    widget = ChatAreaInput()
    widget.param.watch(lambda event: time.sleep(1), 'value')
    serve_component(page, widget)

    textarea = page.locator('textarea').first
    textarea.fill("First message")
    textarea.press("Enter")
    textarea.press_sequentially("Next")

    wait_until(lambda: widget.value_input == "Next", page)
    expect(textarea).to_have_value("Next")


def test_chat_area_clears_with_files_attached(page):
    """Test that ChatAreaInput clears after sending a message with files."""
    widget = ChatAreaInput(enable_upload=True)
    serve_component(page, widget)

    # Locate the textarea (first one is the actual input) and file input
    textarea = page.locator('textarea').first
    file_input = page.locator('input[type="file"]')

    # Upload a file
    file_input.set_input_files({"name": "test.txt", "mimeType": "text/plain", "buffer": b"file content"})

    # Wait for the file chip to appear
    expect(page.locator('.MuiChip-label')).to_contain_text("test.txt")

    # Type a message
    test_message = "Message with attachment"
    textarea.fill(test_message)

    # Verify the message is in the textarea
    expect(textarea).to_have_value(test_message)

    # Click send
    send_button = page.locator('button').last
    send_button.click()

    # Verify the textarea is cleared
    expect(textarea).to_have_value("")

    # Verify file was uploaded and the file chip is removed
    wait_until(lambda: "test.txt" in widget.value_uploaded, page)
    wait_until(lambda: widget.pending_uploads == 0, page)


def test_chat_area_preserves_text_on_shift_enter(page):
    """Test that ChatAreaInput does NOT clear when Shift+Enter is pressed (creates new line)."""
    widget = ChatAreaInput(enter_sends=True)
    serve_component(page, widget)

    # Locate the textarea (first one is the actual input)
    textarea = page.locator('textarea').first

    # Type a message
    test_message = "Line 1"
    textarea.fill(test_message)

    # Press Shift+Enter to create a new line (should NOT submit)
    textarea.press("Shift+Enter")

    # Type more text
    textarea.type("Line 2")

    # The text should still be there (not cleared)
    expect(textarea).to_contain_text("Line 1")
    expect(textarea).to_contain_text("Line 2")


def test_chat_area_disabled_does_not_clear_on_send(page):
    """Test that disabled ChatAreaInput does not submit or clear."""
    widget = ChatAreaInput(disabled=True)
    serve_component(page, widget)

    # Locate the textarea (first one is the actual input)
    textarea = page.locator('textarea').first
    send_button = page.locator('button').last

    # Verify textarea is disabled
    expect(textarea).to_be_disabled()

    # Try to click send button (it should be disabled)
    expect(send_button).to_be_disabled()


def test_chat_area_disabled_enter_keeps_text_and_focus(page):
    widget = ChatAreaInput(disabled_enter=True)
    sent = []
    widget.param.watch(lambda event: sent.append(event.new), "value")
    serve_component(page, widget)

    textarea = page.locator("textarea").first
    textarea.click()
    textarea.fill("Hello")
    textarea.press("Enter")

    time.sleep(0.2)
    assert sent == []
    expect(textarea).to_have_value("Hello")
    expect(textarea).to_be_focused()

    widget.disabled_enter = False
    textarea.press("Enter")
    wait_until(lambda: sent == ["Hello"], page)
    expect(textarea).to_have_value("")


def _send(textarea, *messages):
    for message in messages:
        textarea.fill(message)
        textarea.press("Enter")
        expect(textarea).to_have_value("")


def _caret(textarea):
    return textarea.evaluate("el => [el.selectionStart, el.selectionEnd]")


def test_chat_area_history_recall(page):
    widget = ChatAreaInput()
    serve_component(page, widget)

    textarea = page.locator("textarea").first
    textarea.press("ArrowUp")
    textarea.press("ArrowDown")
    expect(textarea).to_have_value("")

    _send(textarea, "first", "second", "second", "   ")

    textarea.press("ArrowUp")
    expect(textarea).to_have_value("second")
    assert _caret(textarea) == [6, 6]
    wait_until(lambda: widget.value_input == "second", page)
    textarea.press("ArrowUp")
    expect(textarea).to_have_value("first")
    textarea.press("ArrowUp")
    expect(textarea).to_have_value("first")
    textarea.press("ArrowDown")
    expect(textarea).to_have_value("second")
    textarea.press("ArrowDown")
    expect(textarea).to_have_value("")
    wait_until(lambda: widget.value_input == "", page)


def test_chat_area_history_ignores_modifiers_and_selection(page):
    widget = ChatAreaInput()
    serve_component(page, widget)

    textarea = page.locator("textarea").first
    _send(textarea, "first", "second")

    textarea.press("ArrowUp")
    expect(textarea).to_have_value("second")
    for key in ("Shift+ArrowUp", "Control+ArrowUp", "Alt+ArrowUp", "Meta+ArrowUp"):
        textarea.press("End")
        textarea.press(key)
        expect(textarea).to_have_value("second")

    textarea.evaluate("el => el.setSelectionRange(0, 3)")
    textarea.press("ArrowUp")
    expect(textarea).to_have_value("second")


def test_chat_area_history_editing_stops_navigation(page):
    widget = ChatAreaInput()
    serve_component(page, widget)

    textarea = page.locator("textarea").first
    _send(textarea, "first", "second")

    textarea.press("ArrowUp")
    expect(textarea).to_have_value("second")
    textarea.press("End")
    textarea.press_sequentially(" edited")
    textarea.press("ArrowUp")
    expect(textarea).to_have_value("second edited")
    textarea.press("ArrowDown")
    expect(textarea).to_have_value("second edited")


def test_chat_area_history_restarts_after_clearing(page):
    widget = ChatAreaInput()
    serve_component(page, widget)

    textarea = page.locator("textarea").first
    _send(textarea, "a", "b", "c")

    for _ in range(3):
        textarea.press("ArrowUp")
    expect(textarea).to_have_value("a")
    textarea.press("Backspace")
    expect(textarea).to_have_value("")
    textarea.press("ArrowUp")
    expect(textarea).to_have_value("c")


def test_chat_area_history_multiline(page):
    widget = ChatAreaInput()
    serve_component(page, widget)

    textarea = page.locator("textarea").first
    _send(textarea, "old", "line1\nline2")

    textarea.press("ArrowUp")
    expect(textarea).to_have_value("line1\nline2")
    assert _caret(textarea) == [11, 11]
    textarea.press("ArrowUp")
    expect(textarea).to_have_value("line1\nline2")
    assert _caret(textarea)[0] <= 5
    textarea.press("ArrowUp")
    expect(textarea).to_have_value("old")
    textarea.press("ArrowDown")
    expect(textarea).to_have_value("line1\nline2")
    textarea.press("ArrowDown")
    expect(textarea).to_have_value("")


def test_chat_area_history_records_send_button(page):
    widget = ChatAreaInput()
    serve_component(page, widget)

    textarea = page.locator("textarea").first
    _send(textarea, "typed")
    textarea.fill("clicked")
    page.get_by_role("button", name="Send message").click()
    expect(textarea).to_have_value("")

    textarea.press("ArrowUp")
    expect(textarea).to_have_value("clicked")
    textarea.press("ArrowUp")
    expect(textarea).to_have_value("typed")


def test_chat_area_history_survives_rerender(page):
    widget = ChatAreaInput()
    serve_component(page, widget)

    textarea = page.locator("textarea").first
    _send(textarea, "a", "b")

    model_id = next(iter(widget._models.values()))[0].ref["id"]
    textarea.evaluate("el => { el.dataset.stale = 'true' }")
    page.evaluate(f"() => Bokeh.index.find_one_by_id({model_id!r}).invalidate_render()")
    expect(page.locator("textarea[data-stale]")).to_have_count(0)

    textarea.press("ArrowUp")
    expect(textarea).to_have_value("b")
    textarea.press("ArrowUp")
    expect(textarea).to_have_value("a")


def test_chat_area_enter_key_hint(page):
    widget = ChatAreaInput(enter_key_hint="send")
    serve_component(page, widget)

    textarea = page.locator("textarea:not([aria-hidden=true])").first
    expect(textarea).to_have_attribute("enterkeyhint", "send")
    widget.enter_key_hint = None
    expect(textarea).not_to_have_attribute("enterkeyhint", re.compile(".*"))


def test_chat_area_upload_rejected_by_server_then_retried(page):
    widget = ChatAreaInput()
    # Only enforced on the server, so the browser sends the upload
    widget._max_upload_files = 1
    serve_component(page, widget)

    sent = []
    widget.param.watch(lambda event: sent.append(event.new), 'enter_pressed')

    page.locator('input[type="file"]').set_input_files([
        {"name": "a.txt", "mimeType": "text/plain", "buffer": b"a"},
        {"name": "b.txt", "mimeType": "text/plain", "buffer": b"b"},
    ])
    textarea = page.locator('textarea').first
    textarea.fill("with files")
    page.get_by_role("button", name="Send message").click()

    expect(page.get_by_role("alert")).to_contain_text("at most 1 file(s)", timeout=5000)
    expect(page.locator('.MuiChip-label')).to_have_count(2)
    expect(textarea).to_have_value("with files")
    expect(page.get_by_role("button", name="Send message")).to_be_visible()
    assert widget.value_uploaded == {}
    assert sent == []

    widget._max_upload_files = 2
    page.get_by_role("button", name="Send message").click()

    wait_until(lambda: set(widget.value_uploaded) == {"a.txt", "b.txt"}, page)
    wait_until(lambda: len(sent) == 1, page)
    expect(page.get_by_role("alert")).to_have_count(0)
    expect(page.locator('.MuiChip-label')).to_have_count(0)
    expect(textarea).to_have_value("")


def test_chat_area_declined_message_keeps_draft(page):
    widget = ChatAreaInput()
    serve_component(page, widget)

    sent = []

    def on_enter(event):
        if not sent:
            sent.append(None)
            raise ValueError("Message declined")
        sent.append(widget.value)

    widget.param.watch(on_enter, 'enter_pressed')

    textarea = page.locator('textarea').first
    textarea.fill("draft")
    page.get_by_role("button", name="Send message").click()

    expect(page.get_by_role("alert")).to_contain_text("Message declined", timeout=5000)
    expect(textarea).to_have_value("draft")

    page.get_by_role("button", name="Send message").click()

    wait_until(lambda: sent == [None, "draft"], page)
    expect(page.get_by_role("alert")).to_have_count(0)
    expect(textarea).to_have_value("")
