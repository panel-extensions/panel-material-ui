import panel as pn
import pytest

pytest.importorskip("playwright")

from panel.tests.util import serve_component, wait_until
from panel_material_ui.chat import ChatFeed, ChatInterface, ChatMessage, ChatStep
from panel_material_ui.layout import Column
from panel_material_ui.widgets import Button
from playwright.sync_api import expect

pytestmark = pytest.mark.ui


# --- Focus tests (#578) ---

def test_chat_interface_focus_after_callback(page):
    """Input should retain focus after callback response renders."""
    def echo(contents, user, instance):
        return f"Echo: {contents}"

    chat = ChatInterface(callback=echo)
    serve_component(page, chat)

    input_locator = page.locator("textarea").first
    input_locator.click()
    input_locator.fill("Hello")
    input_locator.press("Enter")

    wait_until(lambda: len(chat.objects) == 2, page)
    expect(input_locator).to_be_focused(timeout=5000)


def test_chat_interface_focus_after_rapid_sends(page):
    """Focus should recover after multiple rapid sends."""
    def echo(contents, user, instance):
        return f"Echo: {contents}"

    chat = ChatInterface(callback=echo)
    serve_component(page, chat)

    input_locator = page.locator("textarea").first
    for i in range(3):
        input_locator.click()
        input_locator.fill(f"Message {i}")
        input_locator.press("Enter")
        wait_until(lambda i=i: len(chat.objects) == (i + 1) * 2, page)

    expect(input_locator).to_be_focused(timeout=5000)


# --- Auto-scroll and sticky input tests (#580) ---

def test_chat_interface_input_visible_with_many_messages(page):
    """Input should remain visible at the bottom with many messages."""
    chat = ChatInterface(height=600)
    serve_component(page, chat)

    expect(page.locator(".chat-interface-input-container")).to_have_count(1)

    for i in range(3):
        msg = f"Message {i}"
        chat.send(msg, user="User", respond=False)
        expect(page.get_by_text(msg)).to_be_attached(timeout=2000)

    input_box = page.locator("textarea").first.bounding_box()
    viewport = page.viewport_size
    assert input_box is not None, "Input textarea not found"
    assert input_box["y"] + input_box["height"] <= viewport["height"], (
        f"Input bottom ({input_box['y'] + input_box['height']}) exceeds viewport ({viewport['height']})"
    )


def test_chat_interface_auto_scroll_on_new_message(page):
    """New messages should auto-scroll into view when user is near bottom."""
    def echo(contents, user, instance):
        return f"Echo: {contents}"

    chat = ChatInterface(callback=echo, height=600)
    serve_component(page, chat)

    for i in range(5):
        chat.send(f"Message {i}", user="User", respond=False)

    # Wait for the last pre-filled message to render
    expect(page.get_by_text("Message 4")).to_be_attached(timeout=30000)
    wait_until(lambda: len(chat.objects) == 5, page)

    input_locator = page.locator("textarea").first
    input_locator.click()
    input_locator.fill("New message")
    input_locator.press("Enter")

    wait_until(lambda: len(chat.objects) == 7, page)

    # The latest message should be visible
    last_msg = page.get_by_text("Echo: New message")
    expect(last_msg).to_be_attached(timeout=5000)
    expect(last_msg).to_be_visible(timeout=5000)


def _bottom_gap(log):
    return log.evaluate("el => el.scrollHeight - el.clientHeight - el.scrollTop")


