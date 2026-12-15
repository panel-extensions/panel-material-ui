import re

import pytest

pytest.importorskip('playwright')

import panel as pn
from panel.io.state import state
from panel.tests.util import serve_component, wait_until
from playwright.sync_api import expect

from panel_material_ui.layout import FlexBox
from panel_material_ui.template import Page
from panel_material_ui.widgets import Button

pytestmark = pytest.mark.ui

LOGO = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='10' height='10'/%3E"


def test_page_theme_config_header_color(page):
    pg = Page()

    serve_component(page, pg)

    header = page.locator(".MuiAppBar-root")
    expect(header).to_have_css("background-color", "rgb(0, 114, 181)")

    pg.theme_config = {
        "palette": {
            "primary": {
                "main": "#000000"
            }
        }
    }
    expect(header).to_have_css("background-color", "rgb(0, 0, 0)")


def test_page_sidebar_resizable_handle_present(page):
    """Test that the resize handle is present when sidebar has content."""
    pg = Page(sidebar=[pn.pane.Markdown("# Sidebar Content")])

    serve_component(page, pg)

    # Check that sidebar is present
    sidebar = page.locator(".sidebar")
    expect(sidebar).to_be_visible()

    # Check that resize handle is present
    resize_handle = page.locator('[aria-label="Resize sidebar"]')
    expect(resize_handle).to_be_visible()
    expect(resize_handle).to_have_attribute("title", "Drag to resize sidebar")


def test_page_sidebar_default_width(page):
    """Test that sidebar has the default width of 320px."""
    pg = Page(sidebar=[pn.pane.Markdown("# Sidebar Content")])

    serve_component(page, pg)

    sidebar_paper = page.locator(".MuiDrawer-paper.sidebar")
    expect(sidebar_paper).to_have_css("width", "320px")


def test_page_sidebar_custom_width(page):
    """Test that sidebar respects custom width setting."""
    pg = Page(
        sidebar=[pn.pane.Markdown("# Sidebar Content")],
        sidebar_width=400
    )

    serve_component(page, pg)

    sidebar_paper = page.locator(".MuiDrawer-paper.sidebar")
    expect(sidebar_paper).to_have_css("width", "400px")


def test_page_sidebar_resize_drag(page):
    """Test that dragging the resize handle changes sidebar width."""
    pg = Page(sidebar=[pn.pane.Markdown("# Sidebar Content")])

    serve_component(page, pg)

    # Get initial sidebar width
    sidebar_paper = page.locator(".MuiDrawer-paper.sidebar")
    expect(sidebar_paper).to_have_css("width", "320px")

    # Get resize handle
    resize_handle = page.locator('[aria-label="Resize sidebar"]')
    expect(resize_handle).to_be_visible()

    # Get the bounding box for drag calculation
    handle_box = resize_handle.bounding_box()
    assert handle_box is not None

    # Drag the handle to the right to increase width
    page.mouse.move(handle_box["x"] + handle_box["width"] / 2, handle_box["y"] + handle_box["height"] / 2)
    page.mouse.down()
    page.mouse.move(handle_box["x"] + 100, handle_box["y"] + handle_box["height"] / 2)
    page.mouse.up()

    # Wait for the change to be applied
    page.wait_for_timeout(100)

    # Check that the width has increased (should be around 420px)
    # Using a range check since exact pixel values can vary
    assert pg.sidebar_width > 380, f"Expected sidebar_width > 380, got {pg.sidebar_width}"
    assert pg.sidebar_width < 440, f"Expected sidebar_width < 440, got {pg.sidebar_width}"


def test_page_sidebar_collapse_on_small_drag(page):
    """Test that dragging sidebar to very small width collapses it."""
    pg = Page(
        sidebar=[pn.pane.Markdown("# Sidebar Content")],
        sidebar_width=200  # Start with smaller width for easier testing
    )

    serve_component(page, pg)

    # Verify sidebar is initially open
    assert pg.sidebar_open is True
    sidebar_paper = page.locator(".MuiDrawer-paper.sidebar")
    expect(sidebar_paper).to_be_visible()

    # Get resize handle
    resize_handle = page.locator('[aria-label="Resize sidebar"]')
    expect(resize_handle).to_be_visible()

    # Get the bounding box for drag calculation
    handle_box = resize_handle.bounding_box()
    assert handle_box is not None

    # Drag the handle far to the left to trigger collapse (more than 150px to get below 50px threshold)
    page.mouse.move(handle_box["x"] + handle_box["width"] / 2, handle_box["y"] + handle_box["height"] / 2)
    page.mouse.down()
    page.mouse.move(handle_box["x"] - 180, handle_box["y"] + handle_box["height"] / 2)
    page.mouse.up()

    # Wait for the change to be applied
    page.wait_for_timeout(200)

    # Check that sidebar is now collapsed
    assert pg.sidebar_open is False, "Sidebar should be collapsed when dragged to small width"


def test_page_sidebar_no_handle_when_empty(page):
    """Test that no resize handle is present when sidebar is empty."""
    pg = Page()  # No sidebar content

    serve_component(page, pg)

    # Check that resize handle is not present
    resize_handle = page.locator('[aria-label="Resize sidebar"]')
    expect(resize_handle).not_to_be_visible()


def test_page_sidebar_handle_styling(page):
    """Test that the resize handle has proper styling and hover effects."""
    pg = Page(sidebar=[pn.pane.Markdown("# Sidebar Content")])

    serve_component(page, pg)

    resize_handle = page.locator('[aria-label="Resize sidebar"]')
    expect(resize_handle).to_be_visible()

    # Check that handle has col-resize cursor
    expect(resize_handle).to_have_css("cursor", "col-resize")

    # Check that handle is positioned at the right edge
    expect(resize_handle).to_have_css("position", "absolute")
    expect(resize_handle).to_have_css("right", "0px")
    expect(resize_handle).to_have_css("top", "0px")


