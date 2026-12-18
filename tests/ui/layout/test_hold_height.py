import pytest

pytest.importorskip("playwright")

import panel as pn
from panel.tests.util import serve_component, wait_until
from playwright.sync_api import expect

from panel_material_ui.layout import (
    Accordion,
    Card,
    Column,
    Container,
    Details,
    FlexBox,
    FloatPanel,
    Grid,
    Paper,
    Row,
    Tabs,
)
from panel_material_ui.widgets import Button
from panel_material_ui.wrappers import Fullscreen

pytestmark = pytest.mark.ui

# The host's border-box height in CSS pixels, the coordinate system the
# ResizeObserver reports in, so transforms on ancestors do not scale it.
HEIGHT = """
const css_height = (el) => {
  const s = getComputedStyle(el)
  let h = parseFloat(s.height)
  if (s.boxSizing !== "border-box") {
    h += ["paddingTop", "paddingBottom", "borderTopWidth", "borderBottomWidth"]
      .reduce((total, prop) => total + (parseFloat(s[prop]) || 0), 0)
  }
  return h
}
"""

# Records the host's height every animation frame and every size the
# ResizeObserver reports (sizes laid out between two frames), whether a
# min-height is pinned and whether the given text is in the DOM yet, so a
# collapse that lasts a single frame shows up.
START_SAMPLER = HEIGHT + """
const has_text = (root, text) => {
  if (text == null) {
    return false
  }
  if (root.shadowRoot && has_text(root.shadowRoot, text)) {
    return true
  }
  for (const child of root.children ?? []) {
    if (child.textContent.includes(text) || has_text(child, text)) {
      return true
    }
  }
  return false
}
return (el, text) => {
  const initial = el.style.minHeight
  const s = window._hold = {frames: [], observed: [], sampling: true, start: performance.now()}
  const sample = () => {
    s.frames.push([css_height(el), el.style.minHeight !== initial, performance.now() - s.start, has_text(el, text)])
    if (s.sampling) {
      requestAnimationFrame(sample)
    }
  }
  requestAnimationFrame(sample)
  new ResizeObserver((entries) => {
    for (const entry of entries) {
      s.observed.push([entry.borderBoxSize[0].blockSize, s.frames.length])
    }
  }).observe(el)
}
"""

STOP_SAMPLER = """
() => {
  window._hold.sampling = false
  return window._hold
}
"""

# Resolves with the host's height once it has not changed for five frames.
WAIT_STABLE = HEIGHT + """
return (el) => new Promise((resolve) => {
  let last = null
  let same = 0
  const step = () => {
    const h = css_height(el)
    same = last !== null && Math.abs(h - last) < 0.5 ? same + 1 : 0
    last = h
    if (same >= 5) {
      resolve(h)
    } else {
      requestAnimationFrame(step)
    }
  }
  requestAnimationFrame(step)
})
"""


def js(body):
    return f"(...args) => {{ const fn = (() => {{ {body} }})(); return fn(...args) }}"


def markdown(label, lines=30):
    return pn.pane.Markdown("\n\n".join(f"{label} line {i}" for i in range(lines)))


def markdown_ready(page, label):
    return page.get_by_text(f"{label} line 29")


def bokeh(label):
    from bokeh.plotting import figure
    fig = figure(height=400, sizing_mode="stretch_width", css_classes=[f"plot-{label}"])
    fig.line([0, 1, 2], [0, 1, 0])
    return pn.pane.Bokeh(fig, sizing_mode="stretch_width")


def bokeh_ready(page, label):
    return page.locator(f".plot-{label} canvas").first


def tabulator(label):
    pd = pytest.importorskip("pandas")
    return pn.widgets.Tabulator(pd.DataFrame({"a": range(20), "b": [f"tab-{label}"] * 20}))


def tabulator_ready(page, label):
    return page.locator(".tabulator-cell", has_text=f"tab-{label}").last


def nested(label, n=10, lines=3):
    return Column(*(markdown(f"{label}-{i}", lines) for i in range(n)))


