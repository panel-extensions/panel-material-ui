import pytest

pytest.importorskip('playwright')

from panel.tests.util import serve_component, wait_until
from playwright.sync_api import expect

from panel_material_ui.base import MaterialUIComponent
from panel_material_ui.layout import Column
from panel_material_ui.widgets import Button, TextInput

pytestmark = pytest.mark.ui

# The number of style sheets carrying MUI's CssBaseline, recognised by its
# `html` rule, in each shadow root on the page.
BASELINE_COUNTS = """() => {
  const counts = {}
  const visit = (root) => {
    let n = 0
    for (const s of root.querySelectorAll('style')) {
      let rules = []
      try { rules = [...s.sheet.cssRules] } catch (e) {}
      if (rules.some(r => r.selectorText === 'html' && r.style.getPropertyValue('-webkit-text-size-adjust'))) {
        n++
      }
    }
    if (root !== document) {
      const name = root.host.dataset.root ?? root.host.className.split(' ')[0]
      counts[name] = [...(counts[name] ?? []), n]
    }
    for (const el of root.querySelectorAll('*')) {
      if (el.shadowRoot) {
        visit(el.shadowRoot)
      }
    }
  }
  visit(document)
  return counts
}"""

COMPUTED = """() => {
  const out = {}
  const visit = (root) => {
    for (const el of root.querySelectorAll('.MuiButton-root')) {
      const s = getComputedStyle(el)
      const label = el.textContent.split(' ')[0]
      out[label] = [s.boxSizing, s.fontFamily, s.fontSize, s.fontWeight, s.lineHeight, s.color, s.backgroundColor, s.padding, el.getBoundingClientRect().height]
    }
    for (const el of root.querySelectorAll('*')) {
      if (el.shadowRoot) {
        visit(el.shadowRoot)
      }
    }
  }
  visit(document)
  return out
}"""


class SharedCacheTree(MaterialUIComponent):
    """
    Renders several baselines on the emotion cache of its own style root, the
    way components sharing a style root do, and two on a second cache whose
    styles go to a separate shadow root. `StyleRootBaseline` is bound by the
    ThemedTransform, which also wraps the component in one.
    """

    _esm = """
import {useState} from "react"
import createCache from "@emotion/cache"
import {CacheProvider} from "@emotion/react"
import {Button} from "@mui/material"

export function render() {
  const [other] = useState(() => {
    const host = document.createElement("div")
    host.dataset.root = "other"
    document.body.append(host)
    return createCache({key: "other", container: host.attachShadow({mode: "open"})})
  })
  return (
    <StyleRootBaseline>
      <StyleRootBaseline>
        <Button variant="contained">Nested button</Button>
      </StyleRootBaseline>
      <StyleRootBaseline/>
      <CacheProvider value={other}>
        <StyleRootBaseline>
          <StyleRootBaseline/>
        </StyleRootBaseline>
      </CacheProvider>
    </StyleRootBaseline>
  )
}
"""


def test_one_css_baseline_per_emotion_cache(page):
    serve_component(page, SharedCacheTree())
    expect(page.locator(".MuiButton-root")).to_have_count(1)
    wait_until(lambda: 'other' in page.evaluate(BASELINE_COUNTS), page)
    counts = page.evaluate(BASELINE_COUNTS)
    assert counts['other'] == [1]
    assert sum(sum(v) for v in counts.values()) == 2


def test_classic_renders_css_baseline_per_component(page):
    serve_component(page, Column(
        *(Button(label=f"Button {i}") for i in range(3)),
        TextInput(label="Input"),
    ))
    expect(page.locator(".MuiButton-root")).to_have_count(3)
    expect(page.locator(".MuiInputBase-input")).to_have_count(1)
    counts = page.evaluate(BASELINE_COUNTS)
    # The Column and each of its four children render into a shadow root of
    # their own, and each one gets its own baseline.
    assert sorted(n for v in counts.values() for n in v if n) == [1] * 5


def test_nested_baselines_style_like_classic_component(page):
    serve_component(page, Column(
        Button(label="Classic button", variant="contained"),
        SharedCacheTree(),
    ))
    expect(page.locator(".MuiButton-root")).to_have_count(2)
    wait_until(lambda: len(page.evaluate(COMPUTED)) == 2, page)
    styles = page.evaluate(COMPUTED)
    assert styles['Classic'] == styles['Nested']
    assert styles['Nested'][0] == 'border-box'
