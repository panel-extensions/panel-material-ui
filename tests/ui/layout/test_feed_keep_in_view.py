import asyncio

import pytest

pytest.importorskip("playwright")

from panel.tests.util import serve_component, wait_until
from panel.layout.spacer import Spacer
from panel_material_ui.chat import ChatFeed, ChatMessage
from panel_material_ui.layout import Column, Feed
from panel_material_ui.widgets import Button
from playwright.sync_api import expect

pytestmark = pytest.mark.ui

FEED_HEIGHT = 400


def _growable(index, grow_by, delay=0, lead=0):
    spacer = Spacer(height=80, styles={"background": "lightsteelblue"})

    async def grow(_):
        if delay:
            await asyncio.sleep(delay)
        spacer.height += grow_by

    button = Button(label=f"Grow {index}", on_click=grow)
    objects = (Spacer(height=lead), button, spacer) if lead else (button, spacer)
    return Column(*objects, css_classes=[f"child-{index}"]), spacer


def _bounds(page, scroller, index):
    child = page.locator(f".child-{index}").first.bounding_box()
    view = scroller.bounding_box()
    return {
        "top": child["y"] - view["y"],
        "bottom": child["y"] + child["height"] - view["y"],
        "view": view["height"],
    }


def _scroll_bottom_to(page, scroller, index, gap=10):
    """Scroll so the child's bottom sits `gap` pixels above the viewport bottom."""
    # Retried, since a feed may still be settling at its latest child when this starts.
    def scrolled():
        bounds = _bounds(page, scroller, index)
        delta = bounds["bottom"] - bounds["view"] + gap
        scroller.evaluate("(el, delta) => { el.scrollTop += delta }", delta)
        page.wait_for_timeout(200)
        assert abs(_bounds(page, scroller, index)["bottom"] - (bounds["view"] - gap)) <= 1

    wait_until(scrolled, page)


def _height(page, index):
    return page.locator(f".child-{index}").first.bounding_box()["height"]


def _frames(page):
    page.evaluate("() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)))")


def _rendered_growth(page, index, before, by):
    """Wait until the browser has laid out the growth, and the feed has had frames to react."""
    wait_until(lambda: _assert_grown(page, index, before, by), page)
    _frames(page)


def _assert_grown(page, index, before, by):
    assert _height(page, index) >= before + by - 1


def _scroll_top(scroller):
    return scroller.evaluate("(el) => el.scrollTop")


def _serve_feed(page, grow_by, delay=0, extra=(), **params):
    children, spacers = zip(*(_growable(i, grow_by, delay) for i in range(8)), strict=True)
    feed = Feed(*children, height=FEED_HEIGHT, css_classes=["test-keep-in-view"], **params)
    serve_component(page, Column(*extra, feed) if extra else feed)
    scroller = page.locator(".test-keep-in-view").first
    expect(page.locator(".child-0").first).to_be_visible()
    return feed, spacers, scroller


def test_feed_keeps_a_growing_child_fully_in_view(page):
    _, spacers, scroller = _serve_feed(page, grow_by=150)
    _scroll_bottom_to(page, scroller, 3)
    before = _height(page, 3)

    page.get_by_role("button", name="Grow 3").click()
    _rendered_growth(page, 3, before, 150)

    def fully_visible():
        bounds = _bounds(page, scroller, 3)
        assert bounds["top"] >= -1
        assert abs(bounds["bottom"] - bounds["view"]) <= 1

    wait_until(fully_visible, page)


def test_feed_aligns_the_top_of_a_child_taller_than_the_view(page):
    _, spacers, scroller = _serve_feed(page, grow_by=500)
    _scroll_bottom_to(page, scroller, 3)
    before = _height(page, 3)

    page.get_by_role("button", name="Grow 3").click()
    _rendered_growth(page, 3, before, 500)

    def top_aligned():
        bounds = _bounds(page, scroller, 3)
        assert bounds["bottom"] - bounds["top"] > FEED_HEIGHT
        assert abs(bounds["top"]) <= 1

    wait_until(top_aligned, page)