def nested_ready(page, label, n=10, lines=3):
    return page.get_by_text(f"{label}-{n - 1} line {lines - 1}")


def serve_and_settle(page, layout, swap, ready, wrapper=None):
    """Serves the layout below a button that swaps its children and waits
    until the initial children have rendered and the height is stable."""
    button = Button(label="Swap", on_click=lambda e: swap())
    serve_component(page, wrapper(layout) if wrapper else pn.Column(button, layout))
    expect(ready).to_be_visible()
    el = page.locator(".hold").first
    old = el.evaluate(js(WAIT_STABLE))
    return el, old


def sample_swap(page, el, ready, text=None, rate=6):
    """Clicks Swap with the CPU throttled, waits for the new children to be
    visible and the height to settle, and returns the samples and height."""
    cdp = page.context.new_cdp_session(page)
    cdp.send("Emulation.setCPUThrottlingRate", {"rate": rate})
    try:
        el.evaluate(js(START_SAMPLER), text)
        page.get_by_role("button", name="Swap").click()
        expect(ready).to_be_visible(timeout=10000)
        # Guard only: the pin is expected to be gone well before this.
        page.wait_for_function("() => !window._hold.frames.at(-1)[1]", timeout=5000)
        new = el.evaluate(js(WAIT_STABLE))
        samples = page.evaluate(STOP_SAMPLER)
    finally:
        cdp.send("Emulation.setCPUThrottlingRate", {"rate": 1})
    return new, samples


def swap_and_sample(page, layout, swap, ready_old, ready_new, wrapper=None, text=None, rate=6):
    el, old = serve_and_settle(page, layout, swap, ready_old, wrapper)
    new, samples = sample_swap(page, el, ready_new, text, rate)
    return old, new, samples


def painted_heights(samples):
    """Heights at every frame: the size sampled in requestAnimationFrame,
    replaced by the last size the ResizeObserver reported before the next
    frame, i.e. the layout that was painted."""
    heights = [frame[0] for frame in samples["frames"]]
    for size, frame in samples["observed"]:
        if 0 < frame <= len(heights):
            heights[frame - 1] = size
    return heights


def pinned_duration(samples):
    """How long the pin was visible while the page was responsive: a gap
    between frames longer than 250 ms is the main thread being blocked,
    e.g. by Tabulator building its rows, when nothing can paint or release."""
    pinned = [t for _, p, t, _ in samples["frames"] if p]
    return sum(min(b - a, 250) for a, b in zip(pinned[:-1], pinned[1:], strict=True))


def assert_same_height_swap(old, new, samples):
    """A swap for content of the same height neither dips nor jumps and is
    released once the new children rendered, not by the safety timeout."""
    heights = painted_heights(samples)
    assert old > 50
    assert new == pytest.approx(old, abs=2)
    assert min(heights) >= old - 1, (old, new, [round(h) for h in heights])
    assert pinned_duration(samples) < 1800, samples["frames"]


@pytest.mark.parametrize("factory, ready", [
    (markdown, markdown_ready),
    (bokeh, bokeh_ready),
    (tabulator, tabulator_ready),
    (nested, nested_ready),
], ids=["Markdown", "Bokeh", "Tabulator", "nested"])
def test_column_swap_keeps_height(page, factory, ready):
    col = Column(factory("A"), css_classes=["hold"])
    old, new, samples = swap_and_sample(
        page, col, lambda: setattr(col, "objects", [factory("B")]),
        ready(page, "A"), ready(page, "B"),
    )
    assert_same_height_swap(old, new, samples)