def test_chat_feed_follows_stream_after_scrolling_to_latest(page):
    """Reading history pauses follow, including during settlement and later token updates."""
    chat = ChatFeed(*(ChatMessage(f"Line {i}") for i in range(18)), height=320, width=500)
    append = pn.widgets.Button(label="Append")
    stream = pn.widgets.Button(label="Stream")
    append.on_click(lambda _: chat.send(f"Reply {len(chat)}", respond=False))
    stream.on_click(lambda _: chat.stream("\n\n" + "More text\n\n" * 20, message=chat.objects[-1]))
    serve_component(page, pn.Column(chat, pn.Row(append, stream)))
    log = page.locator(".chat-feed-log")
    latest = log.get_by_role("button", name="Scroll to latest")
    expect(log.get_by_text("Line 17")).to_be_in_viewport()
    wait_until(lambda: log.evaluate("el => el.scrollTop > 300") and _bottom_gap(log) <= 1, page)
    assert 0 < log.evaluate("el => el.clientHeight") <= chat.height
    height = log.evaluate("el => el.scrollHeight")
    log.hover()
    page.mouse.wheel(0, -250)
    expect(latest).to_be_visible()
    assert log.evaluate("el => el.scrollHeight") == height
    fade = "el => getComputedStyle(el.parentElement, '::before')"
    assert "linear-gradient" in latest.evaluate(fade + ".maskImage")
    assert latest.evaluate(fade + ".pointerEvents") == "none"
    top = log.evaluate("el => el.scrollTop")
    page.get_by_role("button", name="Append").click()
    expect(latest).to_have_text("1 new message")
    page.get_by_role("button", name="Stream").click()
    expect(log.get_by_text("More text", exact=True).last).to_be_attached()
    expect(latest).to_have_text("1 new message")
    page.get_by_role("button", name="Append").click()
    expect(latest).to_have_text("2 new messages")
    expect(log.get_by_role("status").filter(has_text="2 new messages")).to_be_attached()
    assert abs(log.evaluate("el => el.scrollTop") - top) <= 1

    latest.click()
    wait_until(lambda: _bottom_gap(log) <= 1, page)
    expect(latest).to_be_hidden()
    assert log.locator(".scroll-button").evaluate(fade + ".content") == "none"
    height = log.evaluate("el => el.scrollHeight")
    page.get_by_role("button", name="Stream").click()
    wait_until(lambda: log.evaluate("el => el.scrollHeight") > height + 300 and _bottom_gap(log) <= 1, page)


@pytest.mark.parametrize("movement", [1, 100, "ArrowUp", "programmatic"])
def test_chat_feed_scroll_during_stream(page, movement):
    """Even a one-pixel gesture pauses a stream, but a layout adjustment does not."""
    chat = ChatFeed(*(ChatMessage(f"Line {i}") for i in range(12)), height=260)
    stream = pn.widgets.Button(label="Stream")
    stream.on_click(lambda _: chat.stream("\n\n" + "More text\n\n" * 10, message=chat.objects[-1]))
    serve_component(page, pn.Column(chat, stream))
    log = page.get_by_role("log", name="Chat messages")
    button = page.get_by_role("button", name="Stream")
    wait_until(lambda: chat._chat_log.visible_range == (11, 12), page)
    lines = log.get_by_text("More text", exact=True)
    if movement == "programmatic":
        log.evaluate("el => el.scrollTop -= 100")
        wait_until(lambda: _bottom_gap(log) >= 99, page)
        button.click()
        expect(lines.last).to_be_in_viewport()
        wait_until(lambda: _bottom_gap(log) <= 1, page)
        return

    button.click()
    expect(lines.last).to_be_in_viewport()
    wait_until(lambda: _bottom_gap(log) <= 1, page)
    if movement == "ArrowUp":
        log.focus()
        log.evaluate("el => el.addEventListener('scrollend', () => el.dataset.done = 'yes', {once: true})")
        log.press("ArrowUp")
        expect(log).to_have_attribute("data-done", "yes")
    else:
        log.hover()
        page.mouse.wheel(0, -movement)
    wait_until(lambda: _bottom_gap(log) >= 1, page)
    top = log.evaluate("el => el.scrollTop")
    button.click()
    expect(lines).to_have_count(20)
    expect(log.get_by_role("button", name="Scroll to latest")).to_be_visible()
    assert abs(log.evaluate("el => el.scrollTop") - top) <= 1