def test_feed_reveals_the_part_of_a_taller_child_that_fits(page):
    # The part around the button fits the view, but its padded child does not, so
    # aligning the child's top would cut off the bottom of the part.
    part, spacer = _growable(3, grow_by=FEED_HEIGHT - 180)
    padded = Column(Spacer(height=40), part, Spacer(height=100))
    children = [_growable(i, grow_by=0)[0] for i in range(3)] + [padded]
    children += [_growable(i, grow_by=0)[0] for i in range(4, 8)]
    serve_component(page, Feed(*children, height=FEED_HEIGHT, css_classes=["test-keep-in-view"]))
    scroller = page.locator(".test-keep-in-view").first
    expect(page.locator(".child-0").first).to_be_visible()
    _scroll_bottom_to(page, scroller, 3, gap=110)

    before = _height(page, 3)
    page.get_by_role("button", name="Grow 3").click()
    _rendered_growth(page, 3, before, FEED_HEIGHT - 180)

    def part_fully_visible():
        bounds = _bounds(page, scroller, 3)
        assert bounds["top"] >= -1
        assert bounds["bottom"] <= bounds["view"] + 1

    wait_until(part_fully_visible, page)


@pytest.mark.parametrize("native_anchoring", [True, False])
def test_feed_child_growing_above_the_view_does_not_move_visible_children(page, native_anchoring):
    spacers = []

    def grow_first(_):
        spacers[0].height += 200

    outside = Button(label="Grow first", on_click=grow_first)
    _, feed_spacers, scroller = _serve_feed(page, grow_by=0, extra=(outside,))
    spacers.extend(feed_spacers)
    if not native_anchoring:
        scroller.evaluate("(el) => { el.style.overflowAnchor = 'none' }")
    _scroll_bottom_to(page, scroller, 5)
    before = _bounds(page, scroller, 4)["top"]
    assert _bounds(page, scroller, 0)["bottom"] < 0
    first = _height(page, 0)

    page.get_by_role("button", name="Grow first").click()
    _rendered_growth(page, 0, first, 200)
    assert abs(_bounds(page, scroller, 4)["top"] - before) <= 1


def _assert_scrolled_up(scroller, start):
    assert _scroll_top(scroller) <= start - 30


def test_feed_user_scroll_during_growth_wins(page):
    _, spacers, scroller = _serve_feed(page, grow_by=150, delay=1)
    _scroll_bottom_to(page, scroller, 3)

    before = _height(page, 3)
    start = _scroll_top(scroller)

    page.get_by_role("button", name="Grow 3").click()
    scroller.hover()
    page.mouse.wheel(0, -60)
    wait_until(lambda: _assert_scrolled_up(scroller, start), page)
    scrolled = _scroll_top(scroller)
    assert spacers[3].height == 80

    _rendered_growth(page, 3, before, 150)
    assert abs(_scroll_top(scroller) - scrolled) <= 1


def test_chat_feed_keeps_a_growing_message_fully_in_view(page):
    messages, spacers = [], []
    for i in range(8):
        child, spacer = _growable(i, grow_by=150)
        messages.append(ChatMessage(child, user="Bot"))
        spacers.append(spacer)
    feed = ChatFeed(*messages, height=FEED_HEIGHT, css_classes=["test-chat-keep-in-view"])
    serve_component(page, feed)
    scroller = page.locator(".test-chat-keep-in-view .chat-feed-log").first
    expect(page.locator(".child-7").first).to_be_visible()

    wait_until(lambda: scroller.evaluate("(el) => el.scrollHeight - el.scrollTop - el.clientHeight") <= 1, page)
    _scroll_bottom_to(page, scroller, 4)

    page.get_by_role("button", name="Grow 4").click()
    wait_until(lambda: spacers[4].height == 230, page)

    def fully_visible():
        bounds = _bounds(page, scroller, 4)
        assert bounds["bottom"] - bounds["top"] > 200
        assert bounds["top"] >= -1
        assert bounds["bottom"] <= bounds["view"] + 1

    wait_until(fully_visible, page)