@pytest.mark.parametrize("layout", [
    lambda o: Row(o, css_classes=["hold"]),
    lambda o: FlexBox(o, css_classes=["hold"]),
    lambda o: Paper(o, css_classes=["hold"]),
    lambda o: Container(o, css_classes=["hold"]),
    lambda o: Grid(o, css_classes=["hold"]),
    lambda o: Card(o, title="Card", css_classes=["hold"]),
    lambda o: Details(o, title="Details", collapsed=False, css_classes=["hold"]),
    lambda o: Accordion(("A", o), active=[0], css_classes=["hold"]),
    lambda o: Tabs(("A", o), ("Other", "Other"), css_classes=["hold"]),
], ids=["Row", "FlexBox", "Paper", "Container", "Grid", "Card", "Details", "Accordion", "Tabs"])
def test_layout_swap_keeps_height(page, layout):
    container = layout(nested("A"))

    def swap():
        if isinstance(container, (Accordion, Tabs)):
            container[0] = ("A", nested("B"))
        else:
            container[0] = nested("B")

    old, new, samples = swap_and_sample(page, container, swap, nested_ready(page, "A"), nested_ready(page, "B"))
    assert_same_height_swap(old, new, samples)


@pytest.mark.parametrize("scale", [0.75, 1.25])
def test_column_swap_keeps_height_under_scaled_ancestor(page, scale):
    col = Column(nested("A"), css_classes=["hold"])
    button = Button(label="Swap", on_click=lambda e: setattr(col, "objects", [nested("B")]))

    def wrapper(layout):
        return pn.Column(button, pn.Column(layout, styles={"transform": f"scale({scale})", "transform-origin": "top left"}))

    old, new, samples = swap_and_sample(
        page, col, lambda: None, nested_ready(page, "A"), nested_ready(page, "B"), wrapper=wrapper,
    )
    assert_same_height_swap(old, new, samples)
    assert max(painted_heights(samples)) <= old + 1


def test_column_swap_to_shorter_content_settles_in_one_step(page):
    col = Column(nested("A", lines=6), css_classes=["hold"])
    old, new, samples = swap_and_sample(
        page, col, lambda: setattr(col, "objects", [nested("B", n=2)]),
        nested_ready(page, "A", lines=6), nested_ready(page, "B", n=2),
    )
    assert new < old / 2
    heights = []
    for h in painted_heights(samples):
        if not heights or abs(heights[-1] - h) > 1:
            heights.append(h)
    assert heights == [pytest.approx(old, abs=1), pytest.approx(new, abs=1)]
    assert pinned_duration(samples) < 1800


def test_column_swap_to_taller_content_grows_immediately(page):
    col = Column(nested("A", n=2), css_classes=["hold"])
    old, new, samples = swap_and_sample(
        page, col, lambda: setattr(col, "objects", [nested("B")]),
        nested_ready(page, "A", n=2), nested_ready(page, "B"), text="B-9 line 2",
    )
    assert new > 2 * old
    heights = painted_heights(samples)
    assert min(heights) >= old - 1, [round(h) for h in heights]
    # The first frame with the taller content in the DOM is already taller.
    first_ready = next(i for i, frame in enumerate(samples["frames"]) if frame[3])
    assert heights[first_ready] > old + 1, (first_ready, [round(h) for h in heights])


def test_tabs_replacing_inactive_tab_does_not_hold(page):
    active = pn.pane.Markdown("\n\n".join(f"A line {i}" for i in range(30)))
    tabs = Tabs(("A", active), ("Other", "Other"), active=0, css_classes=["hold"])

    def swap():
        active.object = "Short"
        tabs[1] = ("Other", pn.pane.Markdown("Replaced"))

    old, new, samples = swap_and_sample(page, tabs, swap, markdown_ready(page, "A"), page.get_by_text("Short"))
    assert new < old / 2
    assert pinned_duration(samples) < 1000, samples["frames"]
    shrunk = next(t for h, _, t, _ in samples["frames"] if h < old / 2)
    assert shrunk < 1500


SCROLLER = """(el) => {
  const find = (node) => {
    if (node.scrollHeight > node.clientHeight + 100 && getComputedStyle(node).overflowY !== "visible") {
      return node
    }
    for (const child of [...(node.shadowRoot?.children ?? []), ...node.children]) {
      const found = find(child)
      if (found) {
        return found
      }
    }
    return null
  }
  return find(el)
}"""