def test_page_sidebar_width_persistence(page):
    """Test that sidebar width changes are reflected in the model."""
    pg = Page(sidebar=[pn.pane.Markdown("# Sidebar Content")])

    serve_component(page, pg)

    # Get initial width from model
    initial_width = pg.sidebar_width
    assert initial_width == 320

    # Simulate a programmatic width change
    pg.sidebar_width = 450

    # Wait for change to be applied
    page.wait_for_timeout(100)

    # Check that the CSS reflects the new width
    sidebar_paper = page.locator(".MuiDrawer-paper.sidebar")
    expect(sidebar_paper).to_have_css("width", "450px")


def test_page_main_width_default_unclamped(page):
    """By default the main content area is not clamped (no max-width)."""
    pg = Page(main=[pn.pane.Markdown("# Content")])

    serve_component(page, pg)

    main_content = page.locator(".main-content")
    expect(main_content).to_be_attached()
    expect(main_content).to_have_css("max-width", "none")


def test_page_main_width_custom(page):
    """main_width clamps and centers the main content area."""
    pg = Page(main=[pn.pane.Markdown("# Content")], main_width=800)

    serve_component(page, pg)

    main_content = page.locator(".main-content")
    expect(main_content).to_have_css("max-width", "800px")
    # Centered via alignSelf in the column flex parent (margin:auto would
    # compute to resolved pixels, so we assert on align-self instead).
    expect(main_content).to_have_css("align-self", "center")


def test_page_main_width_scrolls_from_gutter(page):
    """Regression for holoviz/panel#8959: the gutters around a clamped main area scroll it."""
    pg = Page(main=[pn.Column(*[pn.pane.Markdown(f"# Row {i}") for i in range(50)])], main_width=400)

    serve_component(page, pg)

    page.set_viewport_size({"width": 1200, "height": 600})
    scroller = page.locator(".main-scroll")
    content = page.locator(".main-content")
    expect(content).to_have_css("max-width", "400px")

    scroll_box = scroller.bounding_box()
    content_box = content.bounding_box()
    assert content_box["width"] == pytest.approx(400, abs=1)
    assert scroll_box["width"] > content_box["width"]
    page_right = page.locator(".mui-light, .mui-dark").evaluate_all(
        "els => Math.max(...els.map(el => el.getBoundingClientRect().right))"
    )
    assert scroll_box["x"] + scroll_box["width"] == pytest.approx(page_right, abs=1)

    page.mouse.move(scroll_box["x"] + 20, scroll_box["y"] + 100)
    page.mouse.wheel(0, 300)
    wait_until(lambda: scroller.evaluate("el => el.scrollTop") > 0, page)


def test_page_header_width_default_unclamped(page):
    """By default the header toolbar is not clamped (no max-width)."""
    pg = Page(main=[pn.pane.Markdown("# Content")])

    serve_component(page, pg)

    toolbar = page.locator(".header .MuiToolbar-root")
    expect(toolbar).to_have_css("max-width", "none")


def test_page_header_width_custom(page):
    """header_width clamps and centers the header toolbar content."""
    pg = Page(main=[pn.pane.Markdown("# Content")], header_width=900)

    serve_component(page, pg)

    toolbar = page.locator(".header .MuiToolbar-root")
    expect(toolbar).to_have_css("max-width", "900px")
    expect(toolbar).to_have_css("align-self", "center")


def test_page_main_width_css_string(page):
    """main_width accepts a CSS length string (resolved by the browser)."""
    # 60rem resolves to 960px at the default 16px root font size.
    pg = Page(main=[pn.pane.Markdown("# Content")], main_width="60rem")

    serve_component(page, pg)

    main_content = page.locator(".main-content")
    expect(main_content).to_have_css("max-width", "960px")
    expect(main_content).to_have_css("align-self", "center")


def test_page_main_width_breakpoint_dict(page):
    """main_width accepts a breakpoint dict, applying per-breakpoint clamps."""
    pg = Page(main=[pn.pane.Markdown("# Content")], main_width={"xs": "100%", "md": 800})

    serve_component(page, pg)

    main_content = page.locator(".main-content")
    # At/above the md breakpoint the 800px clamp applies.
    page.set_viewport_size({"width": 1200, "height": 800})
    expect(main_content).to_have_css("max-width", "800px")
    # Below md the clamp falls back to the xs entry (100%), i.e. not 800px.
    page.set_viewport_size({"width": 500, "height": 800})
    expect(main_content).not_to_have_css("max-width", "800px")


def test_page_header_width_independent_of_main_width(page):
    """Setting main_width does not clamp the header toolbar."""
    pg = Page(main=[pn.pane.Markdown("# Content")], main_width=800)

    serve_component(page, pg)

    toolbar = page.locator(".header .MuiToolbar-root")
    expect(toolbar).to_have_css("max-width", "none")
    main_content = page.locator(".main-content")
    expect(main_content).to_have_css("max-width", "800px")


def test_page_header_width_overrides_main_width(page):
    """header_width and main_width clamp the header and main area independently."""
    pg = Page(main=[pn.pane.Markdown("# Content")], main_width=800, header_width=1200)

    serve_component(page, pg)

    toolbar = page.locator(".header .MuiToolbar-root")
    expect(toolbar).to_have_css("max-width", "1200px")
    main_content = page.locator(".main-content")
    expect(main_content).to_have_css("max-width", "800px")



def test_page_title_links_to_site_url(page):
    pg = Page(title="My App", site_url="/home")

    serve_component(page, pg)

    title = page.locator(".MuiAppBar-root a:has(.title)")
    expect(title).to_have_attribute("href", "/home")
    expect(page.locator(".MuiAppBar-root .site")).to_have_count(0)
    expect(page.locator(".MuiAppBar-root .separator")).to_have_count(0)


def test_page_site_and_title_link_separately(page):
    pg = Page(title="My App", site="My Site", site_url="/home")

    serve_component(page, pg)

    site = page.locator(".MuiAppBar-root a:has(.site)")
    expect(site).to_have_text("My Site")
    expect(site).to_have_attribute("href", "/home")
    expect(page.locator(".MuiAppBar-root .separator")).to_have_text("/")
    title = page.locator(".MuiAppBar-root a:has(.title)")
    expect(title).to_have_text("My App")
    expect(title).to_have_attribute("href", "")

    pg.site = ""
    expect(page.locator(".MuiAppBar-root .site")).to_have_count(0)
    expect(title).to_have_attribute("href", "/home")