def _serve_chat_at_latest(page, heights):
    """A ChatFeed following its latest message, whose button sets its spacer to each of *heights*."""
    messages, spacers = [], []
    for i in range(8):
        child, spacer = _growable(i, grow_by=0)
        messages.append(ChatMessage(child, user="Bot"))
        spacers.append(spacer)

    async def resize(_):
        for height in heights:
            spacers[7].height = height
            await asyncio.sleep(0.15)

    messages[7].object[0].on_click(resize)
    serve_component(page, ChatFeed(*messages, height=FEED_HEIGHT, css_classes=["test-chat-latest"]))
    scroller = page.locator(".test-chat-latest .chat-feed-log").first
    expect(page.locator(".child-7").first).to_be_visible()
    wait_until(lambda: _assert_at_bottom(scroller), page)
    # The feed keeps scrolling to its latest message until its layout has settled.
    wait_until(lambda: _keeps_still(scroller, frames=60), page)
    return spacers, scroller


def _keeps_still(scroller, frames):
    return scroller.evaluate(
        """async (el, frames) => {
          const sample = () => `${el.scrollHeight} ${el.scrollTop}`
          let last = sample(), still = 0
          for (let i = 0; i < 2 * frames && still < frames; i++) {
            await new Promise(requestAnimationFrame)
            const now = sample()
            still = now === last ? still + 1 : 0
            last = now
          }
          return still >= frames
        }""",
        frames,
    )


def test_chat_feed_aligns_the_top_of_its_latest_message_grown_past_the_view(page):
    spacers, scroller = _serve_chat_at_latest(page, [FEED_HEIGHT + 200])
    button = page.get_by_role("button", name="Grow 7")
    button.click()
    wait_until(lambda: spacers[7].height == FEED_HEIGHT + 200, page)
    _frames(page)

    def top_aligned():
        bounds = _bounds(page, scroller, 7)
        assert bounds["bottom"] - bounds["top"] > FEED_HEIGHT
        assert 0 <= bounds["top"] <= 10

    wait_until(top_aligned, page)
    expect(button).to_be_in_viewport(ratio=1)


def test_chat_feed_keeps_its_latest_message_in_view_when_its_content_is_swapped(page):
    # The old content goes before the new one renders, as when a message switches tabs.
    spacers, scroller = _serve_chat_at_latest(page, [20, FEED_HEIGHT - 100])
    page.locator(".child-7").first.evaluate(
        """(el) => {
          window.__h7 = []
          new ResizeObserver((entries) => {
            for (const e of entries) window.__h7.push(e.contentRect.height)
          }).observe(el)
        }"""
    )
    page.get_by_role("button", name="Grow 7").click()
    wait_until(lambda: spacers[7].height == FEED_HEIGHT - 100, page)
    _frames(page)

    def fully_visible():
        bounds = _bounds(page, scroller, 7)
        assert bounds["bottom"] - bounds["top"] > FEED_HEIGHT - 100
        assert bounds["top"] >= -1
        assert bounds["bottom"] <= bounds["view"] + 1

    wait_until(fully_visible, page)
    # The shrunk content must have rendered, or the swap was merged into one resize.
    assert min(page.evaluate("window.__h7")) < 120


def test_chat_feed_streaming_into_an_interacted_message_keeps_following(page):
    feed = ChatFeed(
        *(ChatMessage(f"message {i}", user="Bot") for i in range(6)),
        height=FEED_HEIGHT, css_classes=["test-chat-stream"],
    )
    last = feed.objects[-1]

    async def stream(_):
        for i in range(20):
            feed.stream(f"\n\nline {i}", message=last)
            await asyncio.sleep(0.05)

    start = Button(label="Stream", on_click=stream)
    serve_component(page, Column(start, feed))
    scroller = page.locator(".test-chat-stream .chat-feed-log").first
    expect(page.get_by_text("message 5", exact=True)).to_be_visible()
    wait_until(lambda: scroller.evaluate("(el) => el.scrollHeight - el.scrollTop - el.clientHeight") <= 1, page)

    page.get_by_text("message 5", exact=True).click()
    page.get_by_role("button", name="Stream").click()
    expect(page.get_by_text("line 19")).to_be_attached()
    page.wait_for_timeout(300)

    def at_bottom():
        assert scroller.evaluate("(el) => el.scrollHeight - el.scrollTop - el.clientHeight") <= 1

    wait_until(at_bottom, page)
    assert last.object.count("line") == 20