@pytest.mark.parametrize("no_movement", [False, True])
def test_chat_feed_jump_without_scrollend(page, no_movement):
    """The server must receive the jump even when native scrolling produces no events."""
    chat = ChatFeed(*(ChatMessage(f"Line {i}") for i in range(25)), height=240, view_latest=False, load_buffer=6)
    clicks = []
    chat._chat_log.on_click(clicks.append)
    page.emulate_media(reduced_motion="reduce")
    serve_component(page, chat)
    log = page.locator(".chat-feed-log")
    latest = log.get_by_role("button", name="Scroll to latest")
    expect(latest).to_be_visible()
    log.evaluate("""(el, noMovement) => {
        el.addEventListener('scrollend', e => e.stopImmediatePropagation(), true)
        if (noMovement) {
            // A no-op scrollTo emits neither scroll nor scrollend.
            el.scrollTo = () => { delete el.scrollTo }
        }
    }""", no_movement)
    latest.press("Enter")
    expect(log.get_by_text("Line 24")).to_be_in_viewport()
    expect(latest).to_be_hidden()
    expect(log).to_be_focused()
    wait_until(lambda: len(clicks) == 1, page)


@pytest.mark.parametrize("limit", [0, 100, 400])
def test_chat_feed_auto_scroll_limit(page, limit):
    """Measure the gap before the reply, even if the reply itself exceeds the limit."""
    chat = ChatFeed(*(ChatMessage(f"Line {i}") for i in range(15)), height=260, auto_scroll_limit=limit)
    append = pn.widgets.Button(label="Append")
    append.on_click(lambda _: chat.send("Long reply\n\n" * 20, respond=False))
    serve_component(page, pn.Column(chat, append))
    log = page.locator(".chat-feed-log")
    wait_until(lambda: chat._chat_log.visible_range == (14, 15), page)
    if limit:
        log.evaluate("el => el.scrollTop -= 250")
        expect(log.get_by_role("button", name="Scroll to latest")).to_be_visible()
    top = log.evaluate("el => el.scrollTop")
    page.get_by_role("button", name="Append").click()
    reply = log.get_by_text("Long reply", exact=True).last
    if limit == 400:
        expect(reply).to_be_in_viewport()
        wait_until(lambda: _bottom_gap(log) <= 1, page)
    else:
        expect(reply).to_be_attached()
        expect(log.get_by_role("button", name="Scroll to latest")).to_have_text("1 new message")
        assert abs(log.evaluate("el => el.scrollTop") - top) <= 1


@pytest.mark.parametrize(("scrolled_up", "keep_first"), [(False, False), (True, False), (True, True)])
def test_chat_feed_replace_history(page, scrolled_up, keep_first):
    """A different conversation opens at its own latest message, without a backlog."""
    chat = ChatFeed(*(ChatMessage(f"Line {i}") for i in range(12)), height=240, load_buffer=6)
    replace = pn.widgets.Button(label="Replace")
    prefix = chat.objects[:1] if keep_first else []
    replace.on_click(lambda _: chat.param.update(objects=prefix + [ChatMessage(f"Other {i}") for i in range(25)]))
    serve_component(page, pn.Column(chat, replace))
    log = page.locator(".chat-feed-log")
    latest = log.get_by_role("button", name="Scroll to latest")
    wait_until(lambda: chat._chat_log.visible_range == (11, 12), page)
    if scrolled_up:
        log.hover()
        page.mouse.wheel(0, -300)
        expect(latest).to_be_visible()
        wait_until(lambda: chat._chat_log.visible_range != (11, 12), page)
    page.get_by_role("button", name="Replace").click()
    expect(log.get_by_text("Other 24")).to_be_attached(timeout=15_000)
    expect(log.get_by_text("Other 24")).to_be_in_viewport()
    expect(latest).to_be_hidden()
    log.hover()
    page.mouse.wheel(0, -260)
    expect(latest).to_have_accessible_name("Scroll to latest")


