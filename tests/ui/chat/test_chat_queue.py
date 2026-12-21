import asyncio
from pathlib import Path

import pytest

pytest.importorskip("playwright")

from panel.pane import PNG, Markdown
from panel.tests.util import serve_component, wait_until
from playwright.sync_api import expect

from panel_material_ui.chat import ChatInterface, ChatMessage
from panel_material_ui.chat.interface import _HAS_QUEUE

pytestmark = [
    pytest.mark.ui,
    pytest.mark.skipif(not _HAS_QUEUE, reason="Panel has no ChatFeed.when_busy"),
]


class Gate:
    """Holds each callback until the test releases it."""

    def __init__(self):
        self.released = 0
        self.calls = []

    async def callback(self, contents, user, instance):
        turn = len(self.calls)
        self.calls.append(contents)
        while self.released <= turn:
            await asyncio.sleep(0.05)
        return f"Re: {contents}"

    def release(self):
        self.released += 1


def _texts(chat):
    return [entry.text for entry in chat.queued]


def _serve_busy(page, *queued):
    gate = Gate()
    # The gate holds the callback open, so without this the placeholder
    # message would appear after a second and be counted as a message.
    chat = ChatInterface(callback=gate.callback, when_busy="queue", placeholder_threshold=0)
    serve_component(page, chat)
    textarea = page.locator("textarea").first
    textarea.fill("First")
    textarea.press("Enter")
    wait_until(lambda: gate.calls == ["First"], page)
    expect(page.get_by_role("button", name="Stop")).to_be_enabled()
    for text in queued:
        textarea.fill(text)
        textarea.press("Enter")
        expect(textarea).to_have_value("")
    wait_until(lambda: _texts(chat) == list(queued), page)
    return chat, gate, textarea


def test_chat_queue_chips_and_dispatch(page):
    chat, gate, textarea = _serve_busy(page, "Second")
    expect(textarea).to_be_enabled()
    textarea.fill("Third")
    page.get_by_role("button", name="Queue message").click()
    expect(textarea).to_have_value("")

    chips = page.locator(".queued-message")
    expect(chips).to_have_count(2)
    expect(chips.nth(0)).to_contain_text("Second")
    expect(chips.nth(1)).to_contain_text("Third")
    assert len(chat.objects) == 1

    gate.release()
    expect(chips).to_have_count(0)
    wait_until(lambda: gate.calls == ["First", "Second\n\nThird"], page)
    expect(page.get_by_role("button", name="Queue message")).to_be_visible()
    gate.release()
    expect(page.get_by_role("button", name="Stop")).to_have_count(0)
    expect(page.get_by_role("button", name="Queue message")).to_have_count(0)
    wait_until(lambda: chat.objects[-1].object == "Re: Second\n\nThird", page)


def test_chat_queue_remove_chip(page):
    chat, gate, _ = _serve_busy(page, "Second", "Third")
    chips = page.locator(".queued-message")
    chips.nth(0).get_by_role("button", name="Remove queued message").click()
    expect(chips).to_have_count(1)
    expect(chips.first).to_contain_text("Third")
    wait_until(lambda: _texts(chat) == ["Third"], page)
    gate.release()
    wait_until(lambda: gate.calls == ["First", "Third"], page)
    gate.release()


def test_chat_queue_edit_with_arrow_up_and_requeue(page):
    chat, gate, textarea = _serve_busy(page, "Second", "Third")

    textarea.press("ArrowUp")
    expect(textarea).to_have_value("Third")
    expect(page.locator(".queued-editing")).to_contain_text("Editing queued message")
    expect(page.locator(".queued-message")).to_have_count(1)
    wait_until(lambda: _texts(chat) == ["Second"], page)

    textarea.press("End")
    textarea.press_sequentially(" edited")
    textarea.press("Enter")
    expect(textarea).to_have_value("")
    expect(page.locator(".queued-editing")).to_have_count(0)
    wait_until(lambda: _texts(chat) == ["Second", "Third edited"], page)
    expect(page.locator(".queued-message")).to_have_count(2)
    assert len(chat.objects) == 1

    gate.release()
    wait_until(lambda: gate.calls == ["First", "Second\n\nThird edited"], page)
    gate.release()


