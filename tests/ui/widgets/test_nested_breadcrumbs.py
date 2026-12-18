import re
import time

import pytest

pytest.importorskip("playwright")

from panel.tests.util import serve_component, wait_until
from panel_material_ui.layout import Row
from panel_material_ui.widgets import Button
from panel_material_ui.widgets.menus import NestedBreadcrumbs
from playwright.sync_api import expect

pytestmark = pytest.mark.ui


ACTIVE_CLASS = re.compile(r".*\bMuiIcon-colorPrimary\b.*")

def _items_basic():
    # Multiple children under a single root for depth-1 switching.
    # A has two children (A1, A2); B has one child (B1).
    return [{
        "label": "Projects",
        "icon": "folder",
        "items": [
            {
                "label": "A",
                "icon": "category",
                "items": [
                    {"label": "A1", "icon": "grain"},
                    {"label": "A2", "icon": "grain"},
                ],
            },
            {
                "label": "B",
                "icon": "category",
                "items": [
                    {"label": "B1", "icon": "grain"},
                ],
            },
        ],
    }]

def test_nested_breadcrumbs_render_and_truncate(page):
    # Start on A: active=(0,) means root index is 0, child index at depth-1 is 0 (A) via tail.
    widget = NestedBreadcrumbs(items=_items_basic())
    serve_component(page, widget)

    # Renders full path: Projects > A > A1 (icon text appears in DOM)
    crumbs = page.locator(".MuiBreadcrumbs-ol .MuiBreadcrumbs-li")
    expect(crumbs).to_have_count(3)
    expect(crumbs.nth(0)).to_have_text("folderProjects")
    expect(crumbs.nth(1)).to_have_text("categoryA")
    expect(crumbs.nth(2)).to_have_text("grainA1")
    expect(crumbs.nth(0).locator('span.material-icons')).not_to_have_class(ACTIVE_CLASS)

    # Clicking the root (depth=0) should keep explicit selection at (0,)
    crumbs.nth(0).click()
    wait_until(lambda: widget.active == (0,), page)
    # And still render full path via tail
    wait_until(lambda: widget.path == (0, 0, 0), page)
    expect(crumbs).to_have_count(3)
    expect(crumbs.nth(2)).to_have_text("grainA1")
    expect(crumbs.nth(0).locator('span.material-icons')).to_have_class(ACTIVE_CLASS)

    # Clicking the middle segment (depth=1, "A") should expand explicit selection:
    # base = resolvedActive[: 1+1] -> (0, 0)
    crumbs.nth(1).click()
    wait_until(lambda: widget.active == (0, 0), page)
    # Full path now explicitly includes the same leaf via tail (still A1)
    wait_until(lambda: widget.path == (0, 0, 0), page)
    # The UI still shows Projects > A > A1
    expect(crumbs).to_have_count(3)
    expect(crumbs.nth(2)).to_have_text("grainA1")
    expect(crumbs.nth(1).locator('span.material-icons')).to_have_class(ACTIVE_CLASS)

    # Clicking the leaf (depth=2, "A1") grows explicit selection to include the leaf
    crumbs.nth(2).click()
    wait_until(lambda: widget.active == (0, 0, 0), page)
    # Path remains resolved to same chain
    expect(crumbs.nth(2)).to_have_text("grainA1")
    expect(crumbs.nth(2).locator('span.material-icons')).to_have_class(ACTIVE_CLASS)


def test_nested_breadcrumbs_menu_select_sibling_with_tail(page):
    widget = NestedBreadcrumbs(items=_items_basic(), active=(0,))
    serve_component(page, widget)

    # Open chevron menu at depth 1 (sibling switch for A/B)
    chevrons = page.locator('button[aria-label="Change selection"]')
    expect(chevrons).to_have_count(2)
    chevrons.nth(0).click()

    menu = page.locator(".MuiMenu-paper")
    expect(menu.nth(0)).to_be_visible()
    items = menu.nth(0).locator(".MuiMenuItem-root")
    expect(items).to_have_count(2)
    expect(items.nth(0)).to_contain_text("A")
    expect(items.nth(1)).to_contain_text("B")

    # Select "B" (idx=1) at depth=1 → active becomes (0, 1)
    # Rendered path auto-descends to B1 → path == (0, 1, 0)
    items.nth(1).click()
    wait_until(lambda: widget.active == (0, 1), page)
    wait_until(lambda: widget.path == (0, 1, 0), page)

    # Breadcrumbs now show Projects > B > B1
    crumbs = page.locator(".MuiBreadcrumbs-ol .MuiBreadcrumbs-li")
    expect(crumbs).to_have_count(3)
    expect(crumbs.nth(0)).to_have_text("folderProjects")
    expect(crumbs.nth(1)).to_have_text("categoryB")
    expect(crumbs.nth(2)).to_have_text("grainB1")