def test_chat_feed_follows_new_conversation_after_clear(page):
    """Clearing a scrolled-up chat resets the reading position for the next reply."""
    chat = ChatFeed(*(ChatMessage(f"Line {i}") for i in range(12)), height=240)
    clear = pn.widgets.Button(label="Clear")
    clear.on_click(lambda _: chat.clear())
    send = pn.widgets.Button(label="Send")
    send.on_click(lambda _: chat.send("Welcome\n\n" * 20 + "Last line", respond=False))
    serve_component(page, pn.Column(chat, pn.Row(clear, send)))
    log = page.locator(".chat-feed-log")
    expect(log.get_by_text("Line 11")).to_be_in_viewport()
    log.hover()
    page.mouse.wheel(0, -300)
    latest = log.get_by_role("button", name="Scroll to latest")
    expect(latest).to_be_visible()
    page.get_by_role("button", name="Clear").click()
    expect(log.locator("[data-feed-child-id]")).to_have_count(0)
    expect(latest).to_be_hidden()
    page.get_by_role("button", name="Send").click()
    expect(log.get_by_text("Last line")).to_be_in_viewport()


def test_chat_feed_scroll_index_without_button(page):
    """Setting the index navigates within history even with the button disabled."""
    chat = ChatFeed(*(ChatMessage(f"Line {i}") for i in range(18)), height=240, scroll_button_threshold=0)
    go = pn.widgets.Button(label="Go to line")
    go.on_click(lambda _: chat._chat_log.param.update(scroll_index=3))
    serve_component(page, pn.Column(chat, go))
    log = page.locator(".chat-feed-log")
    expect(log.get_by_text("Line 17")).to_be_in_viewport()
    page.get_by_role("button", name="Go to line").click()
    expect(log.get_by_text("Line 3", exact=True)).to_be_in_viewport()
    expect(log.locator(".scroll-button")).to_have_count(0)


def test_chat_feed_counts_arrivals_beyond_the_loaded_window(page):
    """A limited scroll request must not replace the reader's history with the tail."""
    chat = ChatFeed(
        *(ChatMessage(f"Line {i}") for i in range(40)),
        height=240, width=500, view_latest=False, load_buffer=6,
    )
    append = pn.widgets.Button(label="Append")
    append.on_click(lambda _: chat.stream("Newest"))
    serve_component(page, pn.Column(chat, append))
    log = page.locator(".chat-feed-log")
    first = log.get_by_text("Line 0", exact=True)
    expect(first).to_be_in_viewport()
    page.get_by_role("button", name="Append").click()
    latest = log.get_by_role("button", name="Scroll to latest")
    expect(latest).to_have_text("1 new message")
    expect(first).to_be_in_viewport()
    expect(log.get_by_text("Newest")).not_to_be_attached()
    # The bottom of one page of history is not the bottom of the chat.
    last = log.locator("[data-feed-child-id]").last
    previous_id = last.get_attribute("data-feed-child-id")
    log.evaluate("el => el.scrollTop = el.scrollHeight")
    expect(last).not_to_have_attribute("data-feed-child-id", previous_id)
    expect(latest).to_have_text("1 new message")
    expect(log.get_by_text("Newest")).not_to_be_attached()
    latest.click()
    expect(log.get_by_text("Newest")).to_be_in_viewport()
    expect(latest).to_be_hidden()


def test_chat_interface_keeps_latest_above_growing_input(page):
    """A smaller viewport should not strand a reader who was at the bottom."""
    chat = ChatInterface(objects=[ChatMessage(f"Line {i}") for i in range(15)], height=440)
    serve_component(page, chat)
    log = page.locator(".chat-feed-log")
    wait_until(lambda: log.evaluate("el => el.scrollTop > 0") and _bottom_gap(log) <= 1, page)
    initial = log.evaluate("el => el.clientHeight")
    area = page.locator("textarea").first
    area.fill("draft\n" * 5)
    wait_until(lambda: log.evaluate("el => el.clientHeight") < initial and _bottom_gap(log) <= 1, page)
    # Shrinking the composer clamps scrollTop without an upward gesture.
    area.clear()
    wait_until(lambda: log.evaluate("el => el.clientHeight") == initial, page)
    area.fill("draft\n" * 5)
    wait_until(lambda: log.evaluate("el => el.clientHeight") < initial and _bottom_gap(log) <= 1, page)
    log.hover()
    page.mouse.wheel(0, -100)
    latest = log.get_by_role("button", name="Scroll to latest")
    expect(latest).to_be_visible()
    assert abs(_bottom_gap(log) - 100) <= 1
    page.emulate_media(reduced_motion="reduce")
    latest.focus()
    latest.press("Enter")
    expect(log).to_be_focused()
    wait_until(lambda: _bottom_gap(log) <= 1, page)


