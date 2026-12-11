import pytest

pytest.importorskip('playwright')

from panel.tests.util import serve_component, wait_until
from panel_material_ui import Reveal
from panel_material_ui.layout import Column, Paper
from panel_material_ui.pane import Typography
from playwright.sync_api import expect

pytestmark = pytest.mark.ui


def _app(duration=400):
    reveal = Reveal(color="error", duration=duration)
    cards = [
        Paper(Typography(f"Card {i}"), height=300, width=200, css_classes=["late"] if i in (6, 8) else [])
        for i in range(10)
    ]
    return Column(reveal, *cards), reveal


def _outline(page, text):
    return page.get_by_text(text).evaluate("""el => {
      let node = el;
      while (node) {
        if (node.classList?.contains("late")) return node.style.outline;
        node = node.parentNode ?? node.host;
      }
      return null;
    }""")


def test_reveal_scrolls_to_and_outlines_marked_elements(page):
    layout, reveal = _app()
    serve_component(page, layout)
    expect(page.get_by_text("Card 0")).to_be_in_viewport()

    reveal.scroll_to("late")
    expect(page.get_by_text("Card 6")).to_be_in_viewport()
    wait_until(lambda: "solid" in (_outline(page, "Card 6") or ""), page)
    assert "solid" in _outline(page, "Card 8")
    wait_until(lambda: _outline(page, "Card 6") == "", page)


def test_reveal_without_highlight(page):
    layout, reveal = _app()
    serve_component(page, layout)

    reveal.scroll_to("late", highlight=False)
    expect(page.get_by_text("Card 6")).to_be_in_viewport()
    assert _outline(page, "Card 6") == ""


def test_reveal_class_added_with_request(page):
    layout, reveal = _app()
    serve_component(page, layout)

    target = layout[3]
    target.css_classes = ["fresh"]
    reveal.scroll_to("fresh")
    expect(page.get_by_text("Card 2")).to_be_in_viewport()


def test_reveal_focus_moves_keyboard_focus(page):
    layout, reveal = _app()
    serve_component(page, layout)

    reveal.scroll_to("late", focus=True)
    wait_until(lambda: page.evaluate("""() => {
      let node = document.activeElement;
      while (node?.shadowRoot?.activeElement) node = node.shadowRoot.activeElement;
      return node?.classList.contains("late") ?? false;
    }"""), page)


def test_reveal_reduced_motion_jumps(page):
    page.emulate_media(reduced_motion="reduce")
    # The outline and its transition are removed after `duration`, so keep
    # them long enough to observe on a slow runner.
    layout, reveal = _app(duration=10_000)
    serve_component(page, layout)

    reveal.scroll_to("late")
    expect(page.get_by_text("Card 6")).to_be_in_viewport()
    wait_until(lambda: "solid" in (_outline(page, "Card 6") or ""), page)
    transition = page.get_by_text("Card 6").evaluate("""el => {
      let node = el;
      while (node && !node.classList?.contains("late")) node = node.parentNode ?? node.host;
      return node.style.transition;
    }""")
    assert transition.startswith("none")


def test_reveal_repeated_within_duration_restores_original_outline(page):
    layout, reveal = _app()
    serve_component(page, layout)

    reveal.scroll_to("late")
    wait_until(lambda: "solid" in (_outline(page, "Card 6") or ""), page)
    reveal.scroll_to("late")
    page.wait_for_timeout(100)
    assert "solid" in _outline(page, "Card 6")
    wait_until(lambda: _outline(page, "Card 6") == "", page)
    wait_until(lambda: _outline(page, "Card 8") == "", page)


def test_reveal_settled_waits_until_element_stops_moving(page):
    from panel_material_ui.widgets import Button

    reveal = Reveal(color="error", duration=1000)
    trigger = Button(label="Scroll settled")
    trigger.on_click(lambda _: reveal.scroll_to("moving", settled=True, settle_timeout=3000))
    cards = [
        Paper(Typography(f"Card {i}"), height=300, width=200, css_classes=["moving"] if i == 6 else [])
        for i in range(10)
    ]
    serve_component(page, Column(reveal, trigger, *cards))
    expect(page.get_by_text("Card 0")).to_be_in_viewport()

    # The click starts shifting the target element's margin for ~400ms, so the
    # movement outlasts the round trip to the server however slow it is, and
    # records when scrollIntoView actually runs relative to the final movement.
    page.evaluate("""() => {
      function findMoving(root) {
        for (const el of root.querySelectorAll("*")) {
          if (el.classList.contains("moving")) return el
          if (el.shadowRoot) {
            const hit = findMoving(el.shadowRoot)
            if (hit) return hit
          }
        }
        return null
      }
      const target = findMoving(document)
      const orig = target.scrollIntoView.bind(target)
      window.__revealTest = {scrolledAt: null, stoppedAt: null}
      target.scrollIntoView = (...args) => {
        window.__revealTest.scrolledAt = performance.now()
        return orig(...args)
      }
      document.addEventListener("click", () => {
        let step = 0
        const timer = setInterval(() => {
          step += 1
          target.style.marginTop = `${step * 12}px`
          if (step >= 8) {
            clearInterval(timer)
            window.__revealTest.stoppedAt = performance.now()
          }
        }, 50)
      }, {capture: true, once: true})
    }""")

    page.get_by_role("button", name="Scroll settled").click()
    expect(page.get_by_text("Card 6")).to_be_in_viewport()
    wait_until(lambda: page.evaluate("() => window.__revealTest.scrolledAt != null"), page)
    info = page.evaluate("() => window.__revealTest")
    assert info["stoppedAt"] is not None
    assert info["scrolledAt"] >= info["stoppedAt"]


