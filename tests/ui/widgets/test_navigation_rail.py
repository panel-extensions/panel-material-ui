import pytest

pytest.importorskip('playwright')

import panel as pn
from panel.tests.util import serve_component, wait_until
from panel_material_ui.template import Page
from panel_material_ui.widgets import NavigationRail
from playwright.sync_api import expect

pytestmark = pytest.mark.ui

ITEMS = [
    {"label": "Home", "icon": "home"},
    {"label": "Inbox", "icon": "inbox", "badge": 4},
    {"label": "Reports", "icon": "bar_chart"},
    None,
    {"label": "Settings", "icon": "settings"},
]


def test_navigation_rail_renders_labelled_destinations(page):
    rail = NavigationRail(items=ITEMS, active=0)
    serve_component(page, rail)

    buttons = page.locator(".pmui-rail-item")
    expect(buttons).to_have_count(4)
    expect(buttons.nth(0).locator(".pmui-rail-label")).to_have_text("Home")
    expect(buttons.nth(3).locator(".pmui-rail-label")).to_have_text("Settings")
    expect(page.locator(".pmui-rail-spacer")).to_have_count(1)

    home = page.get_by_role("button", name="Home")
    expect(home).to_have_attribute("aria-current", "page")
    expect(home.locator(".material-icons")).to_have_text("home")
    reports = page.get_by_role("button", name="Reports")
    expect(reports).not_to_have_attribute("aria-current", "page")
    expect(reports.locator(".material-icons-outlined")).to_have_text("bar_chart")


def test_navigation_rail_click_selects(page):
    clicks = []
    rail = NavigationRail(items=ITEMS, active=0, on_click=clicks.append)
    serve_component(page, rail)

    page.get_by_role("button", name="Reports").click()
    wait_until(lambda: rail.active == 2, page)
    assert rail.value == ITEMS[2]
    assert clicks == [ITEMS[2]]
    expect(page.get_by_role("button", name="Reports")).to_have_attribute("aria-current", "page")
    expect(page.get_by_role("button", name="Home")).not_to_have_attribute("aria-current", "page")

    rail.active = 4
    expect(page.get_by_role("button", name="Settings")).to_have_attribute("aria-current", "page")


def test_navigation_rail_badges(page):
    rail = NavigationRail(items=ITEMS)
    serve_component(page, rail)

    inbox = page.get_by_role("button", name="Inbox (4)")
    expect(inbox.locator(".MuiBadge-badge")).to_have_text("4")
    expect(page.locator(".MuiBadge-badge:not(.MuiBadge-invisible)")).to_have_count(1)

    rail.update_item(rail.items[1], badge=120)
    expect(page.get_by_role("button", name="Inbox (99+)").locator(".MuiBadge-badge")).to_have_text("99+")

    rail.update_item(rail.items[1], badge=0)
    expect(page.get_by_role("button", name="Inbox", exact=True)).to_be_visible()
    expect(page.locator(".MuiBadge-badge:not(.MuiBadge-invisible)")).to_have_count(0)


def test_navigation_rail_href_renders_link(page):
    rail = NavigationRail(items=[{"label": "Docs", "icon": "book", "href": "#docs"}])
    serve_component(page, rail)

    expect(page.get_by_role("link", name="Docs")).to_have_attribute("href", "#docs")


@pytest.mark.parametrize("dark", [False, True])
def test_navigation_rail_in_page(page, dark):
    rail = NavigationRail(items=ITEMS, active=0)
    pg = Page(main=[pn.pane.Markdown("# Main")], rail=[rail], dark_theme=dark)
    serve_component(page, pg)

    nav = page.locator("nav.rail")
    settings = nav.get_by_role("button", name="Settings")
    expect(settings).to_be_visible()
    nav_box = nav.bounding_box()
    settings_box = settings.bounding_box()
    # The spacer pushes Settings to the bottom of the rail.
    assert nav_box["y"] + nav_box["height"] - (settings_box["y"] + settings_box["height"]) < 24

    pill = nav.locator(".pmui-rail-item.active .pmui-rail-pill")
    idle = nav.locator(".pmui-rail-item:not(.active) .pmui-rail-pill").first
    expect(idle).to_have_css("background-color", "rgba(0, 0, 0, 0)")
    assert pill.evaluate("el => getComputedStyle(el).backgroundColor") != "rgba(0, 0, 0, 0)"
    label = nav.locator(".pmui-rail-item.active .pmui-rail-label")
    expect(label).to_have_css("color", "rgb(255, 255, 255)" if dark else "rgba(0, 0, 0, 0.87)")