def test_chat_feed_focus_when_scrolling_past_button(page):
    """Manually reaching the end should not strand focus on a hidden button."""
    chat = ChatFeed(*(ChatMessage(f"Line {i}") for i in range(12)), height=240, view_latest=False)
    serve_component(page, chat)
    log = page.locator(".chat-feed-log")
    latest = log.get_by_role("button", name="Scroll to latest")
    latest.focus()
    log.evaluate("el => el.scrollTop = el.scrollHeight")
    expect(latest).to_be_hidden()
    expect(log).to_be_focused()
    expect(log).to_have_accessible_name("Chat messages")


def test_chat_feed_edit_does_not_count_as_arrival(page):
    """Editing an existing reply while reading history should not increment the badge."""
    chat = ChatFeed(*(ChatMessage(f"Line {i}", show_edit_icon=True) for i in range(12)), height=360, view_latest=False)
    serve_component(page, chat)
    log = page.locator(".chat-feed-log")
    log.get_by_text("Line 1", exact=True).hover()
    log.get_by_role("button", name="Edit", exact=True).nth(1).click()
    editor = log.get_by_placeholder("Edit message...")
    editor.fill("Edited text")
    editor.press("Enter")
    expect(log.get_by_text("Edited text")).to_be_in_viewport()
    expect(log.get_by_role("button", name="Scroll to latest")).to_have_accessible_name("Scroll to latest")


def test_chat_interface_follows_step_and_attachment(page):
    """Both a taller answer and a taller composer should leave the last line visible."""
    step = ChatStep("Result\n\n" * 18, title="Details", collapsed=True)
    chat = ChatInterface(objects=[ChatMessage(f"Line {i}") for i in range(12)] + [ChatMessage(step)], height=500)
    # The answer grows from the server. A reader expanding it would keep it in view instead.
    expand = Button(label="Expand", on_click=lambda _: setattr(step, "collapsed", False))
    serve_component(page, Column(chat, expand))
    log = page.locator(".chat-feed-log")
    toggle = log.get_by_role("button", name="Show more").last
    wait_until(lambda: chat._chat_log.visible_range == (12, 13), page)
    expect(toggle).to_be_in_viewport()
    height = log.evaluate("el => el.scrollHeight")
    page.get_by_role("button", name="Expand").click()
    wait_until(lambda: log.evaluate("el => el.scrollHeight") > height + 400 and _bottom_gap(log) <= 1, page)
    viewport = log.evaluate("el => el.clientHeight")
    page.locator('input[type="file"]').set_input_files(dict(name="notes.txt", mimeType="text/plain", buffer=b"Notes"))
    wait_until(lambda: log.evaluate("el => el.clientHeight") < viewport and _bottom_gap(log) <= 1, page)


def test_chat_interface_recalls_sent_messages(page):
    def echo(contents, user, instance):
        return f"Echo: {contents}"

    chat = ChatInterface(callback=echo)
    serve_component(page, chat)

    textarea = page.locator("textarea").first
    textarea.fill("Hello")
    textarea.press("Enter")
    wait_until(lambda: len(chat.objects) == 2, page)
    textarea.fill("World")
    page.get_by_role("button", name="Send message").click()
    wait_until(lambda: len(chat.objects) == 4, page)
    expect(textarea).to_be_focused(timeout=5000)

    textarea.press("ArrowUp")
    expect(textarea).to_have_value("World")
    textarea.press("ArrowUp")
    expect(textarea).to_have_value("Hello")
    textarea.press("ArrowDown")
    textarea.press("ArrowDown")
    expect(textarea).to_have_value("")