def test_page_pending_swap(page):
    """Keep the section controls mounted and usable until the app leaves the section."""
    nav = Button(label="Tables", width=180, margin=0)
    retry = Button(label="Retry", sizing_mode="stretch_width", margin=0)
    pg = Page(
        main_sidebar=[nav], main=[Button(label="Outgoing")], pending_slow=[retry],
        rail=[Button(label="Home")], header_color="paper", main_width=450,
        pending_delay=10000, pending_slow_delay=30000,
    )
    page.clock.install()
    serve_component(page, pg)
    outgoing = page.get_by_text("Outgoing")
    tables = page.get_by_role("button", name="Tables")
    expect(outgoing).to_be_visible()
    tables.focus()
    pg.pending = "main"
    bar = page.get_by_role("progressbar", name="Loading content")
    expect(bar).to_be_visible()
    expect(outgoing).to_be_hidden()
    expect(tables).to_be_focused()
    header = page.locator(".header").bounding_box()
    sidebar = page.locator(".main-sidebar").bounding_box()
    assert bar.bounding_box()["y"] == pytest.approx(header["y"] + header["height"], abs=0.5)
    assert bar.bounding_box()["x"] == pytest.approx(sidebar["x"] + sidebar["width"], abs=0.5)
    expect(page.get_by_text("Loading…")).to_be_hidden()
    page.clock.fast_forward(11000)
    expect(page.get_by_role("status")).to_have_text("Loading…")
    expect(page.get_by_text("Retry")).to_be_hidden()
    page.clock.fast_forward(20000)
    retry_button = page.get_by_role("button", name="Retry")
    expect(retry_button).to_be_visible()
    assert retry_button.bounding_box()["width"] == pytest.approx(bar.bounding_box()["width"], abs=0.5)
    expect(page.get_by_role("status")).to_have_count(0)
    page.keyboard.press("Tab")
    expect(retry_button).to_be_focused()
    page.keyboard.press("Enter")
    wait_until(lambda: retry.clicks == 1, page)
    pg.pending = "section"
    expect(tables).to_be_hidden()
    expect(retry_button).to_be_focused()
    expect(page.get_by_role("button", name="Home")).to_be_visible()
    assert bar.bounding_box()["x"] == pytest.approx(page.locator("main").bounding_box()["x"], abs=0.5)
    pg.main = [Button(label="Incoming")]
    pg.pending = None
    expect(page.get_by_text("Incoming")).to_be_visible()
    expect(tables).to_be_visible()
    expect(bar).to_be_hidden()
    expect(page.get_by_text("Retry")).to_be_hidden()


def _dispatch_pending(trigger, scope):
    trigger.evaluate("""(el, scope) => el.dispatchEvent(new CustomEvent('pmui-pending', {
        bubbles: true, composed: true, detail: scope
    }))""", scope)


def test_page_pending_browser_event(page):
    """An app can start and cancel progress locally, including from inside a shadow root."""
    page.emulate_media(reduced_motion="reduce")
    pg = Page(header=[Button(label="Navigate")], main=[Button(label="Current")], pending_delay=0)
    serve_component(page, pn.Column(pg, Page(main=[Button(label="Other")]), sizing_mode="stretch_width"))
    trigger = page.get_by_role("button", name="Navigate")

    page.evaluate("document.addEventListener('pmui-pending', e => window.unhandled = e.detail)")
    _dispatch_pending(trigger, "Main")
    assert page.evaluate("window.unhandled") == "Main"
    _dispatch_pending(trigger, "main")
    assert page.evaluate("window.unhandled") == "Main"
    expect(page.get_by_text("Current")).to_be_hidden()
    expect(page.get_by_text("Other")).to_be_visible()
    expect(page.get_by_text("Loading…")).to_be_visible()
    expect(page.locator(".main-pending .MuiCircularProgress-root")).to_have_css("animation-name", "none")
    expect(page.locator(".main-pending .MuiLinearProgress-bar").first).to_have_css("animation-name", "none")
    assert pg.pending is None
    _dispatch_pending(trigger, None)
    expect(page.get_by_text("Current")).to_be_visible()
    expect(page.get_by_text("Loading…")).to_be_hidden()


def test_page_pending_python_takes_over(page):
    """Python can finish a navigation even if the browser never sends a reset."""
    pg = Page(main=[Button(label="Current")])
    serve_component(page, pg)
    current = page.get_by_text("Current")
    expect(current).to_be_visible()
    _dispatch_pending(current, "main")
    expect(current).to_be_hidden()
    pg.pending = "main"
    pg.pending = None
    expect(current).to_be_visible()


def test_page_pending_local_scope_takes_precedence(page):
    """A new click can hide the section before the server acknowledges the previous load."""
    pg = Page(main_sidebar=[Button(label="Tables")], main=[Button(label="Orders")], pending="main")
    serve_component(page, pg)
    tables = page.get_by_text("Tables")
    expect(tables).to_be_visible()
    expect(page.get_by_text("Orders")).to_be_hidden()
    region = page.locator(".main-scroll")
    _dispatch_pending(region, "section")
    expect(tables).to_be_hidden()
    _dispatch_pending(region, None)
    expect(tables).to_be_visible()
    expect(page.get_by_text("Orders")).to_be_hidden()
    pg.pending = None
    expect(page.get_by_text("Orders")).to_be_visible()


def test_page_linear_progress_hidden_when_idle(page):
    """Test that linear progress bar is hidden (opacity: 0) when not busy."""
    pg = Page(
        busy_indicator='linear',
        main=[pn.pane.Markdown("# Content")]
    )

    serve_component(page, pg)

    # Wait for page to load
    page.wait_for_timeout(500)

    # Find the LinearProgress component
    progress = page.locator(".MuiLinearProgress-root")

    # Progress should exist in the DOM
    expect(progress).to_be_attached()

    # Progress should be hidden (opacity: 0) when idle
    expect(progress).to_have_css("opacity", "0")