def test_reveal_settled_timeout_scrolls_moving_element(page):
    from panel_material_ui.widgets import Button

    reveal = Reveal(color="error", duration=400)
    trigger = Button(label="Scroll with timeout")
    trigger.on_click(lambda _: reveal.scroll_to("endless", highlight=False, settled=True, settle_timeout=1000))
    cards = [
        Paper(Typography(f"Card {i}"), height=300, width=200, css_classes=["endless"] if i == 6 else [])
        for i in range(10)
    ]
    serve_component(page, Column(reveal, trigger, *cards))

    page.evaluate("""() => {
      function findTarget(root) {
        for (const el of root.querySelectorAll("*")) {
          if (el.classList.contains("endless")) return el
          if (el.shadowRoot) {
            const hit = findTarget(el.shadowRoot)
            if (hit) return hit
          }
        }
        return null
      }
      const target = findTarget(document)
      const orig = target.scrollIntoView.bind(target)
      window.__revealTest = {clickedAt: null, scrolledAt: null}
      target.scrollIntoView = (...args) => {
        window.__revealTest.scrolledAt = performance.now()
        return orig(...args)
      }
      document.addEventListener("click", () => {
        window.__revealTest.clickedAt = performance.now()
      }, {capture: true, once: true})
      // Never still between two checks, so only the timeout ends the wait.
      let step = 0
      window.__endlessTimer = setInterval(() => {
        step += 1
        target.style.marginTop = `${(step * 3) % 240}px`
      }, 20)
    }""")

    try:
        page.get_by_role("button", name="Scroll with timeout").click()
        expect(page.get_by_text("Card 6")).to_be_in_viewport()
        wait_until(lambda: page.evaluate("() => window.__revealTest.scrolledAt != null"), page)
    finally:
        page.evaluate("() => clearInterval(window.__endlessTimer)")
    info = page.evaluate("() => window.__revealTest")
    assert info["scrolledAt"] - info["clickedAt"] >= 1000


def test_reveal_sticky_class_clears_sticky_bar(page):
    from panel_material_ui.widgets import Button

    reveal = Reveal(settled=True, sticky_class="sticky-bar")
    trigger = Button(label="Jump to card 2")
    trigger.on_click(lambda _: reveal.scroll_to("target-card", highlight=False, block="start"))
    bar = Paper(
        Typography("Sticky Bar"),
        height=80,
        sizing_mode="stretch_width",
        css_classes=["sticky-bar"],
        styles={"position": "sticky", "top": "0px", "z-index": "10"},
    )
    cards = [
        Paper(Typography(f"Item {i}"), height=250, width=300, css_classes=["target-card"] if i == 2 else [])
        for i in range(12)
    ]
    scroller = Column(bar, *cards, height=500, scroll=True, css_classes=["scroll-box"])
    serve_component(page, Column(reveal, trigger, scroller))

    # Scroll far down so Item 2 sits above the visible area, then reveal it.
    page.evaluate("""() => {
      function findBox(root) {
        for (const el of root.querySelectorAll("*")) {
          if (el.classList.contains("scroll-box")) return el
          if (el.shadowRoot) {
            const hit = findBox(el.shadowRoot)
            if (hit) return hit
          }
        }
        return null
      }
      const box = findBox(document)
      box.scrollTop = 2000
    }""")

    page.get_by_role("button", name="Jump to card 2").click()
    expect(page.get_by_text("Item 2")).to_be_in_viewport()
    wait_until(lambda: (
        page.get_by_text("Item 2").bounding_box()["y"]
        >= page.get_by_text("Sticky Bar").bounding_box()["y"] + page.get_by_text("Sticky Bar").bounding_box()["height"]
    ), page)
