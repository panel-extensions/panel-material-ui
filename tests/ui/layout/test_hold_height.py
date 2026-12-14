import pytest

pytest.importorskip("playwright")

import panel as pn

from panel.tests.util import serve_component
from panel_material_ui.layout import (
    Accordion, Card, Column, Container, Details, FlexBox, Grid, Paper, Row, Tabs,
)
from panel_material_ui.widgets import Button
from playwright.sync_api import expect

pytestmark = pytest.mark.ui

# Records the host's height every animation frame and every size the
# ResizeObserver reports (sizes laid out between two frames), plus whether a
# min-height is pinned, so a collapse that lasts a single frame shows up.
START_SAMPLER = """
(el) => {
  const initial = el.style.minHeight
  const s = window._hold = {frames: [], observed: [], sampling: true, start: performance.now()}
  const sample = () => {
    s.frames.push([el.getBoundingClientRect().height, el.style.minHeight !== initial, performance.now() - s.start])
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


def markdown(label, lines=30):
    return pn.pane.Markdown("\n\n".join(f"{label} line {i}" for i in range(lines)))


def holoviews(label):
    import holoviews as hv
    import holoviews.plotting.bokeh  # noqa: F401
    return pn.pane.HoloViews(hv.Curve([0, 1, 0], label=label).opts(responsive=True, height=400))


def tabulator(label):
    pd = pytest.importorskip("pandas")
    return pn.widgets.Tabulator(pd.DataFrame({"a": range(20), "b": [label] * 20}))


def nested(label, n=10, lines=3):
    return Column(*(markdown(f"{label}-{i}", lines) for i in range(n)))


def swap_and_sample(page, layout, swap, selector=".hold"):
    """Serves the layout, swaps its children on a button click with the CPU
    throttled and returns the sampled heights around the swap."""
    button = Button(label="Swap", on_click=lambda e: swap())
    serve_component(page, pn.Column(button, layout))
    el = page.locator(selector).first
    expect(el).to_be_visible()
    page.wait_for_timeout(300)
    old = el.bounding_box()["height"]
    cdp = page.context.new_cdp_session(page)
    cdp.send("Emulation.setCPUThrottlingRate", {"rate": 6})
    el.evaluate(START_SAMPLER)
    page.get_by_role("button", name="Swap").click()
    page.wait_for_function(
        "() => window._hold.frames.some(([h, pinned]) => pinned) || performance.now() - window._hold.start > 1500",
        timeout=5000,
    )
    page.wait_for_function("() => !window._hold.frames.at(-1)[1]", timeout=5000)
    page.wait_for_timeout(500)
    samples = page.evaluate(STOP_SAMPLER)
    cdp.send("Emulation.setCPUThrottlingRate", {"rate": 1})
    new = el.bounding_box()["height"]
    return old, new, samples


def painted_heights(samples):
    """Heights at every frame: the size sampled in requestAnimationFrame,
    replaced by the last size the ResizeObserver reported before the next
    frame, i.e. the layout that was painted."""
    heights = [h for h, _, _ in samples["frames"]]
    for size, frame in samples["observed"]:
        if 0 < frame <= len(heights):
            heights[frame - 1] = size
    return heights


def assert_no_collapse(old, new, samples):
    heights = painted_heights(samples)
    assert min(heights) >= min(old, new) - 1, (old, new, [round(h) for h in heights])
    # Released once the new children rendered, not by the safety timeout.
    pinned = [t for _, p, t in samples["frames"] if p]
    assert pinned and pinned[-1] - pinned[0] < 1800, pinned


@pytest.mark.parametrize("factory", [markdown, holoviews, tabulator, nested])
def test_column_swap_keeps_height(page, factory):
    col = Column(factory("A"), css_classes=["hold"])
    old, new, samples = swap_and_sample(page, col, lambda: setattr(col, "objects", [factory("B")]))
    assert_no_collapse(old, new, samples)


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

    old, new, samples = swap_and_sample(page, container, swap)
    assert_no_collapse(old, new, samples)


def test_column_swap_to_shorter_content_settles_in_one_step(page):
    col = Column(nested("A", lines=6), css_classes=["hold"])
    old, new, samples = swap_and_sample(page, col, lambda: setattr(col, "objects", [nested("B", n=2)]))
    assert new < old / 2
    heights = []
    for h in painted_heights(samples):
        if not heights or abs(heights[-1] - h) > 1:
            heights.append(h)
    assert heights == [pytest.approx(old, abs=1), pytest.approx(new, abs=1)]


def test_column_swap_to_taller_content_grows_immediately(page):
    col = Column(nested("A", n=2), css_classes=["hold"])
    old, new, samples = swap_and_sample(page, col, lambda: setattr(col, "objects", [nested("B")]))
    assert new > 2 * old
    assert_no_collapse(old, new, samples)


def test_fixed_height_column_is_not_pinned(page):
    col = Column(nested("A"), height=300, scroll=True, css_classes=["hold"])
    button = Button(label="Swap", on_click=lambda e: setattr(col, "objects", [nested("B")]))
    serve_component(page, pn.Column(button, col))
    el = page.locator(".hold").first
    expect(el).to_be_visible()
    el.evaluate(START_SAMPLER)
    page.get_by_role("button", name="Swap").click()
    expect(page.get_by_text("B-0 line 0")).to_be_visible()
    page.wait_for_timeout(300)
    samples = page.evaluate(STOP_SAMPLER)
    assert not any(pinned for _, pinned, _ in samples["frames"])
    assert {round(h) for h, _, _ in samples["frames"]} == {300}