def test_nested_breadcrumbs_menu_non_selectable_item(page):
    items = [{
        "label": "Root",
        "items": [
            {"label": "Alpha"},
            {"label": "Beta", "selectable": False},   # not selectable
            {"label": "Gamma"},
        ],
    }]
    # start with explicit root only; rendered path will descend to first child (Alpha)
    widget = NestedBreadcrumbs(items=items, active=(0,))
    serve_component(page, widget)

    # Open chevron at depth 1
    page.locator('button[aria-label="Change selection"]').click()
    menu = page.locator(".MuiMenu-paper")
    expect(menu).to_be_visible()

    menu_items = menu.locator(".MuiMenuItem-root")
    expect(menu_items).to_have_count(3)
    expect(menu_items.nth(1)).to_contain_text("Beta")
    expect(menu_items.nth(1)).to_have_attribute("aria-disabled", "true")

    # Clicking disabled does nothing
    menu_items.nth(1).click(force=True)
    wait_until(lambda: widget.active == (0,), page)

    # Clicking Gamma updates active to (0, 2); rendered path ends at Gamma (no children)
    menu_items.nth(2).click()
    wait_until(lambda: widget.active == (0, 2), page)
    # No children → path equals explicit
    wait_until(lambda: widget.path == (0, 2), page)

    crumbs = page.locator(".MuiBreadcrumbs-ol .MuiBreadcrumbs-li")
    expect(crumbs).to_have_count(2)
    expect(crumbs.nth(0)).to_have_text("Root")
    expect(crumbs.nth(1)).to_have_text("Gamma")


def test_nested_breadcrumbs_menu_selected_marker(page):
    widget = NestedBreadcrumbs(items=_items_basic(), active=(0,))
    serve_component(page, widget)

    # At depth 1, A is currently selected (active[1] is implicit 0 via tail)
    page.locator('button[aria-label="Change selection"]').nth(0).click()
    menu = page.locator(".MuiMenu-paper")
    expect(menu.nth(0)).to_be_visible()

    # The first menu item (A) should be marked selected by MUI
    first_item = menu.locator(".MuiMenuItem-root").nth(0)
    expect(first_item).to_have_class(re.compile(r".*\bMui-selected\b.*"))


def test_nested_breadcrumbs_no_auto_descend_placeholder_flow(page):
    """
    With auto_descend=False:
    - Initial render shows: Projects > Select…
      (no implicit descent to A / A1)
    - Clicking the placeholder chevron opens a menu with A and B.
    - Selecting A sets active to (0, 0) and still shows a placeholder for A's children.
    - Selecting A2 sets active to (0, 0, 1) with no further placeholder (leaf).
    """
    widget = NestedBreadcrumbs(items=_items_basic(), active=(0,), auto_descend=False)
    serve_component(page, widget)

    crumbs = page.locator(".MuiBreadcrumbs-ol .MuiBreadcrumbs-li")
    # Only root + placeholder
    expect(crumbs).to_have_count(2)
    expect(crumbs.nth(0)).to_have_text("folderProjects")
    expect(crumbs.nth(1)).to_contain_text("Select…")

    # Placeholder chevron (depth == chain.length) opens children of root (A, B)
    placeholder_chevron = page.locator('button[aria-label="Choose item"]')
    expect(placeholder_chevron).to_have_count(1)
    placeholder_chevron.click()

    menu = page.locator(".MuiMenu-paper")
    expect(menu).to_be_visible()
    menu_items = menu.locator(".MuiMenuItem-root")
    expect(menu_items).to_have_count(2)
    expect(menu_items.nth(0)).to_contain_text("A")
    expect(menu_items.nth(1)).to_contain_text("B")

    # Select "A" (idx=0) -> active becomes (0, 0); still no auto tail
    menu_items.nth(0).click()
    wait_until(lambda: widget.active == (0, 0), page)
    # With no auto-descend, path equals explicit
    wait_until(lambda: widget.path == (0, 0), page)

    # Now we should see: Projects > A > Select…
    expect(crumbs).to_have_count(3)
    expect(crumbs.nth(0)).to_have_text("folderProjects")
    expect(crumbs.nth(1)).to_have_text("categoryA")
    expect(crumbs.nth(2)).to_contain_text("Select…")

    # Open placeholder again (children of A: A1, A2)
    page.locator('button[aria-label="Choose item"]').click()
    expect(menu).to_be_visible()
    menu_items = menu.locator(".MuiMenuItem-root")
    expect(menu_items).to_have_count(2)
    expect(menu_items.nth(0)).to_contain_text("A1")
    expect(menu_items.nth(1)).to_contain_text("A2")

    # Choose A2 -> active becomes (0, 0, 1); leaf, so no placeholder
    time.sleep(0.1)
    menu_items.nth(1).click(force=True)
    wait_until(lambda: widget.active == (0, 0, 1), page)
    wait_until(lambda: widget.path == (0, 0, 1), page)

    # Breadcrumbs now: Projects > A > A2
    expect(crumbs).to_have_count(3)
    expect(crumbs.nth(2)).to_have_text("grainA2")