def test_page_linear_progress_visible_when_busy(page):
    """Navigation progress replaces the header indicator while the session stays busy."""
    pg = Page(busy_indicator="linear")
    serve_component(page, pg)
    progress = page.locator(".header .MuiLinearProgress-root")
    expect(progress).to_have_css("opacity", "0")

    state._add_busy_event("test")
    try:
        expect(progress).to_have_css("opacity", "1")
        pg.pending = "main"
        expect(page.get_by_role("progressbar", name="Loading content")).to_be_visible()
        expect(progress).to_have_css("opacity", "0")
        assert pg.busy
        pg.pending = None
        expect(progress).to_have_css("opacity", "1")
    finally:
        state._remove_busy_event("test")


def test_page_served_uses_fixed_header(page):
    pg = Page(main=[pn.pane.Markdown("# Main")])

    serve_component(page, pg)

    expect(page.locator(".MuiAppBar-root")).to_have_css("position", "fixed")


def test_page_inline_contains_header_and_drawers(page):
    pg = Page(
        title="Inline",
        main=[pn.pane.Markdown("# Main")],
        sidebar=[pn.pane.Markdown("# Sidebar")],
        contextbar=[pn.pane.Markdown("# Context")],
    )
    layout = pn.Column(pn.pane.Markdown("Above", height=100), pg, sizing_mode="stretch_width")

    serve_component(page, layout)

    header = page.locator(".MuiAppBar-root")
    expect(header).to_have_css("position", "absolute")
    # The header sits below the preceding output instead of at the viewport top
    assert header.bounding_box()["y"] >= 100

    page.locator('[aria-label="Open contextbar"]').click()
    contextbar = page.locator(".MuiDrawer-paper.contextbar")
    expect(contextbar).to_be_visible()
    expect(contextbar).to_have_css("position", "absolute")
    expect(page.locator(".MuiBackdrop-root")).to_have_css("position", "absolute")


@pytest.mark.parametrize('area', ['sidebar', 'contextbar'])
@pytest.mark.parametrize('variant', ['persistent', 'temporary'])
def test_page_sx_styles_drawers(page, area, variant):
    pg = Page(
        main=[pn.pane.Markdown("# Main")],
        sx={f"& .{area}": {"backgroundColor": "rgb(255, 0, 0)"}},
        **{area: [pn.pane.Markdown("Drawer content")], f"{area}_variant": variant, f"{area}_open": True},
    )

    serve_component(page, pg)

    drawer = page.locator(f".MuiDrawer-paper.{area}")
    expect(drawer).to_contain_text("Drawer content")
    expect(drawer).to_have_css("background-color", "rgb(255, 0, 0)")


def test_page_inline_open_temporary_sidebar_stays_in_page(page):
    pg = Page(
        main=[pn.pane.Markdown("# Main")],
        sidebar=[pn.pane.Markdown("Sidebar content")],
        sidebar_variant="temporary",
        sidebar_open=True,
    )
    below = pn.pane.Markdown("Below", height=2000)
    layout = pn.Column(pg, below, sizing_mode="stretch_width")

    serve_component(page, layout)

    sidebar = page.locator(".MuiDrawer-paper.sidebar")
    expect(sidebar).to_contain_text("Sidebar content")
    # Portaled to <body> the drawer escapes the page and its shadow root styles
    assert not page.evaluate("() => [...document.body.children].some(el => el.classList.contains('MuiModal-root'))")
    expect(sidebar).to_have_css("position", "absolute")


def test_page_inline_temporary_sidebar_does_not_trap_document_focus(page):
    pg = Page(
        main=[pn.pane.Markdown("# Main")],
        sidebar=[pn.pane.Markdown("Sidebar content")],
        sidebar_variant="temporary",
        sidebar_open=True,
    )
    text = pn.widgets.TextInput(placeholder="Outside")
    layout = pn.Column(pg, pn.pane.Markdown("Spacer", height=2000), text, sizing_mode="stretch_width")

    serve_component(page, layout)

    expect(page.locator(".MuiDrawer-paper.sidebar")).to_contain_text("Sidebar content")
    page.wait_for_timeout(200)
    assert page.evaluate("() => window.scrollY") == 0

    page.locator("input").last.click()
    page.wait_for_timeout(200)
    active = page.evaluate("""() => {
        let el = document.activeElement
        while (el?.shadowRoot?.activeElement) { el = el.shadowRoot.activeElement }
        return el.tagName
    }""")
    assert active == "INPUT"


def test_page_inline_theme_toggle_scoped(page):
    button = Button(label="Click")
    pg = Page(main=[button])

    serve_component(page, pn.Column(pg))

    try:
        page.locator('[aria-label="Toggle theme"]').click()
        wait_until(lambda: pg.dark_theme and button.dark_theme, page)
        expect(page.locator(".mui-dark .MuiButton-root")).to_have_count(1)
        assert page.evaluate("() => document.head.querySelector('#page-style')") is None
    finally:
        pn.config.theme = "default"


def test_page_served_links_title_and_logo_to_site_url(page):
    serve_component(page, Page(title="Atlas", logo=LOGO))

    expect(page.locator('a[href="/"] .title')).to_have_text("Atlas")
    expect(page.locator('a[href="/"] img.logo')).to_have_count(1)


def test_page_empty_site_url_renders_title_and_logo_without_link(page):
    serve_component(page, Page(title="Atlas", logo=LOGO, site_url=""))

    expect(page.locator(".title")).to_have_text("Atlas")
    expect(page.locator("img.logo")).to_have_count(1)
    expect(page.locator(".MuiAppBar-root a")).to_have_count(0)


def test_page_empty_site_url_renders_site_and_title_without_link(page):
    serve_component(page, Page(title="Atlas", site="Site", logo=LOGO, site_url=""))

    expect(page.locator(".site")).to_have_text("Site")
    expect(page.locator(".title")).to_have_text("Atlas")
    expect(page.locator(".MuiAppBar-root a")).to_have_count(0)