def test_feed_keeps_a_child_grown_from_the_keyboard_in_view(page):
    _, spacers, scroller = _serve_feed(page, grow_by=150)
    _scroll_bottom_to(page, scroller, 3)

    before = _height(page, 3)
    page.get_by_role("button", name="Grow 3").focus()
    page.keyboard.press("Enter")
    _rendered_growth(page, 3, before, 150)

    def fully_visible():
        bounds = _bounds(page, scroller, 3)
        assert bounds["top"] >= -1
        assert abs(bounds["bottom"] - bounds["view"]) <= 1

    wait_until(fully_visible, page)


def test_feed_keep_in_view_disabled(page):
    _, _, scroller = _serve_feed(page, grow_by=150, keep_in_view=False)
    _scroll_bottom_to(page, scroller, 3)
    scroll_top = _scroll_top(scroller)
    before = _height(page, 3)

    page.get_by_role("button", name="Grow 3").click()
    _rendered_growth(page, 3, before, 150)
    assert _scroll_top(scroller) == scroll_top


def test_feed_aligns_the_top_of_a_partly_visible_child_growing_past_both_edges(page):
    children = [_growable(i, grow_by=550, lead=170 if i == 3 else 0)[0] for i in range(8)]
    serve_component(page, Feed(*children, height=FEED_HEIGHT, css_classes=["test-keep-in-view"]))
    scroller = page.locator(".test-keep-in-view").first
    expect(page.locator(".child-0").first).to_be_visible()
    wait_until(lambda: _assert_top_at(page, scroller, 3, -100), page)
    before = _height(page, 3)

    page.get_by_role("button", name="Grow 3").click()
    _rendered_growth(page, 3, before, 550)

    def top_aligned():
        assert abs(_bounds(page, scroller, 3)["top"]) <= 1

    wait_until(top_aligned, page)


def _assert_top_at(page, scroller, index, top):
    scroller.evaluate("(el, delta) => { el.scrollTop += delta }", _bounds(page, scroller, index)["top"] - top)
    page.wait_for_timeout(100)
    assert abs(_bounds(page, scroller, index)["top"] - top) <= 1


def _assert_aligned(page, scroller, index):
    assert abs(_bounds(page, scroller, index)["top"]) <= 1


def _serve_scroll_limit_feed(page):
    children, spacers = zip(*(_growable(i, 550) for i in range(8)), strict=True)
    feed = Feed(*children, height=FEED_HEIGHT, css_classes=["test-keep-in-view"], view_latest=False)
    buttons = [
        Button(label="Latest 5", on_click=lambda _: feed.scroll_to_latest(scroll_limit=5)),
        Button(label="Latest 600", on_click=lambda _: feed.scroll_to_latest(scroll_limit=600)),
    ]
    serve_component(page, Column(*buttons, feed))
    scroller = page.locator(".test-keep-in-view").first
    expect(page.locator(".child-0").first).to_be_visible()
    scroller.evaluate("(el) => { el.scrollTop = el.scrollHeight }")
    wait_until(lambda: _assert_at_bottom(scroller), page)
    return feed, spacers, scroller


def _assert_at_bottom(scroller):
    assert scroller.evaluate("(el) => el.scrollHeight - el.scrollTop - el.clientHeight") <= 1


def test_feed_scroll_to_latest_limit_is_honored_after_a_child_grew(page):
    _, _, scroller = _serve_scroll_limit_feed(page)
    before = _height(page, 7)
    page.get_by_role("button", name="Grow 7").click()
    _rendered_growth(page, 7, before, 550)
    wait_until(lambda: _assert_aligned(page, scroller, 7), page)
    scroll_top = _scroll_top(scroller)

    page.get_by_role("button", name="Latest 5").click()
    page.wait_for_timeout(500)
    assert _scroll_top(scroller) == scroll_top


def test_feed_scroll_to_latest_follows_when_the_content_grew_within_the_limit(page):
    _, _, scroller = _serve_scroll_limit_feed(page)
    before = _height(page, 7)
    page.get_by_role("button", name="Grow 7").click()
    _rendered_growth(page, 7, before, 550)

    page.get_by_role("button", name="Latest 600").click()
    wait_until(lambda: _assert_at_bottom(scroller), page)


