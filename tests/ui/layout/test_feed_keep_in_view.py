import asyncio

import pytest

pytest.importorskip("playwright")

from panel.layout.spacer import Spacer
from panel.tests.util import serve_component, wait_until
from panel_material_ui.chat import ChatFeed, ChatMessage
from panel_material_ui.layout import Column, Feed
from panel_material_ui.widgets import Button
from playwright.sync_api import expect

pytestmark = pytest.mark.ui

FEED_HEIGHT = 400


def _growable(index, grow_by, delay=0):
    spacer = Spacer(height=80, styles={"background": "lightsteelblue"})

    async def grow(_):
        if delay:
            await asyncio.sleep(delay)
        spacer.height += grow_by

    button = Button(label=f"Grow {index}", on_click=grow)
    return Column(button, spacer, css_classes=[f"child-{index}"]), spacer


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

    page.get_by_role("button", name="Grow 3").click()
    wait_until(lambda: spacers[3].height == 230, page)

    def fully_visible():
        bounds = _bounds(page, scroller, 3)
        assert bounds["bottom"] - bounds["top"] > 200
        assert bounds["top"] >= -1
        assert bounds["bottom"] <= bounds["view"] + 1

    wait_until(fully_visible, page)


def test_feed_aligns_the_top_of_a_child_taller_than_the_view(page):
    _, spacers, scroller = _serve_feed(page, grow_by=500)
    _scroll_bottom_to(page, scroller, 3)

    page.get_by_role("button", name="Grow 3").click()
    wait_until(lambda: spacers[3].height == 580, page)

    def top_aligned():
        bounds = _bounds(page, scroller, 3)
        assert bounds["bottom"] - bounds["top"] > FEED_HEIGHT
        assert abs(bounds["top"]) <= 1

    wait_until(top_aligned, page)


def test_feed_reveals_the_part_of_a_taller_child_that_fits(page):
    # The part around the button fits the view, but its padded child does not, so
    # aligning the child's top would cut off the bottom of the part.
    part, spacer = _growable(3, grow_by=FEED_HEIGHT - 140)
    padded = Column(Spacer(height=40), part, Spacer(height=100))
    children = [_growable(i, grow_by=0)[0] for i in range(3)] + [padded]
    children += [_growable(i, grow_by=0)[0] for i in range(4, 8)]
    serve_component(page, Feed(*children, height=FEED_HEIGHT, css_classes=["test-keep-in-view"]))
    scroller = page.locator(".test-keep-in-view").first
    expect(page.locator(".child-0").first).to_be_visible()
    _scroll_bottom_to(page, scroller, 3, gap=110)

    page.get_by_role("button", name="Grow 3").click()
    wait_until(lambda: spacer.height == FEED_HEIGHT - 60, page)

    def part_fully_visible():
        bounds = _bounds(page, scroller, 3)
        assert bounds["bottom"] - bounds["top"] > FEED_HEIGHT - 60
        assert bounds["top"] >= -1
        assert bounds["bottom"] <= bounds["view"] + 1

    wait_until(part_fully_visible, page)


def test_feed_child_growing_above_the_view_does_not_move_visible_children(page):
    spacers = []

    def grow_first(_):
        spacers[0].height += 200

    outside = Button(label="Grow first", on_click=grow_first)
    _, feed_spacers, scroller = _serve_feed(page, grow_by=0, extra=(outside,))
    spacers.extend(feed_spacers)
    _scroll_bottom_to(page, scroller, 5)
    before = _bounds(page, scroller, 4)["top"]
    assert _bounds(page, scroller, 0)["bottom"] < 0

    page.get_by_role("button", name="Grow first").click()
    wait_until(lambda: spacers[0].height == 280, page)
    page.wait_for_timeout(300)
    assert abs(_bounds(page, scroller, 4)["top"] - before) <= 1


def test_feed_user_scroll_during_growth_wins(page):
    _, spacers, scroller = _serve_feed(page, grow_by=150, delay=1)
    _scroll_bottom_to(page, scroller, 3)

    page.get_by_role("button", name="Grow 3").click()
    scroller.hover()
    page.mouse.wheel(0, -60)
    wait_until(lambda: _bounds(page, scroller, 3)["bottom"] > FEED_HEIGHT - 10 + 30, page)
    page.wait_for_timeout(200)
    scrolled = _scroll_top(scroller)

    wait_until(lambda: spacers[3].height == 230, page)
    page.wait_for_timeout(500)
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

    page.get_by_role("button", name="Grow 3").focus()
    page.keyboard.press("Enter")
    wait_until(lambda: spacers[3].height == 230, page)

    def fully_visible():
        bounds = _bounds(page, scroller, 3)
        assert bounds["top"] >= -1
        assert bounds["bottom"] <= bounds["view"] + 1

    wait_until(fully_visible, page)


def test_feed_keep_in_view_disabled(page):
    _, spacers, scroller = _serve_feed(page, grow_by=150, keep_in_view=False)
    _scroll_bottom_to(page, scroller, 3)
    scroll_top = _scroll_top(scroller)

    page.get_by_role("button", name="Grow 3").click()
    wait_until(lambda: spacers[3].height == 230, page)
    page.wait_for_timeout(300)
    assert _scroll_top(scroller) == scroll_top