@pytest.mark.parametrize("sidebar_variant", ["auto", "persistent"])
def test_page_sidebar_empty_and_closed_does_not_offset_main(page, sidebar_variant):
    pg = Page(main=[pn.pane.Markdown("# Main")], sidebar_open=False, sidebar_variant=sidebar_variant)

    serve_component(page, pg)

    main = page.locator("main.main")
    expect(main).to_have_css("margin-left", "0px")
    assert main.bounding_box()["x"] == 0

    pg.sidebar = [pn.pane.Markdown("# Sidebar")]
    expect(main).to_have_css("margin-left", "-320px")
    pg.sidebar = []
    expect(main).to_have_css("margin-left", "0px")
    expect(page.locator('[aria-label="Open drawer"]')).to_have_count(0)


def test_page_sidebar_change_keeps_main_mounted(page):
    pg = Page(main=[Button(label="Main")])

    serve_component(page, pg)

    button = page.get_by_role("button", name="Main")
    expect(button).to_be_visible()
    button.evaluate("el => { el.dataset.marker = 'kept' }")

    pg.sidebar = [pn.pane.Markdown("Sidebar")]
    expect(page.locator(".sidebar")).to_contain_text("Sidebar")
    pg.contextbar = [pn.pane.Markdown("Context")]
    pg.contextbar_open = True
    expect(page.locator(".contextbar")).to_contain_text("Context")
    pg.sidebar = []
    pg.contextbar = []
    expect(page.locator(".sidebar")).to_have_count(0)

    expect(button).to_have_attribute("data-marker", "kept")


PRIMARY = "rgb(25, 118, 210)"

NAV_ITEMS = [{"label": "Home", "icon": "home"}, {"label": "Settings", "icon": "settings"}]


def test_page_rail_docked_on_wide_screens(page):
    from panel_material_ui.widgets import MenuList
    pg = Page(main=[pn.pane.Markdown("# Main")], rail=[MenuList(items=NAV_ITEMS, collapsed=True)])

    serve_component(page, pg)

    rail = page.locator("nav.rail")
    expect(rail).to_be_visible()
    expect(rail).to_have_css("width", "80px")
    expect(page.locator("main.main")).to_have_css("margin-left", "0px")
    assert page.locator("main.main").bounding_box()["x"] == 80
    # The rail ends with its collapse button and the header has no rail button
    # while it is open; without a sidebar there is no drawer button either.
    collapse = rail.get_by_role("button", name="Collapse navigation")
    expect(collapse).to_have_attribute("aria-expanded", "true")
    expect(collapse).to_have_attribute("aria-controls", rail.get_attribute("id"))
    expect(page.locator('[aria-label="Show navigation"]')).to_have_count(0)
    expect(page.locator('[aria-label="Open drawer"]')).to_have_count(0)
    expect(page.locator('[aria-label="Close drawer"]')).to_have_count(0)

    pg.rail_width = 96
    expect(rail).to_have_css("width", "96px")


def test_page_rail_next_to_sidebar(page):
    from panel_material_ui.widgets import MenuList
    pg = Page(
        main=[pn.pane.Markdown("# Main")],
        rail=[MenuList(items=NAV_ITEMS, collapsed=True)],
        sidebar=[pn.pane.Markdown("Filters")],
        sidebar_open=False,
    )

    serve_component(page, pg)

    expect(page.locator("nav.rail")).to_be_visible()
    page.locator('[aria-label="Open drawer"]').click()
    sidebar = page.locator(".MuiDrawer-paper.sidebar")
    expect(sidebar).to_contain_text("Filters")
    wait_until(lambda: sidebar.bounding_box()["x"] == 80, page)
    # Rail items stay in the rail rather than also showing in the drawer.
    expect(sidebar).not_to_contain_text("Home")

    # Collapsing the rail leaves the sidebar open and it slides into its place;
    # the header's show button sits left of the drawer button.
    page.locator('[aria-label="Collapse navigation"]').click()
    wait_until(lambda: not pg.rail_open, page)
    wait_until(lambda: sidebar.bounding_box()["x"] == 0, page)
    assert pg.sidebar_open
    show = page.locator('[aria-label="Show navigation"]')
    drawer_button = page.locator('[aria-label="Close drawer"]')
    assert show.bounding_box()["x"] < drawer_button.bounding_box()["x"]
    drawer_button.click()
    wait_until(lambda: not pg.sidebar_open, page)
    assert not pg.rail_open


@pytest.mark.parametrize("dark", [False, True])
def test_page_rail_collapsed_and_shown_with_its_buttons(page, dark):
    from panel_material_ui.widgets import NavigationRail
    pg = Page(
        main=[pn.pane.Markdown("# Main")],
        rail=[NavigationRail(items=NAV_ITEMS, active=0)],
        dark_theme=dark,
        theme_toggle=False,
    )

    serve_component(page, pg)

    rail = page.locator("nav.rail")
    main = page.locator("main.main")
    expect(rail).to_have_css("width", "80px")
    expect(page.locator(f".mui-{'dark' if dark else 'light'}").first).to_be_visible()

    # The collapse button is the rail's last item, below Settings.
    collapse = rail.get_by_role("button", name="Collapse navigation")
    settings = rail.get_by_role("button", name="Settings")
    assert collapse.bounding_box()["y"] > settings.bounding_box()["y"]
    collapse.hover()
    expect(page.get_by_role("tooltip")).to_have_text(re.compile(r"^Collapse navigation \((Ctrl\+|\u2318)\\\)$"))

    collapse.click()
    wait_until(lambda: not pg.rail_open, page)
    # The page gets the rail's width back, and the rail can't be tabbed into.
    wait_until(lambda: main.bounding_box()["x"] == 0, page)
    expect(rail).to_have_css("width", "0px")
    expect(rail).to_have_css("visibility", "hidden")
    expect(rail).to_have_attribute("aria-hidden", "true")
    show = page.locator('[aria-label="Show navigation"]')
    expect(show).to_have_attribute("aria-expanded", "false")
    expect(show).to_have_attribute("aria-controls", rail.get_attribute("id"))
    expect(show).to_be_focused()
    assert show.bounding_box()["x"] < 40

    show.click()
    wait_until(lambda: pg.rail_open, page)
    wait_until(lambda: main.bounding_box()["x"] == 80, page)
    expect(rail).to_have_css("visibility", "visible")
    expect(show).to_have_count(0)
    expect(collapse).to_be_focused()
    expect(settings).to_be_visible()
    # Shrinking to nothing scrolls the rail sideways to keep the focused item in
    # view; reopened, its items sit flush with the page edge again.
    first_item = rail.locator(".pmui-rail-item").first
    wait_until(lambda: first_item.bounding_box()["x"] == 0, page)