def test_chat_queue_add_caption_to_upload(page):
    chat, gate, textarea = _serve_busy(page)
    png = Path(__file__).parents[3] / "doc/_static/icons/icon-16x16.png"
    page.locator('input[type="file"]').set_input_files(png)
    page.get_by_role("button", name="Queue message").click()

    chip = page.locator(".queued-message")
    expect(chip).to_have_count(1)
    image = chat.queued[0].value
    assert isinstance(image, PNG)
    assert chat._widget.queued[0]["attachments"] == 1
    chip.get_by_role("button", name="Edit queued message").click()
    expect(page.locator(".queued-editing")).to_be_visible()
    textarea.fill("Caption")
    textarea.press("Enter")
    expect(chip).to_contain_text("Caption")

    gate.release()
    wait_until(lambda: len(gate.calls) == 2, page)
    attachment, caption = gate.calls[1]
    assert attachment is image
    assert isinstance(caption, Markdown)
    assert caption.object == "Caption"
    gate.release()


def test_chat_queue_edit_with_chip_and_escape(page):
    chat, gate, textarea = _serve_busy(page, "Second", "Third")
    first_id = chat.queued[0].id

    page.locator(".queued-message").nth(0).get_by_role("button", name="Edit queued message").click()
    expect(textarea).to_have_value("Second")
    expect(textarea).to_be_focused()
    wait_until(lambda: _texts(chat) == ["Third"], page)
    expect(page.locator(".queued-editing")).to_be_visible()

    textarea.press_sequentially(" changed")
    textarea.press("Escape")
    expect(textarea).to_have_value("")
    expect(page.locator(".queued-editing")).to_have_count(0)
    wait_until(lambda: _texts(chat) == ["Second", "Third"], page)
    assert chat.queued[0].id != first_id
    expect(page.locator(".queued-message").nth(0)).to_contain_text("Second")

    third_id = chat.queued[1].id
    page.locator(".queued-message").nth(1).get_by_role("button", name="Edit queued message").click()
    expect(textarea).to_have_value("Third")
    page.get_by_role("button", name="Cancel editing").click()
    expect(textarea).to_have_value("")
    wait_until(lambda: len(chat.queued) == 2 and chat.queued[1].id != third_id, page)
    assert _texts(chat) == ["Second", "Third"]
    gate.release()
    gate.release()


def test_chat_queue_edit_buttons_disabled_with_draft(page):
    _, gate, textarea = _serve_busy(page, "Second")
    edit = page.get_by_role("button", name="Edit queued message")
    expect(edit).to_be_enabled()
    textarea.fill("draft")
    expect(edit).to_be_disabled()
    textarea.press("ArrowUp")
    expect(textarea).to_have_value("draft")
    gate.release()
    gate.release()


def test_chat_queue_arrow_up_falls_through_to_history(page):
    chat, gate, textarea = _serve_busy(page, "Second")

    for _ in range(2):
        queued_id = chat.queued[0].id
        textarea.press("ArrowUp")
        expect(textarea).to_have_value("Second")
        textarea.press("Escape")
        # Restoring the message queues it again under a new id
        wait_until(lambda: chat.queued and chat.queued[0].id != queued_id, page)
        assert _texts(chat) == ["Second"]
        expect(page.locator(".queued-message")).to_have_count(1)

    gate.release()
    wait_until(lambda: gate.calls == ["First", "Second"], page)
    expect(page.locator(".queued-message")).to_have_count(0)
    textarea.press("ArrowUp")
    expect(textarea).to_have_value("Second")
    expect(page.locator(".queued-editing")).to_have_count(0)
    textarea.press("ArrowUp")
    expect(textarea).to_have_value("First")
    gate.release()


def test_chat_queue_requeue_history_keeps_edited_text(page):
    chat, gate, textarea = _serve_busy(page, "Second")
    textarea.press("ArrowUp")
    textarea.fill("Second edited")
    textarea.press("Enter")
    expect(textarea).to_have_value("")
    wait_until(lambda: _texts(chat) == ["Second edited"], page)

    gate.release()
    wait_until(lambda: gate.calls == ["First", "Second edited"], page)
    expect(page.locator(".queued-message")).to_have_count(0)
    textarea.press("ArrowUp")
    expect(textarea).to_have_value("Second edited")
    textarea.press("ArrowUp")
    expect(textarea).to_have_value("First")
    gate.release()


