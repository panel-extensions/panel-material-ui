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
    settings_box = settings.bounding_box()
    # The spacer pushes Settings to the bottom of the rail, just above the collapse button.
    collapse_box = nav.locator(".rail-collapse").bounding_box()
    assert 0 <= collapse_box["y"] - (settings_box["y"] + settings_box["height"]) < 24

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
    {"label": "Reports", "icon": "bar_chart", "menu": [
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
    wait_until(lambda: rail.active == (1, 0), page)
    assert rail.value == MENU_ITEMS[1]["menu"][0]
    assert clicks[-1] == MENU_ITEMS[1]["menu"][0]
    expect(reports).to_have_attribute("aria-current", "page")


def test_navigation_rail_menu_updates_while_open(page):
    rail = NavigationRail(items=MENU_ITEMS)
    rail.on_click(lambda item: rail.param.update(items=[
        MENU_ITEMS[0], dict(MENU_ITEMS[1], menu=[{"label": "Fresh"}]),
    ]) if item.get("label") == "Reports" else None)
    serve_component(page, rail)

    page.get_by_role("button", name="Reports").click()
    menu = page.get_by_role("menu")
    expect(menu.get_by_role("menuitem", name="Fresh")).to_be_visible()
    expect(menu.get_by_role("menuitem")).to_have_count(1)


def test_navigation_rail_empty_menu_opens_once_filled(page):
    items = [MENU_ITEMS[0], {"label": "Reports", "icon": "bar_chart", "href": "#reports", "menu": []}]
    rail = NavigationRail(items=items)
    serve_component(page, rail)

    reports = page.get_by_role("button", name="Reports")
    expect(reports).not_to_have_attribute("href", "#reports")
    reports.click()
    page.wait_for_timeout(200)
    expect(page.get_by_role("menu")).to_have_count(0)
    expect(reports).to_have_attribute("aria-expanded", "false")

    rail.items = [MENU_ITEMS[0], dict(items[1], menu=[{"label": "Sales"}])]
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


SECTION_ITEMS = [
    {"label": "Home", "icon": "home"},
    {"label": "Assets", "icon": "folder", "items": [
        {"label": "Chats", "icon": "chat"},
        {"label": "Dashboards", "icon": "dashboard"},
    ]},
    {"label": "Data", "items": [
        {"label": "Data", "icon": "table_chart"},
        {"label": "Components", "icon": "widgets"},
        {"label": "Pages", "icon": "article", "menu": [{"label": "Sales"}, {"label": "Costs"}]},
    ]},
    None,
    {"label": "Settings", "icon": "settings"},
]


def test_navigation_rail_sections_are_labelled_groups(page):
    rail = NavigationRail(items=SECTION_ITEMS, active=0, width=96)
    serve_component(page, rail)

    assets = page.get_by_role("group", name="Assets")
    expect(assets.locator(".pmui-rail-label")).to_have_text(["Chats", "Dashboards"])
    data = page.get_by_role("group", name="Data")
    expect(data.locator(".pmui-rail-label")).to_have_text(["Data", "Components", "Pages"])
    # The spacer ends the last section, so Settings belongs to none.
    expect(page.get_by_role("group").get_by_role("button", name="Settings")).to_have_count(0)
    expect(page.get_by_role("button", name="Settings")).to_be_visible()

    # The narrow rail shows each section as a thin divider, not its label.
    for group in (assets, data):
        divider = group.locator(".pmui-rail-section-divider")
        expect(divider).to_be_visible()
        assert divider.bounding_box()["height"] <= 2
        label = group.locator(".pmui-rail-section-label")
        assert label.bounding_box()["width"] <= 1
    expect(assets.locator(".pmui-rail-section-icon")).to_be_hidden()


def test_navigation_rail_sections_active_paths(page):
    rail = NavigationRail(items=SECTION_ITEMS, active=0, width=96)
    serve_component(page, rail)

    page.get_by_role("button", name="Dashboards").click()
    wait_until(lambda: rail.active == (1, 1), page)
    assert rail.value == SECTION_ITEMS[1]["items"][1]
    expect(page.get_by_role("button", name="Dashboards")).to_have_attribute("aria-current", "page")

    page.get_by_role("button", name="Components").click()
    expect(page.get_by_role("button", name="Components")).to_have_attribute("aria-current", "page")
    wait_until(lambda: rail.active == (2, 1), page)
    assert rail.value == SECTION_ITEMS[2]["items"][1]
    expect(page.locator(".pmui-rail-item.active")).to_have_count(1)

    rail.active = 4
    expect(page.get_by_role("button", name="Settings")).to_have_attribute("aria-current", "page")
    rail.active = (1, 0)
    expect(page.get_by_role("button", name="Chats")).to_have_attribute("aria-current", "page")
    expect(page.locator(".pmui-rail-item.active")).to_have_count(1)


def test_navigation_rail_menu_in_section(page):
    rail = NavigationRail(items=SECTION_ITEMS, active=0, width=96)
    serve_component(page, rail)

    pages = page.get_by_role("group", name="Data").get_by_role("button", name="Pages")
    pages.click()
    page.get_by_role("menu").get_by_role("menuitem", name="Costs").click()
    wait_until(lambda: rail.active == (2, 2, 1), page)
    assert rail.value == {"label": "Costs"}
    expect(pages).to_have_attribute("aria-current", "page")
    expect(page.locator(".pmui-rail-item.active")).to_have_count(1)


def test_navigation_rail_skips_empty_sections(page):
    items = [
        {"label": "Home", "icon": "home"},
        {"label": "Empty", "items": []},
        {"label": "Assets", "items": [{"label": "Chats", "icon": "chat"}]},
        {"label": "Spacers", "items": [None]},
        None,
        {"label": "Settings", "icon": "settings"},
    ]
    rail = NavigationRail(items=items, active=0, width=96)
    serve_component(page, rail)

    expect(page.get_by_role("group", name="Assets").locator(".pmui-rail-label")).to_have_text(["Chats"])
    expect(page.get_by_role("group")).to_have_count(1)
    expect(page.locator(".pmui-rail-spacer")).to_have_count(1)
    expect(page.get_by_role("button", name="Settings")).to_be_visible()


@pytest.mark.parametrize("width", [96, 240])
def test_navigation_rail_destination_after_section_is_set_apart(page, width):
    items = [
        {"label": "Home", "icon": "home"},
        {"label": "Assets", "items": [{"label": "Chats", "icon": "chat"}]},
        {"label": "Admin", "icon": "settings"},
    ]
    rail = NavigationRail(items=items, active=0, width=width, height=600)
    serve_component(page, rail)

    end = page.locator(".pmui-rail-section-end")
    expect(end).to_have_count(1)
    expect(end).to_be_visible()
    chats = page.get_by_role("button", name="Chats")
    admin = page.get_by_role("button", name="Admin")
    end_box = end.bounding_box()
    assert chats.bounding_box()["y"] + chats.bounding_box()["height"] <= end_box["y"]
    assert end_box["y"] + end_box["height"] <= admin.bounding_box()["y"]
    expect(page.get_by_role("group", name="Assets").get_by_role("button", name="Admin")).to_have_count(0)


def test_navigation_rail_no_section_end_before_spacer_or_section(page):
    rail = NavigationRail(items=SECTION_ITEMS, active=0, width=96)
    serve_component(page, rail)

    expect(page.get_by_role("group")).to_have_count(2)
    expect(page.locator(".pmui-rail-section-end")).to_have_count(0)


def test_navigation_rail_first_rendered_section_hides_its_divider(page):
    items = [
        {"label": "Empty", "items": []},
        {"label": "Assets", "items": [{"label": "Chats", "icon": "chat"}]},
        {"label": "Data", "items": [{"label": "Data", "icon": "table_chart"}]},
    ]
    rail = NavigationRail(items=items, width=96)
    serve_component(page, rail)

    expect(page.get_by_role("group", name="Assets").locator(".pmui-rail-section-divider")).to_be_hidden()
    expect(page.get_by_role("group", name="Data").locator(".pmui-rail-section-divider")).to_be_visible()


def test_navigation_rail_sections_show_headers_when_wide(page):
    rail = NavigationRail(items=SECTION_ITEMS, active=0, width=240, height=600)
    serve_component(page, rail)

    assets = page.get_by_role("group", name="Assets")
    label = assets.locator(".pmui-rail-section-label")
    expect(label).to_be_visible()
    expect(label).to_have_text("Assets")
    expect(assets.locator(".pmui-rail-section-divider")).to_be_hidden()
    expect(assets.locator(".pmui-rail-section-icon")).to_be_visible()
    # The header sits above its first destination.
    chats = assets.get_by_role("button", name="Chats")
    assert label.bounding_box()["y"] + label.bounding_box()["height"] <= chats.bounding_box()["y"]
    expect(page.get_by_role("group", name="Data").locator(".pmui-rail-section-label")).to_be_visible()


@pytest.mark.parametrize("dark", [False, True])
def test_navigation_rail_sections_in_page(page, dark):
    rail = NavigationRail(items=SECTION_ITEMS, active=0)
    pg = Page(main=[pn.pane.Markdown("# Main")], rail=[rail], dark_theme=dark)
    serve_component(page, pg)

    nav = page.locator("nav.rail")
    expect(nav.get_by_role("group", name="Assets")).to_be_visible()
    settings = nav.get_by_role("button", name="Settings")
    expect(settings).to_be_visible()
    settings_box = settings.bounding_box()
    # The spacer still pushes Settings to the bottom of the rail, just above the collapse button.
    collapse_box = nav.locator(".rail-collapse").bounding_box()
    assert 0 <= collapse_box["y"] - (settings_box["y"] + settings_box["height"]) < 24
    # The labels are only exposed to assistive technology.
    assert nav.locator(".pmui-rail-section-label").first.bounding_box()["width"] <= 1


def test_navigation_rail_sections_in_drawer(page):
    page.set_viewport_size({"width": 500, "height": 800})
    pg = Page(
        main=[pn.pane.Markdown("# Main")],
        rail=[NavigationRail(items=SECTION_ITEMS)],
        sidebar=[pn.pane.Markdown("Filters")],
        sidebar_open=False,
    )
    serve_component(page, pg)

    page.locator('[aria-label="Open drawer"]').click()
    drawer = page.locator(".MuiDrawer-paper.sidebar")
    assets = drawer.get_by_role("group", name="Assets")
    expect(assets.locator(".pmui-rail-section-label")).to_be_visible()
    expect(assets.locator(".pmui-rail-section-divider")).to_be_hidden()
    expect(drawer.get_by_role("group", name="Data").locator(".pmui-rail-section-label")).to_have_text("Data")
    label = assets.locator(".pmui-rail-section-label").bounding_box()
    chats = assets.get_by_role("button", name="Chats").bounding_box()
    assert label["width"] > 1 and label["y"] + label["height"] <= chats["y"]