@pytest.mark.parametrize("modifier", ["Control", "Meta"])
def test_page_rail_toggled_with_the_keyboard_shortcut(page, modifier):
    from panel_material_ui.widgets import NavigationRail
    pg = Page(main=[pn.pane.Markdown("# Main")], rail=[NavigationRail(items=NAV_ITEMS)])

    serve_component(page, pg)

    expect(page.locator("nav.rail")).to_have_css("width", "80px")
    # Shift (or Alt) with the shortcut is left alone; the real toggle after it
    # orders the check.
    page.keyboard.press(f"{modifier}+Shift+Backslash")
    page.keyboard.press(f"{modifier}+Backslash")
    wait_until(lambda: not pg.rail_open, page)
    expect(page.locator("nav.rail")).to_have_css("width", "0px")
    page.keyboard.press(f"{modifier}+Backslash")
    wait_until(lambda: pg.rail_open, page)
    expect(page.locator("nav.rail")).to_have_css("width", "80px")


def test_page_rail_shortcut_held_down_toggles_once(page):
    from panel_material_ui.widgets import NavigationRail
    pg = Page(main=[pn.pane.Markdown("# Main")], rail=[NavigationRail(items=NAV_ITEMS)])

    serve_component(page, pg)

    expect(page.locator("nav.rail")).to_have_css("width", "80px")
    page.keyboard.down("Control")
    page.keyboard.down("Backslash")
    page.keyboard.down("Backslash")
    page.keyboard.up("Backslash")
    page.keyboard.up("Control")
    wait_until(lambda: not pg.rail_open, page)
    page.wait_for_timeout(300)
    assert not pg.rail_open


def test_page_inline_rail_shortcut_only_toggles_the_focused_page(page):
    from panel_material_ui.widgets import NavigationRail
    first = Page(main=[pn.pane.Markdown("# First")], rail=[NavigationRail(items=NAV_ITEMS)], height=300)
    second = Page(main=[pn.pane.Markdown("# Second")], rail=[NavigationRail(items=NAV_ITEMS)], height=300)
    text = pn.widgets.TextInput(placeholder="Outside")
    layout = pn.Column(text, first, second, sizing_mode="stretch_width")

    serve_component(page, layout)

    rails = page.locator("nav.rail")
    expect(rails).to_have_count(2)
    expect(rails.nth(0)).to_have_css("width", "80px")
    expect(rails.nth(1)).to_have_css("width", "80px")

    # Focus outside both pages: the shortcut belongs to the document.
    page.get_by_placeholder("Outside").focus()
    page.keyboard.press("Control+Backslash")

    rails.nth(0).get_by_role("button", name="Home").focus()
    page.keyboard.press("Control+Backslash")
    wait_until(lambda: not first.rail_open, page)
    expect(rails.nth(0)).to_have_css("width", "0px")
    assert second.rail_open
    expect(rails.nth(1)).to_have_css("width", "80px")

    # Focus moved to the first page's show button, so it reopens that rail.
    page.keyboard.press("Control+Backslash")
    wait_until(lambda: first.rail_open, page)
    assert second.rail_open


def test_page_rail_shortcut_handled_inside_the_page_is_left_alone(page):
    from panel_material_ui.widgets import NavigationRail
    text = pn.widgets.TextInput(placeholder="Editor")
    pg = Page(main=[text], rail=[NavigationRail(items=NAV_ITEMS)])

    serve_component(page, pg)

    expect(page.locator("nav.rail")).to_have_css("width", "80px")
    page.evaluate("""() => {
        const prevent = (e) => { if (e.code === "Backslash" && e.composedPath()[0].tagName === "INPUT") { e.preventDefault() } }
        window.addEventListener("keydown", prevent, {capture: true})
    }""")
    page.get_by_placeholder("Editor").focus()
    page.keyboard.press("Control+Backslash")
    page.get_by_role("button", name="Home").focus()
    page.keyboard.press("Control+Backslash")
    wait_until(lambda: not pg.rail_open, page)


def test_page_rail_without_collapse_button(page):
    from panel_material_ui.widgets import NavigationRail
    pg = Page(main=[pn.pane.Markdown("# Main")], rail=[NavigationRail(items=NAV_ITEMS)], rail_collapse_button=False)

    serve_component(page, pg)

    expect(page.locator("nav.rail")).to_have_css("width", "80px")
    expect(page.locator('[aria-label="Collapse navigation"]')).to_have_count(0)

    pg.rail_open = False
    expect(page.locator("nav.rail")).to_have_css("width", "0px")
    page.locator('[aria-label="Show navigation"]').click()
    wait_until(lambda: pg.rail_open, page)

    pg.rail_collapse_button = True
    expect(page.locator('[aria-label="Collapse navigation"]')).to_be_visible()


def test_page_rail_open_set_from_python(page):
    from panel_material_ui.widgets import NavigationRail
    pg = Page(main=[pn.pane.Markdown("# Main")], rail=[NavigationRail(items=NAV_ITEMS)], rail_open=False)

    serve_component(page, pg)

    expect(page.locator("nav.rail")).to_have_css("width", "0px")
    expect(page.locator('[aria-label="Show navigation"]')).to_be_visible()

    pg.rail_open = True
    expect(page.locator("nav.rail")).to_have_css("width", "80px")
    expect(page.locator('[aria-label="Show navigation"]')).to_have_count(0)