def test_navigation_rail_in_drawer_keeps_sidebar_below(page):
    page.set_viewport_size({"width": 500, "height": 700})
    pg = Page(
        main=[pn.pane.Markdown("# Main")],
        rail=[NavigationRail(items=ITEMS)],
        sidebar=[pn.pane.Markdown("Filters")],
        sidebar_open=False,
    )
    serve_component(page, pg)

    page.locator('[aria-label="Open drawer"]').click()
    sidebar = page.locator(".MuiDrawer-paper.sidebar")
    settings = sidebar.get_by_role("button", name="Settings")
    expect(settings).to_be_visible()
    filters = sidebar.get_by_text("Filters")
    expect(filters).to_be_visible()
    gap = filters.bounding_box()["y"] - (settings.bounding_box()["y"] + settings.bounding_box()["height"])
    assert 0 <= gap < 100
    # In the wide drawer the icon and label sit side by side.
    icon_box = settings.locator(".pmui-rail-pill").bounding_box()
    label_box = settings.locator(".pmui-rail-label").bounding_box()
    assert label_box["x"] > icon_box["x"] + icon_box["width"] - 1


MENU_ITEMS = [
    {"label": "Home", "icon": "home"},
    {"label": "Reports", "icon": "bar_chart", "items": [
        {"label": "Sales", "icon": "show_chart"},
        None,
        {"label": "Docs", "href": "#docs"},
    ]},
]


def test_navigation_rail_menu_destination(page):
    clicks = []
    rail = NavigationRail(items=MENU_ITEMS, active=0, on_click=clicks.append, width=96)
    serve_component(page, rail)

    reports = page.get_by_role("button", name="Reports")
    expect(reports).to_have_attribute("aria-haspopup", "menu")
    expect(reports).to_have_attribute("aria-expanded", "false")
    reports.click()
    expect(reports).to_have_attribute("aria-expanded", "true")
    menu = page.get_by_role("menu")
    expect(menu.get_by_role("menuitem")).to_have_count(2)
    expect(menu.get_by_role("menuitem", name="Docs")).to_have_attribute("href", "#docs")
    wait_until(lambda: clicks == [MENU_ITEMS[1]], page)
    assert rail.active == 0
    # The menu opens beside the rail, not over it.
    assert menu.bounding_box()["x"] >= reports.bounding_box()["x"] + reports.bounding_box()["width"] - 1

    menu.get_by_role("menuitem", name="Sales").click()
    expect(page.get_by_role("menu")).to_have_count(0)
    wait_until(lambda: rail.active == 1, page)
    assert rail.value == MENU_ITEMS[1]["items"][0]
    assert clicks[-1] == MENU_ITEMS[1]["items"][0]
    expect(reports).to_have_attribute("aria-current", "page")


def test_navigation_rail_menu_updates_while_open(page):
    rail = NavigationRail(items=MENU_ITEMS)
    rail.on_click(lambda item: rail.param.update(items=[
        MENU_ITEMS[0], dict(MENU_ITEMS[1], items=[{"label": "Fresh"}]),
    ]) if item.get("label") == "Reports" else None)
    serve_component(page, rail)

    page.get_by_role("button", name="Reports").click()
    menu = page.get_by_role("menu")
    expect(menu.get_by_role("menuitem", name="Fresh")).to_be_visible()
    expect(menu.get_by_role("menuitem")).to_have_count(1)


def test_navigation_rail_empty_menu_opens_once_filled(page):
    items = [MENU_ITEMS[0], {"label": "Reports", "icon": "bar_chart", "href": "#reports", "items": []}]
    rail = NavigationRail(items=items)
    serve_component(page, rail)

    reports = page.get_by_role("button", name="Reports")
    expect(reports).not_to_have_attribute("href", "#reports")
    reports.click()
    page.wait_for_timeout(200)
    expect(page.get_by_role("menu")).to_have_count(0)
    expect(reports).to_have_attribute("aria-expanded", "false")

    rail.items = [MENU_ITEMS[0], dict(items[1], items=[{"label": "Sales"}])]
    expect(page.get_by_role("menu").get_by_role("menuitem", name="Sales")).to_be_visible()
    expect(reports).to_have_attribute("aria-expanded", "true")


def test_navigation_rail_menu_closes_when_its_destination_remounts(page):
    rail = NavigationRail(items=MENU_ITEMS)
    serve_component(page, rail)

    page.get_by_role("button", name="Reports").click()
    expect(page.get_by_role("menu")).to_be_visible()
    rail.items = [MENU_ITEMS[0], dict(MENU_ITEMS[1], tooltip="All reports")]
    expect(page.get_by_role("menu")).to_have_count(0)
    expect(page.get_by_role("button", name="Reports")).to_have_attribute("aria-expanded", "false")