def scrolled_column(page, size, swap, **kwargs):
    col = Column(nested("A", n=20), scroll=True, css_classes=["hold"], **size, **kwargs)
    el, old = serve_and_settle(page, col, lambda: swap(col), page.get_by_text("A-0 line 0"))
    assert old == pytest.approx(300, abs=1)
    scroller = el.evaluate_handle(SCROLLER)
    scroller.evaluate("(s) => { s.scrollTop = 500 }")
    page.wait_for_function("(s) => s.scrollTop === 500", arg=scroller)
    return col, el, scroller


@pytest.mark.parametrize("rate", [1, 6])
@pytest.mark.parametrize("size", [{"height": 300}, {"max_height": 300}], ids=["height", "max_height"])
def test_scrolled_column_keeps_scroll_position(page, size, rate):
    _, el, scroller = scrolled_column(page, size, lambda col: setattr(col, "objects", [nested("B", n=20)]))
    new, samples = sample_swap(page, el, nested_ready(page, "B", n=20), rate=rate)
    assert new == pytest.approx(300, abs=1)
    assert scroller.evaluate("(s) => s.scrollTop") == pytest.approx(500, abs=1)
    if "height" in size:
        assert not any(frame[1] for frame in samples["frames"])
        assert {round(frame[0]) for frame in samples["frames"]} == {300}


@pytest.mark.parametrize("rate", [1, 6])
def test_managed_scrolled_column_keeps_scroll_position(page, rate):
    col, el, scroller = scrolled_column(
        page, {"height": 300}, lambda col: setattr(col, "objects", [nested("B", n=20)]), scroll_button_threshold=1,
    )
    wait_until(lambda: col.scroll_position == 500, page)
    sample_swap(page, el, nested_ready(page, "B", n=20), rate=rate)
    assert scroller.evaluate("(s) => s.scrollTop") == pytest.approx(500, abs=1)
    assert col.scroll_position == pytest.approx(500, abs=1)


def swap_with_scroll(target):
    def swap(col):
        col.objects = [nested("B", n=20)]
        col.scroll_position = target
    return swap


@pytest.mark.parametrize("rate", [1, 6])
@pytest.mark.parametrize("target", [0, 100])
def test_explicit_scroll_position_wins_over_the_hold(page, target, rate):
    col, el, scroller = scrolled_column(
        page, {"height": 300}, swap_with_scroll(target), scroll_button_threshold=1,
    )
    wait_until(lambda: col.scroll_position == 500, page)
    sample_swap(page, el, nested_ready(page, "B", n=20), rate=rate)
    assert scroller.evaluate("(s) => s.scrollTop") == pytest.approx(target, abs=1)


DELAY_CHILD_COMMIT = """(el, [mount_frames, nested_frames]) => {
  const find_view = (v) => {
    if (v.el === el) {
      return v
    }
    for (const child of v.child_views ?? []) {
      const found = find_view(child)
      if (found) {
        return found
      }
    }
    return null
  }
  let view = null
  for (const root of Object.values(Bokeh.index)) {
    view = find_view(root)
    if (view) {
      break
    }
  }
  const wait_frames = (n, fn) => {
    let remaining = n
    const step = () => {
      if (--remaining <= 0) {
        fn()
      } else {
        requestAnimationFrame(step)
      }
    }
    requestAnimationFrame(step)
  }
  if (!view) {
    throw new Error("Could not find Bokeh view for element")
  }
  const callbacks = view._child_callbacks.get("objects")
  if (!callbacks || callbacks.length < 2) {
    throw new Error(`Unexpected callbacks: ${callbacks?.length}`)
  }
  // use_hold_height runs in the outer wrapper effect, so its settle callback is
  // registered last; delay the earlier React child-update callbacks.
  for (let i = 0; i < callbacks.length - 1; i++) {
    const orig_cb = callbacks[i]
    callbacks[i] = (new_views, ...rest) => {
      for (const child_view of new_views ?? []) {
        if (child_view.model?.render_module != null && nested_frames > 0 && !child_view.model._delayed) {
          child_view.model._delayed = true
          const orig = child_view.model.render_module
          child_view.model.resolved_render_module = null
          child_view.model.render_module = orig.then((mod) => new Promise((resolve) => {
            wait_frames(nested_frames, () => resolve(mod))
          }))
        }
      }
      if (mount_frames > 0) {
        wait_frames(mount_frames, () => orig_cb(new_views, ...rest))
      } else {
        orig_cb(new_views, ...rest)
      }
    }
  }
}"""