@pytest.mark.parametrize("dark", [False, True])
def test_page_collapsed_rail_still_in_drawer_on_narrow_screens(page, dark):
    from panel_material_ui.widgets import NavigationRail
    page.set_viewport_size({"width": 500, "height": 700})
    pg = Page(
        main=[pn.pane.Markdown("# Main")],
        rail=[NavigationRail(items=NAV_ITEMS)],
        rail_open=False,
        sidebar_open=False,
        dark_theme=dark,
    )

    serve_component(page, pg)

    expect(page.locator('[aria-label="Show navigation"]')).to_have_count(0)
    # The shortcut does nothing while the rail lives in the drawer.
    page.keyboard.press("Control+Backslash")
    page.locator('[aria-label="Open drawer"]').click()
    drawer = page.locator(".MuiDrawer-paper.sidebar")
    expect(drawer).to_contain_text("Settings")
    expect(drawer.locator('[aria-label="Collapse navigation"]')).to_have_count(0)
    wait_until(lambda: pg.sidebar_open, page)
    assert not pg.rail_open

    page.set_viewport_size({"width": 1000, "height": 700})
    expect(page.locator("nav.rail")).to_have_css("width", "0px")
    expect(page.locator('[aria-label="Show navigation"]')).to_be_visible()


def test_page_rail_moves_into_drawer_on_narrow_screens(page):
    from panel_material_ui.widgets import MenuList
    page.set_viewport_size({"width": 500, "height": 700})
    pg = Page(
        main=[pn.pane.Markdown("# Main")],
        rail=[MenuList(items=NAV_ITEMS)],
        sidebar=[pn.pane.Markdown("Filters")],
        sidebar_open=False,
    )

    serve_component(page, pg)

    expect(page.locator("nav.rail")).to_have_count(0)
    page.locator('[aria-label="Open drawer"]').click()
    sidebar = page.locator(".MuiDrawer-paper.sidebar")
    expect(sidebar).to_contain_text("Home")
    expect(sidebar).to_contain_text("Filters")
    home = sidebar.get_by_text("Home", exact=True)
    assert home.bounding_box()["y"] < sidebar.get_by_text("Filters").bounding_box()["y"]

    page.set_viewport_size({"width": 1000, "height": 700})
    expect(page.locator("nav.rail")).to_contain_text("Home")


def test_page_rail_only_toggle_on_narrow_screens(page):
    from panel_material_ui.widgets import MenuList
    page.set_viewport_size({"width": 500, "height": 700})
    pg = Page(main=[pn.pane.Markdown("# Main")], rail=[MenuList(items=NAV_ITEMS)], sidebar_open=False)

    serve_component(page, pg)

    page.locator('[aria-label="Open drawer"]').click()
    expect(page.locator(".MuiDrawer-paper.sidebar")).to_contain_text("Settings")
    wait_until(lambda: pg.sidebar_open, page)


@pytest.mark.parametrize("dark", [False, True])
def test_page_header_color_paper(page, dark):
    pg = Page(
        title="App",
        header=[Button(label="Action", variant="contained")],
        header_color="paper",
        main=[Button(label="Reference", variant="contained")],
        dark_theme=dark,
    )

    serve_component(page, pg)

    header = page.locator(".MuiAppBar-root.header")
    main_bg = page.locator("main.main").evaluate("el => getComputedStyle(el).backgroundColor")
    expect(header).to_have_css("background-color", main_bg)
    expect(header).to_have_css("box-shadow", "none")
    expect(header).to_have_css("border-bottom-style", "solid")
    expect(page.locator(".header .title")).to_have_css("color", "rgb(255, 255, 255)" if dark else "rgba(0, 0, 0, 0.87)")
    # Header components keep the page palette instead of an inverted one.
    reference = page.get_by_role("button", name="Reference").evaluate("el => getComputedStyle(el).backgroundColor")
    expect(page.get_by_role("button", name="Action")).to_have_css("background-color", reference)


def test_page_header_color_primary_inverts_header_components(page):
    pg = Page(header=[Button(label="Action", variant="contained")], main=[pn.pane.Markdown("# Main")])

    serve_component(page, pg)

    header = page.locator(".MuiAppBar-root.header")
    expect(header).to_have_css("background-color", "rgb(0, 114, 181)")
    button = page.get_by_role("button", name="Action")
    expect(button).to_have_css("background-color", "rgb(255, 255, 255)")

    pg.header_color = "paper"
    expect(header).not_to_have_css("background-color", "rgb(0, 114, 181)")
    expect(button).to_have_css("background-color", PRIMARY)

    pg.header_color = "primary"
    expect(header).to_have_css("background-color", "rgb(0, 114, 181)")
    expect(button).to_have_css("background-color", "rgb(255, 255, 255)")


def test_page_header_color_paper_dialog_keeps_palette(page):
    from panel_material_ui.layout import Dialog
    dialog = Dialog(pn.pane.Markdown("Dialog body"), title="Dialog", open=True)
    pg = Page(header=[dialog], header_color="paper", main=[pn.pane.Markdown("# Main")])

    serve_component(page, pg)

    paper = page.locator(".MuiDialog-paper")
    expect(paper).to_be_visible()
    expect(paper).to_have_css("background-color", "rgb(255, 255, 255)")


def test_page_sidebar_starts_closed_on_phones(page):
    page.set_viewport_size({"width": 390, "height": 844})
    pg = Page(main=[pn.pane.Markdown("# Main")], sidebar=[pn.pane.Markdown("Filters")])

    serve_component(page, pg)

    expect(page.locator('[aria-label="Open drawer"]')).to_be_visible()
    wait_until(lambda: not pg.sidebar_open, page)
    expect(page.locator(".MuiDrawer-paper.sidebar")).not_to_be_visible()

    page.locator('[aria-label="Open drawer"]').click()
    expect(page.locator(".MuiDrawer-paper.sidebar")).to_contain_text("Filters")
    wait_until(lambda: pg.sidebar_open, page)


@pytest.mark.parametrize("variant", ["auto", "temporary"])
def test_page_sidebar_open_state_kept_off_phones(page, variant):
    page.set_viewport_size({"width": 1200, "height": 800})
    pg = Page(main=[pn.pane.Markdown("# Main")], sidebar=[pn.pane.Markdown("Filters")], sidebar_variant=variant)

    serve_component(page, pg)

    expect(page.locator(".MuiDrawer-paper.sidebar")).to_contain_text("Filters")
    assert pg.sidebar_open