def test_nested_breadcrumbs_no_auto_descend_truncate(page):
    """
    With auto_descend=False:
    - Clicking a segment truncates the explicit active to that depth only.
    - No first-child tail is appended; path == active.
    - Placeholder shows up when the last explicit node has children.
    """
    widget = NestedBreadcrumbs(items=_items_basic(), active=(0, 0, 1), auto_descend=False)
    serve_component(page, widget)

    crumbs = page.locator(".MuiBreadcrumbs-ol .MuiBreadcrumbs-li")
    # We explicitly start at Projects > A > A2
    expect(crumbs).to_have_count(3)
    expect(crumbs.nth(0)).to_have_text("folderProjects")
    expect(crumbs.nth(1)).to_have_text("categoryA")
    expect(crumbs.nth(2)).to_have_text("grainA2")

    # Click middle segment "A" (depth=1) -> active becomes (0, 0) and no tail
    crumbs.nth(1).click()
    wait_until(lambda: widget.active == (0, 0), page)
    wait_until(lambda: widget.path == (0, 0), page)

    # Since A has children and auto_descend=False, we now see a placeholder
    expect(crumbs).to_have_count(3)
    expect(crumbs.nth(2)).to_contain_text("Select…")

    # Click root "Projects" (depth=0) -> active becomes (0,)
    crumbs.nth(0).click()
    wait_until(lambda: widget.active == (0,), page)
    wait_until(lambda: widget.path == (0,), page)

    # Root has children; placeholder is at depth 1
    expect(crumbs).to_have_count(2)
    expect(crumbs.nth(1)).to_contain_text("Select…")


def test_nested_breadcrumbs_restore_path_from_python(page):
    widget = NestedBreadcrumbs(items=_items_basic(), active=(0,), auto_descend=True)
    serve_component(page, widget)

    # Initially: Projects > A > A1 via tail
    crumbs = page.locator(".MuiBreadcrumbs-ol .MuiBreadcrumbs-li")
    expect(crumbs).to_have_count(3)
    expect(crumbs.nth(1)).to_have_text("categoryA")
    expect(crumbs.nth(2)).to_have_text("grainA1")
    expect(crumbs.nth(0).locator('span.material-icons')).to_have_class(ACTIVE_CLASS)

    # Now restore full path to Projects > B > B1
    widget.path = (0, 1, 0)

    wait_until(lambda: widget.active == (0,), page)
    wait_until(lambda: widget.path == (0, 1, 0), page)

    expect(crumbs.nth(1)).to_have_text("categoryB")
    expect(crumbs.nth(2)).to_have_text("grainB1")


def test_nested_breadcrumbs_restore_non_active_path_from_python(page):
    widget = NestedBreadcrumbs(items=_items_basic(), active=(0, 1, 0), auto_descend=True)
    serve_component(page, widget)

    # Initially: Projects > A > A1 via tail
    crumbs = page.locator(".MuiBreadcrumbs-ol .MuiBreadcrumbs-li")
    expect(crumbs).to_have_count(3)
    expect(crumbs.nth(1)).to_have_text("categoryB")
    expect(crumbs.nth(2)).to_have_text("grainB1")
    expect(crumbs.nth(2).locator('span.material-icons')).to_have_class(ACTIVE_CLASS)

    # Now restore full path to Projects > B > B1
    widget.path = (0, 0, 0)

    wait_until(lambda: widget.active == (0,), page)
    wait_until(lambda: widget.path == (0, 0, 0), page)

    expect(crumbs.nth(1)).to_have_text("categoryA")
    expect(crumbs.nth(2)).to_have_text("grainA1")

def test_nested_breadcrumbs_update_item(page):
    """Test updating a nested breadcrumb item and verifying it renders in the frontend"""
    items = [
        {
            'label': 'Projects',
            'items': [
                {'label': 'Project A'},
                {'label': 'Project B'}
            ]
        }
    ]
    widget = NestedBreadcrumbs(items=items, active=(0,))
    serve_component(page, widget)

    # Verify initial state
    crumbs = page.locator('.MuiBreadcrumbs-ol .MuiBreadcrumbs-li')
    expect(crumbs.nth(0)).to_contain_text('Projects')

    item_to_update = items[0]
    widget.update_item(item_to_update, label='Workspaces', icon='folder')

    assert widget.items[0]['label'] == 'Workspaces'
    expect(crumbs.nth(0)).to_contain_text('Workspaces')
    expect(crumbs.nth(0).locator('.material-icons')).to_have_text('folder')