def test_feed_unrelated_resize_below_does_not_release_the_child(page):
    spacers = []

    def grow_both(_):
        spacers[6].height += 10
        spacers[3].height += 150

    children, feed_spacers = zip(*(_growable(i, 0) for i in range(8)), strict=True)
    spacers.extend(feed_spacers)
    children[3][0].on_click(grow_both)
    feed = Feed(*children, height=FEED_HEIGHT, css_classes=["test-keep-in-view"], view_latest=False)
    serve_component(page, feed)
    scroller = page.locator(".test-keep-in-view").first
    expect(page.locator(".child-0").first).to_be_visible()
    _scroll_bottom_to(page, scroller, 3)
    before = _height(page, 3)

    page.get_by_role("button", name="Grow 3").click()
    _rendered_growth(page, 3, before, 150)

    def fully_visible():
        bounds = _bounds(page, scroller, 3)
        assert abs(bounds["bottom"] - bounds["view"]) <= 1

    wait_until(fully_visible, page)


def test_feed_new_child_below_releases_the_child_in_view(page):
    feed_ref = []
    spacers = []

    def append(_):
        feed_ref[0].append(_growable(8, 0)[0])

    def grow(_):
        spacers[3].height += 150

    extra = (Button(label="Append", on_click=append), Button(label="Grow outside", on_click=grow))
    feed, feed_spacers, scroller = _serve_feed(page, grow_by=0, extra=extra, view_latest=False)
    feed_ref.append(feed)
    spacers.extend(feed_spacers)
    _scroll_bottom_to(page, scroller, 3)
    page.get_by_role("button", name="Grow 3").click()
    page.get_by_role("button", name="Append").click()
    expect(page.locator(".child-8").first).to_be_attached()
    _frames(page)
    scroll_top = _scroll_top(scroller)
    before = _height(page, 3)

    page.get_by_role("button", name="Grow outside").click()
    _rendered_growth(page, 3, before, 150)
    assert _scroll_top(scroller) == scroll_top


def test_chat_feed_keep_in_view_does_not_resume_paused_following(page):
    messages, spacers = [], []
    for i in range(8):
        child, spacer = _growable(i, grow_by=150)
        messages.append(ChatMessage(child, user="Bot"))
        spacers.append(spacer)
    feed = ChatFeed(*messages, height=FEED_HEIGHT, css_classes=["test-chat-paused"])
    send = Button(label="Send", on_click=lambda _: feed.send("late reply", user="Bot", respond=False))
    serve_component(page, Column(send, feed))
    scroller = page.locator(".test-chat-paused .chat-feed-log").first
    expect(page.locator(".child-7").first).to_be_visible()

    def gap():
        return scroller.evaluate("(el) => el.scrollHeight - el.scrollTop - el.clientHeight")

    wait_until(lambda: gap() <= 1, page)
    scroller.hover()
    page.mouse.wheel(0, -120)
    wait_until(lambda: gap() > 60, page)

    page.get_by_role("button", name="Grow 7").click()
    wait_until(lambda: spacers[7].height == 230, page)
    _frames(page)
    wait_until(lambda: gap() <= 1, page)

    page.get_by_role("button", name="Send").click()
    expect(page.get_by_text("late reply")).to_be_attached()
    _frames(page)
    page.wait_for_timeout(300)
    assert gap() > 20
    expect(scroller.locator(".scroll-button")).to_have_text("1 new message")


def test_chat_feed_callback_output_keeps_following_after_a_click_in_the_response(page):
    async def callback(contents, user, instance):
        text = ""
        for i in range(40):
            text += f"Line {i}\n\n"
            yield text
            await asyncio.sleep(0.1)

    feed = ChatFeed(
        *(ChatMessage(f"message {i}", user="Bot") for i in range(6)),
        callback=callback, height=FEED_HEIGHT, css_classes=["test-chat-callback"],
    )
    serve_component(page, feed)
    scroller = page.locator(".test-chat-callback .chat-feed-log").first
    wait_until(lambda: _assert_at_bottom(scroller), page)

    feed.send("go", respond=True)
    line = page.get_by_text("Line 3", exact=True)
    line.wait_for()
    line.click()
    expect(page.get_by_text("Line 39", exact=True)).to_be_attached(timeout=20000)
    page.wait_for_timeout(500)

    def at_bottom():
        assert scroller.evaluate("(el) => el.scrollHeight - el.scrollTop - el.clientHeight") <= 2

    wait_until(at_bottom, page)