@pytest.mark.parametrize('flex_wrap', ['wrap', 'nowrap'])
def test_page_nested_column_flexbox_stacks_vertically(page, flex_wrap):
    pg = Page(
        main=[
            FlexBox(
                FlexBox("# Row1", flex_direction="column"),
                FlexBox("# Row2", "# Row3", flex_direction="column"),
                flex_direction="column",
                flex_wrap=flex_wrap,
                css_classes=["outer"],
            )
        ],
        title="Page",
    )
    serve_component(page, pg)

    outer = page.locator(".outer .MuiBox-root").first
    expect(outer).to_have_css("flex-direction", "column")

    rows = [page.locator("h1", has_text=f"Row{i}") for i in (1, 2, 3)]
    for row in rows:
        expect(row).to_be_visible()
    row1, row2, row3 = (row.bounding_box() for row in rows)
    assert row1['x'] == row2['x'] == row3['x']
    assert row1['y'] + row1['height'] <= row2['y'] < row3['y']
    # Nested columns keep their content height instead of splitting main's height
    assert row2['y'] - row1['y'] < 2 * row1['height']


def test_page_title_updates_document_title_live(page):
    rename = Button(label="Rename")
    clear = Button(label="Clear")
    pg = Page(title="Initial Title", main=[rename, clear])
    rename.on_click(lambda _: setattr(pg, "title", "Updated Title"))
    clear.on_click(lambda _: setattr(pg, "title", ""))

    serve_component(page, pg)

    expect(page).to_have_title("Initial Title")

    page.get_by_role("button", name="Rename").click()
    expect(page).to_have_title("Updated Title")

    page.get_by_role("button", name="Clear").click()
    wait_until(lambda: pg.title == "", page)
    expect(page).to_have_title("Updated Title")


def test_page_inline_title_does_not_overwrite_document_title(page):
    rename = Button(label="Rename inline")
    pg = Page(title="Inline A", main=[rename], height=200)
    rename.on_click(lambda _: setattr(pg, "title", "Inline B"))

    serve_component(page, pn.Column(pg, sizing_mode="stretch_width"))

    initial = page.title()
    page.get_by_role("button", name="Rename inline").click()
    wait_until(lambda: pg.title == "Inline B", page)
    assert page.title() == initial


def test_page_favicon_and_apple_touch_icon_update_live(page):
    icon_a = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16'%3E%3Crect fill='red' width='16' height='16'/%3E%3C/svg%3E"
    icon_b = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16'%3E%3Crect fill='blue' width='16' height='16'/%3E%3C/svg%3E"
    touch_a = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='180' height='180'%3E%3Crect fill='green' width='180' height='180'/%3E%3C/svg%3E"
    touch_b = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='180' height='180'%3E%3Crect fill='orange' width='180' height='180'/%3E%3C/svg%3E"

    swap = Button(label="Swap icons")
    clear = Button(label="Clear icons")
    restore = Button(label="Restore favicon")
    pg = Page(favicon=icon_a, apple_touch_icon=touch_a, main=[swap, clear, restore])

    def _swap(_):
        pg.param.update(favicon=icon_b, apple_touch_icon=touch_b)

    def _clear(_):
        pg.param.update(favicon=None, apple_touch_icon=None)

    def _restore(_):
        pg.favicon = icon_a

    swap.on_click(_swap)
    clear.on_click(_clear)
    restore.on_click(_restore)

    serve_component(page, pg)

    def _href(rel):
        return page.evaluate(f'() => document.head.querySelector(\'link[rel="{rel}"]\')?.getAttribute("href") ?? null')

    assert _href("icon") == icon_a
    assert _href("apple-touch-icon") == touch_a
    # Mark the initial link element so we can verify it is replaced rather than mutated in place.
    page.evaluate('() => { document.head.querySelector(\'link[rel="icon"]\').dataset.initial = "1" }')

    page.get_by_role("button", name="Swap icons").click()
    wait_until(lambda: _href("icon") == icon_b and _href("apple-touch-icon") == touch_b, page)
    assert page.evaluate('() => document.head.querySelector(\'link[rel="icon"]\').dataset.initial ?? null') is None

    page.get_by_role("button", name="Clear icons").click()
    wait_until(lambda: _href("icon") is None and _href("apple-touch-icon") is None, page)

    page.get_by_role("button", name="Restore favicon").click()
    wait_until(lambda: _href("icon") == icon_a, page)


def test_page_leave_confirmation_beforeunload(page):
    enable = Button(label="Enable guard")
    disable = Button(label="Disable guard")
    pg = Page(main=[enable, disable])
    enable.on_click(lambda _: setattr(pg, "leave_confirmation", True))
    disable.on_click(lambda _: setattr(pg, "leave_confirmation", False))

    serve_component(page, pg)

    def _beforeunload_prevented():
        return page.evaluate("""() => {
            const ev = new Event("beforeunload", {cancelable: true})
            window.dispatchEvent(ev)
            return ev.defaultPrevented
        }""")

    assert _beforeunload_prevented() is False

    page.get_by_role("button", name="Enable guard").click()
    wait_until(_beforeunload_prevented, page)

    dialogs = []

    def _on_dialog(dialog):
        dialogs.append(dialog.type)
        dialog.dismiss()

    page.on("dialog", _on_dialog)
    # Reload triggers the real beforeunload dialog once the page has user activation
    # (from clicking the button above); dismissing it aborts the reload.
    try:
        page.reload(timeout=2000)
    except Exception:
        pass
    wait_until(lambda: "beforeunload" in dialogs, page)
    page.remove_listener("dialog", _on_dialog)

    page.get_by_role("button", name="Disable guard").click()
    wait_until(lambda: _beforeunload_prevented() is False, page)


def test_page_breakpoint_updates_on_resize(page):
    page.set_viewport_size({"width": 1400, "height": 800})
    pg = Page(main=[pn.pane.Markdown("# Responsive")])
    seen = []
    pg.param.watch(lambda event: seen.append(event.new), "breakpoint")

    serve_component(page, pg)

    wait_until(lambda: pg.breakpoint == "lg", page)
    assert seen == ["lg"]

    for width, expected in [(1600, "xl"), (1000, "md"), (700, "sm"), (400, "xs")]:
        page.set_viewport_size({"width": width, "height": 800})
        wait_until(lambda exp=expected: pg.breakpoint == exp, page)

    assert seen == ["lg", "xl", "md", "sm", "xs"]