def test_nested_breadcrumbs_update_item_nested(page):
    """Test updating a nested item in breadcrumbs"""
    items = [
        {
            'label': 'Projects',
            'items': [
                {'label': 'Project A'},
                {'label': 'Project B'}
            ]
        }
    ]
    widget = NestedBreadcrumbs(items=items, active=(0, 0))
    serve_component(page, widget)

    # Verify initial state
    crumbs = page.locator('.MuiBreadcrumbs-ol .MuiBreadcrumbs-li')
    expect(crumbs.nth(1)).to_contain_text('Project A')

    # Update the nested item
    child_to_update = items[0]['items'][0]
    widget.update_item(child_to_update, label='Project Alpha', selectable=False)

    assert widget.items[0]['items'][0]['label'] == 'Project Alpha'
    expect(crumbs.nth(1)).to_contain_text('Project Alpha')


def _nav_items(n_assets=4):
    assets = [
        {"label": f"Dashboard {i}", "href": f"#asset-{i}", "secondary": f"{i} days ago"}
        for i in range(n_assets)
    ]
    return [{
        "label": "App",
        "href": "#home",
        "items": [
            {"label": "Browse", "href": "#browse", "group": "Main", "items": assets},
            {"label": "Reports", "href": "#reports", "group": "Main", "items": [
                {"label": "Quarterly", "href": "#report-0"},
                {"label": "Yearly", "href": "#report-1"},
            ]},
            {"label": "Admin", "href": "#admin", "group": "Settings"},
        ],
    }]


def _segments(page):
    return page.locator(".MuiBreadcrumbs-ol .nb-segment")


def test_nested_breadcrumbs_menu_secondary_groups_and_current(page):
    widget = NestedBreadcrumbs(items=_nav_items(), active=(0, 0, 2))
    serve_component(page, widget)

    segments = _segments(page)
    expect(segments).to_have_count(3)
    expect(segments.nth(2)).to_have_attribute("aria-current", "page")
    expect(segments.nth(0)).not_to_have_attribute("aria-current", "page")

    page.locator('button[aria-label="Change selection"]').last.click()
    menu = page.locator(".MuiMenu-paper")
    rows = menu.locator(".MuiMenuItem-root")
    expect(rows).to_have_count(4)
    expect(rows.nth(1).locator(".nb-secondary")).to_have_text("1 days ago")
    expect(rows.nth(2)).to_have_attribute("aria-current", "page")
    expect(rows.nth(0)).not_to_have_attribute("aria-current", "page")
    page.keyboard.press("Escape")
    expect(menu).to_have_count(0)

    page.locator('button[aria-label="Change selection"]').first.click()
    subheaders = page.locator(".MuiMenu-paper .MuiListSubheader-root")
    expect(subheaders).to_have_count(2)
    expect(subheaders.nth(0)).to_have_text("Main")
    expect(subheaders.nth(1)).to_have_text("Settings")
    expect(page.locator(".MuiMenu-paper .MuiMenuItem-root").nth(0)).to_have_attribute("aria-current", "true")


def test_nested_breadcrumbs_menu_search_threshold(page):
    widget = NestedBreadcrumbs(items=_nav_items(12), active=(0, 0, 0), menu_search_threshold=8)
    serve_component(page, widget)

    # Browse's menu has 3 rows, under the threshold: no search field
    page.locator('button[aria-label="Change selection"]').first.click()
    expect(page.locator(".MuiMenu-paper .MuiMenuItem-root")).to_have_count(3)
    expect(page.locator(".MuiMenu-paper input")).to_have_count(0)
    page.keyboard.press("Escape")

    page.locator('button[aria-label="Change selection"]').last.click()
    search = page.locator('.MuiMenu-paper input[aria-label="Search"]')
    expect(search).to_be_focused()
    page.keyboard.type("board 1")
    rows = page.locator(".MuiMenu-paper .MuiMenuItem-root")
    # Dashboard 1, 10 and 11
    expect(rows).to_have_count(3)
    expect(page.locator(".MuiMenu-paper")).to_contain_text("3 of 12")
    page.keyboard.type("1")
    expect(rows).to_have_count(1)
    page.keyboard.press("Enter")
    wait_until(lambda: widget.active == (0, 0, 11), page)
    expect(_segments(page).nth(2)).to_have_text("Dashboard 11")

    page.locator('button[aria-label="Change selection"]').last.click()
    expect(search).to_be_focused()
    page.keyboard.type("zzz")
    expect(rows).to_have_count(0)
    expect(page.locator(".MuiMenu-paper")).to_contain_text("No matches")


def test_nested_breadcrumbs_menu_search_off_by_default(page):
    widget = NestedBreadcrumbs(items=_nav_items(12), active=(0, 0, 0))
    serve_component(page, widget)

    page.locator('button[aria-label="Change selection"]').last.click()
    expect(page.locator(".MuiMenu-paper .MuiMenuItem-root")).to_have_count(12)
    expect(page.locator(".MuiMenu-paper input")).to_have_count(0)