@pytest.mark.parametrize("size", [{"height": 300}, {"max_height": 300}], ids=["height", "max_height"])
def test_scrolled_column_keeps_scroll_position_with_delayed_mount(page, size):
    """Holding the scroll extent must wait for a slow child commit rather than releasing after a few frames."""
    _, el, scroller = scrolled_column(page, size, lambda col: setattr(col, "objects", [nested("B", n=20)]))
    el.evaluate(DELAY_CHILD_COMMIT, [8, 2])
    new, _ = sample_swap(page, el, nested_ready(page, "B", n=20), rate=1)
    assert new == pytest.approx(300, abs=1)
    assert scroller.evaluate("(s) => s.scrollTop") == pytest.approx(500, abs=1)


def test_scrolled_column_hold_cleans_up_on_removal(page):
    """Removing a held layout while a delayed child swap is pending must remove the spacer and emit no errors."""
    col = Column(nested("A", n=20), scroll=True, height=300, css_classes=["hold"])
    holder = pn.Column(col)
    swap_btn = Button(label="Swap", on_click=lambda e: setattr(col, "objects", [nested("B", n=20)]))
    remove_btn = Button(label="Remove", on_click=lambda e: setattr(holder, "objects", [pn.pane.Markdown("Removed")]))
    msgs, _ = serve_component(page, pn.Column(swap_btn, remove_btn, holder))
    expect(page.get_by_text("A-0 line 0")).to_be_visible()
    el = page.locator(".hold").first
    scroller = el.evaluate_handle(SCROLLER)
    scroller.evaluate("(s) => { s.scrollTop = 500 }")
    page.wait_for_function("(s) => s.scrollTop === 500", arg=scroller)
    el.evaluate(DELAY_CHILD_COMMIT, [40, 4])

    spacer_count = """(s) => {
      const root = s.shadowRoot ?? s
      return [...root.children].filter((c) =>
        c.tagName === "DIV" &&
        c.style.position === "absolute" &&
        c.style.visibility === "hidden" &&
        c.style.pointerEvents === "none"
      ).length
    }"""
    assert scroller.evaluate(spacer_count) == 0

    page.get_by_role("button", name="Swap").click()
    page.wait_for_function(f"(s) => ({spacer_count})(s) === 1", arg=scroller, timeout=5000)
    page.get_by_role("button", name="Remove").click()
    expect(page.get_by_text("Removed")).to_be_visible()
    page.wait_for_function("(s) => !s.isConnected", arg=scroller, timeout=5000)
    assert scroller.evaluate(spacer_count) == 0
    page.wait_for_timeout(300)
    errors = [m.text for m in msgs if m.type == "error" and "favicon" not in m.text.lower()]
    assert errors == []


@pytest.mark.parametrize("factory", [
    lambda: FloatPanel(pn.pane.Markdown("Floating body", height=100), status="minimized"),
    lambda: FloatPanel(pn.pane.Markdown("Floating body", height=100), status="closed"),
    lambda: Fullscreen(pn.pane.Markdown("Body"), toolbar=[Button(label="Hidden")]),
], ids=["minimized", "closed", "inactive-fullscreen"])
def test_unmounted_children_do_not_delay_release(page, factory):
    """A hidden body or toolbar must not delay a shrinking sibling."""
    sibling = factory()
    col = Column(sibling, pn.pane.Markdown("Tall sibling", height=400), css_classes=["hold"])
    old, new, samples = swap_and_sample(
        page, col, lambda: setattr(col, "objects", [sibling, pn.pane.Markdown("Short sibling", height=40)]),
        page.get_by_text("Tall sibling"), page.get_by_text("Short sibling"), rate=1,
    )
    assert old >= 400
    assert old - new == pytest.approx(360, abs=1)
    assert pinned_duration(samples) < 1000, samples["frames"]