def test_chat_queue_enter_sends_when_idle(page):
    chat, gate, textarea = _serve_busy(page, "Second")
    textarea.press("ArrowUp")
    expect(textarea).to_have_value("Second")
    wait_until(lambda: chat.queued == [], page)

    gate.release()
    expect(page.get_by_role("button", name="Stop")).to_have_count(0)
    wait_until(lambda: chat.objects[-1].object == "Re: First", page)
    expect(page.locator(".queued-editing")).to_be_visible()

    textarea.fill("Second now")
    textarea.press("Enter")
    wait_until(lambda: gate.calls == ["First", "Second now"], page)
    assert chat.queued == []
    gate.release()
    wait_until(lambda: chat.objects[-1].object == "Re: Second now", page)


def test_chat_queue_and_stop_while_reading_history(page):
    """Queueing and stopping a stream must not pull the reader back to the reply."""
    gate = Gate()

    async def stream(contents, user, instance):
        yield "Streaming reply"
        yield await gate.callback(contents, user, instance)

    chat = ChatInterface(
        objects=[ChatMessage(f"Line {i}") for i in range(16)], height=420,
        callback=stream, when_busy="queue", placeholder_threshold=0,
    )
    serve_component(page, chat)
    textarea = page.locator("textarea").first
    textarea.fill("First")
    textarea.press("Enter")
    log = page.locator(".chat-feed-log")
    expect(log.get_by_text("Streaming reply")).to_be_in_viewport()
    log.evaluate("el => el.scrollTop -= 300")
    expect(log.get_by_role("button", name="Scroll to latest")).to_be_visible()
    top = log.evaluate("el => el.scrollTop")
    textarea.fill("Next")
    textarea.press("Enter")
    expect(page.locator(".queued-message")).to_have_count(1)
    page.get_by_role("button", name="Stop").click()
    expect(page.get_by_role("button", name="Stop")).to_have_count(0)
    assert abs(log.evaluate("el => el.scrollTop") - top) <= 1
    gate.release()


def test_chat_queue_stop_keeps_queue(page):
    chat, gate, textarea = _serve_busy(page, "Second")

    page.get_by_role("button", name="Stop").click()
    expect(page.get_by_role("button", name="Stop")).to_have_count(0)
    expect(page.locator(".queued-message")).to_have_count(1)
    assert _texts(chat) == ["Second"]
    assert len(chat.objects) == 1
    gate.release()

    textarea.fill("Third")
    textarea.press("Enter")
    wait_until(lambda: gate.calls == ["First", "Second\n\nThird"], page)
    expect(page.locator(".queued-message")).to_have_count(0)
    gate.release()


def test_chat_queue_dispatch_wins_race(page):
    chat, gate, textarea = _serve_busy(page, "Second")
    page.get_by_role("button", name="Stop").click()
    expect(page.get_by_role("button", name="Stop")).to_have_count(0)
    gate.release()

    # The queue is sent while the request to edit its message is in flight.
    handle = chat._widget._queue_callback
    def dispatch_first(action, id):
        if action == "dequeue":
            chat.dispatch_queued()
        return handle(action, id)
    chat._widget._queue_callback = dispatch_first

    textarea.press("ArrowUp")
    expect(textarea).to_have_value("Second")
    wait_until(lambda: gate.calls == ["First", "Second"], page)
    expect(page.locator(".queued-editing")).to_have_count(0)
    expect(page.locator(".queued-message")).to_have_count(0)
    assert chat._editing == {}

    gate.release()
    wait_until(lambda: chat.objects[-1].object == "Re: Second", page)
    textarea.press("End")
    textarea.press_sequentially(" again")
    textarea.press("Enter")
    wait_until(lambda: gate.calls == ["First", "Second", "Second again"], page)
    assert chat.queued == []
    gate.release()