def test_nested_breadcrumbs_keyboard_roving_focus(page):
    widget = NestedBreadcrumbs(items=_nav_items(), active=(0, 0, 1))
    serve_component(page, widget)

    segments = _segments(page)
    expect(segments).to_have_count(3)
    # One tab stop: the current segment
    expect(page.locator('.MuiBreadcrumbs-root [tabindex="0"]')).to_have_count(1)
    expect(segments.nth(2)).to_have_attribute("tabindex", "0")
    for button in page.locator('button[aria-label="Change selection"]').all():
        expect(button).to_have_attribute("tabindex", "-1")

    segments.nth(2).focus()
    page.keyboard.press("ArrowLeft")
    expect(segments.nth(1)).to_be_focused()
    page.keyboard.press("Home")
    expect(segments.nth(0)).to_be_focused()
    page.keyboard.press("End")
    expect(segments.nth(2)).to_be_focused()
    page.keyboard.press("ArrowLeft")
    expect(segments.nth(1)).to_have_attribute("tabindex", "0")
    expect(segments.nth(2)).to_have_attribute("tabindex", "-1")

    # Enter follows the segment
    page.keyboard.press("Enter")
    wait_until(lambda: widget.active == (0, 0), page)


def test_nested_breadcrumbs_keyboard_menus(page):
    widget = NestedBreadcrumbs(items=_nav_items(), active=(0, 0, 1))
    clicks = []
    widget.on_click(clicks.append)
    serve_component(page, widget)

    segments = _segments(page)
    segments.nth(2).focus()

    # ArrowDown opens the menu with focus on the current row
    page.keyboard.press("ArrowDown")
    rows = page.locator(".MuiMenu-paper .MuiMenuItem-root")
    expect(rows).to_have_count(4)
    expect(rows.nth(1)).to_be_focused()
    page.keyboard.press("ArrowDown")
    expect(rows.nth(2)).to_be_focused()
    page.keyboard.press("End")
    expect(rows.nth(3)).to_be_focused()
    page.keyboard.press("Home")
    expect(rows.nth(0)).to_be_focused()

    # Escape returns focus to the segment
    page.keyboard.press("Escape")
    expect(page.locator(".MuiMenu-paper")).to_have_count(0)
    expect(segments.nth(2)).to_be_focused()

    # ArrowLeft in a menu moves to the neighbouring segment's menu
    page.keyboard.press("ArrowDown")
    expect(rows).to_have_count(4)
    page.keyboard.press("ArrowLeft")
    expect(rows).to_have_count(3)
    expect(rows.nth(0)).to_contain_text("Browse")
    expect(rows.nth(0)).to_be_focused()

    # Type-ahead jumps to the first matching row, Enter selects it
    page.keyboard.press("r")
    expect(rows.nth(1)).to_be_focused()
    page.keyboard.press("Enter")
    wait_until(lambda: widget.active == (0, 1), page)
    expect(page.locator(".MuiMenu-paper")).to_have_count(0)
    expect(segments.nth(1)).to_have_text("Reports")
    expect(segments.nth(1)).to_be_focused()

    # Space opens the menu too, without clicking the focused row on release
    n_clicks = len(clicks)
    page.keyboard.press(" ")
    expect(rows).to_have_count(3)
    expect(rows.nth(1)).to_be_focused()
    page.wait_for_timeout(200)
    assert len(clicks) == n_clicks
    assert widget.active == (0, 1)


def test_nested_breadcrumbs_keyboard_tab_leaves_menu(page):
    widget = NestedBreadcrumbs(items=_nav_items(), active=(0, 0, 1))
    after = Button(label="After")
    serve_component(page, Row(widget, after))

    segments = _segments(page)
    segments.nth(2).focus()
    page.keyboard.press("ArrowDown")
    rows = page.locator(".MuiMenu-paper .MuiMenuItem-root")
    expect(rows.nth(1)).to_be_focused()

    # Tab closes the menu and moves on from the trail, as from the segment
    page.keyboard.press("Tab")
    expect(page.locator(".MuiMenu-paper")).to_have_count(0)
    expect(page.locator("button", has_text="After")).to_be_focused()


def test_nested_breadcrumbs_keyboard_menu_transition_keys(page):
    """Keys pressed while a segment menu is opening must control the open menu (#896)."""
    widget = NestedBreadcrumbs(items=_nav_items(), active=(0, 0, 1))
    serve_component(page, widget)

    segments = _segments(page)
    rows = page.locator(".MuiMenu-paper .MuiMenuItem-root")
    segments.nth(2).focus()
    expect(segments.nth(2)).to_be_focused()

    # 1. Dispatch ArrowLeft in the microtask as soon as the menu mounts (before any timer).
    segments.nth(2).evaluate(
        """(el) => {
            const root = el.getRootNode()
            window.__nbTransitionDispatched = false
            const observer = new MutationObserver(() => {
                const items = root.querySelectorAll('.MuiMenu-paper .MuiMenuItem-root')
                if (items.length === 4) {
                    observer.disconnect()
                    window.__nbTransitionDispatched = true
                    const active = root.activeElement || document.activeElement
                    active.dispatchEvent(
                        new KeyboardEvent('keydown', {key: 'ArrowLeft', bubbles: true, cancelable: true})
                    )
                }
            })
            observer.observe(root, {childList: true, subtree: true})
        }"""
    )
    page.keyboard.press("ArrowDown")
    wait_until(lambda: page.evaluate("() => window.__nbTransitionDispatched"), page)
    expect(rows).to_have_count(3)
    expect(rows.nth(0)).to_contain_text("Browse")
    expect(rows.nth(0)).to_be_focused()

    page.keyboard.press("Escape")
    expect(page.locator(".MuiMenu-paper")).to_have_count(0)
    expect(segments.nth(1)).to_be_focused()

    # 2. Dispatch ArrowDown and ArrowLeft in the same tick while the segment owns focus.
    segments.nth(2).focus()
    expect(segments.nth(2)).to_be_focused()
    segments.nth(2).evaluate(
        """(el) => {
            const root = el.getRootNode()
            el.dispatchEvent(new KeyboardEvent('keydown', {key: 'ArrowDown', bubbles: true, cancelable: true}))
            const active = root.activeElement || document.activeElement
            active.dispatchEvent(
                new KeyboardEvent('keydown', {key: 'ArrowLeft', bubbles: true, cancelable: true})
            )
        }"""
    )
    expect(rows).to_have_count(3)
    expect(rows.nth(0)).to_contain_text("Browse")
    expect(rows.nth(0)).to_be_focused()

    # 3. Switching back with ArrowRight immediately focuses the neighbour's selected row.
    page.keyboard.press("ArrowRight")
    expect(rows).to_have_count(4)
    expect(rows.nth(1)).to_be_focused()

    # 4. ArrowDown followed immediately by Escape in the same tick keeps the menu closed.
    page.keyboard.press("Escape")
    expect(page.locator(".MuiMenu-paper")).to_have_count(0)
    expect(segments.nth(2)).to_be_focused()
    segments.nth(2).evaluate(
        """(el) => {
            const root = el.getRootNode()
            el.dispatchEvent(new KeyboardEvent('keydown', {key: 'ArrowDown', bubbles: true, cancelable: true}))
            const active = root.activeElement || document.activeElement
            active.dispatchEvent(
                new KeyboardEvent('keydown', {key: 'Escape', bubbles: true, cancelable: true})
            )
        }"""
    )
    expect(page.locator(".MuiMenu-paper")).to_have_count(0)
    expect(segments.nth(2)).to_be_focused()

    # 5. ArrowDown followed immediately by End / Home / ArrowUp moves focus once mounted.
    def dispatch_same_tick(keys):
        segments.nth(2).evaluate(
            """(el, keys) => {
                const root = el.getRootNode()
                for (const key of keys) {
                    const active = root.activeElement || document.activeElement
                    active.dispatchEvent(
                        new KeyboardEvent('keydown', {key, bubbles: true, cancelable: true})
                    )
                }
            }""",
            keys,
        )

    dispatch_same_tick(["ArrowDown", "End"])
    expect(rows).to_have_count(4)
    expect(rows.nth(3)).to_be_focused()

    page.keyboard.press("Escape")
    expect(page.locator(".MuiMenu-paper")).to_have_count(0)
    expect(segments.nth(2)).to_be_focused()

    dispatch_same_tick(["ArrowDown", "Home"])
    expect(rows).to_have_count(4)
    expect(rows.nth(0)).to_be_focused()

    page.keyboard.press("Escape")
    expect(page.locator(".MuiMenu-paper")).to_have_count(0)
    expect(segments.nth(2)).to_be_focused()

    dispatch_same_tick(["ArrowDown", "ArrowUp"])
    expect(rows).to_have_count(4)
    expect(rows.nth(0)).to_be_focused()

    page.keyboard.press("Escape")
    expect(page.locator(".MuiMenu-paper")).to_have_count(0)
    expect(segments.nth(2)).to_be_focused()

    # 6. ArrowDown followed immediately by ArrowDown + Enter selects the next row.
    dispatch_same_tick(["ArrowDown", "ArrowDown", "Enter"])
    expect(page.locator(".MuiMenu-paper")).to_have_count(0)
    wait_until(lambda: widget.active == (0, 0, 2), page)
    expect(segments.nth(2)).to_be_focused()


def test_nested_breadcrumbs_intercept_links_plain_click(page):
    widget = NestedBreadcrumbs(items=_nav_items(), active=(0, 0, 1), intercept_links=True)
    serve_component(page, widget)

    url = page.url
    segments = _segments(page)
    expect(segments.nth(1)).to_have_attribute("href", "#browse")
    # The current segment is a link too, so it can be opened in a new tab
    expect(segments.nth(2)).to_have_attribute("href", "#asset-1")
    segments.nth(1).click()
    wait_until(lambda: widget.active == (0, 0), page)
    assert page.url == url

    page.locator('button[aria-label="Change selection"]').last.click()
    rows = page.locator(".MuiMenu-paper .MuiMenuItem-root")
    expect(rows.nth(3)).to_have_attribute("href", "#asset-3")
    rows.nth(3).click()
    wait_until(lambda: widget.active == (0, 0, 3), page)
    assert page.url == url


def test_nested_breadcrumbs_intercept_links_modified_click(page):
    widget = NestedBreadcrumbs(items=_nav_items(), active=(0, 0, 1), intercept_links=True)
    clicks = []
    widget.on_click(clicks.append)
    serve_component(page, widget)

    url = page.url
    with page.context.expect_page() as new_page:
        _segments(page).nth(1).click(modifiers=["ControlOrMeta"])
    expect(new_page.value).to_have_url(re.compile(r"#browse$"))
    assert page.url == url
    page.wait_for_timeout(300)
    assert widget.active == (0, 0, 1)
    assert clicks == []


def test_nested_breadcrumbs_links_followed_by_default(page):
    widget = NestedBreadcrumbs(items=_nav_items(), active=(0, 0, 1))
    serve_component(page, widget)

    segments = _segments(page)
    # Without intercept_links the current segment stays plain text
    expect(segments.nth(2)).not_to_have_attribute("href", re.compile(".*"))
    segments.nth(1).click()
    wait_until(lambda: widget.active == (0, 0), page)
    wait_until(lambda: page.url.endswith("#browse"), page)


def _long_items():
    return [{
        "label": "Workspace",
        "items": [{
            "label": "Department of Long Names",
            "items": [{
                "label": "Quarterly Planning Documents",
                "items": [
                    {"label": "Clean Electricity Transition Overview"},
                    {"label": "Other"},
                ],
            }],
        }],
    }]


def test_nested_breadcrumbs_overflow_wrap_by_default(page):
    widget = NestedBreadcrumbs(items=_long_items(), active=(0, 0, 0, 0), width=300)
    serve_component(page, widget)

    expect(_segments(page)).to_have_count(4)
    expect(page.locator(".MuiBreadcrumbs-root")).to_have_attribute("data-level", "0")
    expect(page.locator('[aria-label="Show path"]')).to_have_count(0)


def test_nested_breadcrumbs_overflow_collapse_shortens_labels(page):
    widget = NestedBreadcrumbs(
        items=_long_items(), active=(0, 0, 0, 0), overflow="collapse",
        max_label_chars=6, width=600,
    )
    serve_component(page, widget)

    root = page.locator(".MuiBreadcrumbs-root")
    expect(root).to_have_attribute("data-level", "1")
    segments = _segments(page)
    expect(segments).to_have_count(4)
    expect(segments.nth(1)).to_have_text("Depart…")
    expect(segments.nth(1)).to_have_attribute("title", "Department of Long Names")
    expect(segments.nth(3)).to_have_text("Clean Electricity Transition Overview")

    # More room restores the full trail
    widget.width = 900
    expect(root).to_have_attribute("data-level", "0")
    expect(segments.nth(1)).to_have_text("Department of Long Names")


def test_nested_breadcrumbs_overflow_collapse_folds_middle(page):
    widget = NestedBreadcrumbs(
        items=_long_items(), active=(0, 0, 0, 0), overflow="collapse", width=600,
    )
    serve_component(page, widget)

    expect(page.locator(".MuiBreadcrumbs-root")).to_have_attribute("data-level", "2")
    fold = page.locator('[aria-label="Show path"]')
    expect(fold).to_have_count(1)
    segments = _segments(page)
    expect(segments).to_have_count(3)
    expect(segments.nth(0)).to_have_text("Workspace")
    expect(segments.nth(2)).to_have_text("Clean Electricity Transition Overview")

    fold.click()
    rows = page.locator(".MuiMenu-paper .MuiMenuItem-root")
    expect(rows).to_have_count(2)
    expect(rows.nth(0)).to_have_text("Department of Long Names")
    expect(rows.nth(1)).to_have_text("Quarterly Planning Documents")
    rows.nth(0).click()
    wait_until(lambda: widget.active == (0, 0), page)


def test_nested_breadcrumbs_overflow_collapse_truncates_last_then_compacts(page):
    widget = NestedBreadcrumbs(
        items=_long_items(), active=(0, 0, 0, 0), overflow="collapse", width=300,
    )
    serve_component(page, widget)

    root = page.locator(".MuiBreadcrumbs-root")
    expect(root).to_have_attribute("data-level", "3")
    last = _segments(page).last
    wait_until(lambda: last.locator(".nb-label").evaluate("el => el.scrollWidth > el.clientWidth"), page)
    expect(last).to_have_attribute("title", "Clean Electricity Transition Overview")

    widget.width = 150
    expect(root).to_have_attribute("data-level", "4")
    expect(root).to_have_attribute("data-compact", "true")
    expect(page.locator('[aria-label="Up to Quarterly Planning Documents"]')).to_have_count(1)
    expect(_segments(page).last).to_have_attribute("title", "Clean Electricity Transition Overview")


def test_nested_breadcrumbs_compact(page):
    widget = NestedBreadcrumbs(items=_nav_items(), active=(0, 0, 1), compact=True)
    serve_component(page, widget)

    root = page.locator(".MuiBreadcrumbs-root")
    expect(root).to_have_attribute("data-compact", "true")
    segments = _segments(page)
    expect(segments).to_have_count(2)
    up = page.locator('[aria-label="Up to Browse"]')
    expect(up).to_have_count(1)
    expect(segments.nth(1)).to_have_attribute("aria-haspopup", "menu")
    expect(page.locator('button[aria-label="Change selection"]')).to_have_count(0)

    # The current segment opens its siblings
    segments.nth(1).click()
    rows = page.locator(".MuiMenu-paper .MuiMenuItem-root")
    expect(rows).to_have_count(4)
    rows.nth(2).click()
    wait_until(lambda: widget.active == (0, 0, 2), page)
    expect(segments.nth(1)).to_contain_text("Dashboard 2")

    # The way up follows the parent
    up.click()
    wait_until(lambda: widget.active == (0, 0), page)

    widget.compact = False
    expect(segments).to_have_count(3)


def test_nested_breadcrumbs_compact_below(page):
    page.set_viewport_size({"width": 500, "height": 600})
    widget = NestedBreadcrumbs(items=_nav_items(), active=(0, 0, 1), compact_below=600)
    serve_component(page, widget)

    root = page.locator(".MuiBreadcrumbs-root")
    expect(root).to_have_attribute("data-compact", "true")
    expect(_segments(page)).to_have_count(2)

    page.set_viewport_size({"width": 900, "height": 600})
    expect(root).not_to_have_attribute("data-compact", "true")
    expect(_segments(page)).to_have_count(3)


def test_nested_breadcrumbs_current_opens_menu(page):
    widget = NestedBreadcrumbs(items=_nav_items(), active=(0, 0, 1), current_opens_menu=True)
    clicks = []
    widget.on_click(clicks.append)
    serve_component(page, widget)

    segments = _segments(page)
    expect(segments).to_have_count(3)
    expect(segments.nth(2)).to_have_attribute("aria-haspopup", "menu")
    # Only the earlier segments keep a separate chevron
    expect(page.locator('button[aria-label="Change selection"]')).to_have_count(1)

    segments.nth(2).click()
    rows = page.locator(".MuiMenu-paper .MuiMenuItem-root")
    expect(rows).to_have_count(4)
    assert clicks == []
    rows.nth(3).click()
    wait_until(lambda: widget.active == (0, 0, 3), page)
    expect(segments.nth(2)).to_contain_text("Dashboard 3")

    # Enter on the focused segment opens the menu from the keyboard
    segments.nth(2).focus()
    page.keyboard.press("Enter")
    expect(rows).to_have_count(4)
    expect(rows.nth(3)).to_be_focused()

    # Earlier segments still navigate
    page.keyboard.press("Escape")
    segments.nth(1).click()
    wait_until(lambda: widget.active == (0, 0), page)


def _deep_items(depth=10):
    node = {"label": f"Level {depth - 1}"}
    for i in range(depth - 2, -1, -1):
        node = {"label": f"Level {i}", "items": [node, {"label": f"Other {i}"}]}
    return [node]


def test_nested_breadcrumbs_tab_stop_when_max_items_hides_current(page):
    widget = NestedBreadcrumbs(items=_deep_items(), active=(0, 0, 0, 0), max_items=3)
    serve_component(page, widget)

    # MUI shows the first and last segments; the current one (Level 3) is hidden
    segments = _segments(page)
    expect(segments).to_have_count(2)
    expect(segments.nth(1)).to_have_text("Level 9")
    expect(page.locator('.MuiBreadcrumbs-root .nb-segment[tabindex="0"]')).to_have_count(1)
    expect(segments.nth(1)).to_have_attribute("tabindex", "0")

    # Arrow keys skip the collapsed segments
    segments.nth(1).focus()
    page.keyboard.press("ArrowLeft")
    expect(segments.nth(0)).to_be_focused()
    page.keyboard.press("ArrowRight")
    expect(segments.nth(1)).to_be_focused()
