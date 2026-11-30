from panel_material_ui.widgets import NavigationRail

ITEMS = [
    {"label": "Home", "icon": "home"},
    {"label": "Inbox", "icon": "inbox", "badge": 4},
    None,
    {"label": "Settings", "icon": "settings"},
]


def test_navigation_rail_defaults():
    rail = NavigationRail()
    assert rail.items == []
    assert rail.active is None
    assert rail.value is None
    assert rail.color == "primary"
    assert rail.badge_color == "error"
    assert rail.badge_max == 99
    assert rail.sizing_mode == "stretch_both"


def test_navigation_rail_explicit_size_disables_default_stretch():
    assert NavigationRail(width=96).sizing_mode is None
    assert NavigationRail(sizing_mode="stretch_width").sizing_mode == "stretch_width"


def test_navigation_rail_active_syncs_value():
    rail = NavigationRail(items=ITEMS, active=1)
    assert rail.value == ITEMS[1]

    rail.active = 3
    assert rail.value == ITEMS[3]


def test_navigation_rail_value_syncs_active():
    rail = NavigationRail(items=ITEMS, value=ITEMS[3])
    assert rail.active == 3


def test_navigation_rail_none_value_does_not_select_spacer():
    rail = NavigationRail(items=ITEMS, active=0)
    rail.value = None
    assert rail.active is None


def test_navigation_rail_click():
    clicks = []
    rail = NavigationRail(items=ITEMS, on_click=clicks.append)
    rail._handle_msg({"type": "click", "item": 3})
    assert rail.active == 3
    assert rail.value == ITEMS[3]
    assert clicks == [ITEMS[3]]


def test_navigation_rail_click_unselectable():
    items = [{"label": "Home"}, {"label": "Help", "selectable": False}]
    clicks = []
    rail = NavigationRail(items=items, active=0, on_click=clicks.append)
    rail._handle_msg({"type": "click", "item": 1})
    assert rail.active == 0
    assert clicks == [items[1]]


def test_navigation_rail_update_badge_keeps_selection():
    rail = NavigationRail(items=ITEMS, active=1)
    rail.update_item(ITEMS[1], badge=120)
    assert rail.items[1]["badge"] == 120
    assert rail.active == 1

    rail.value = rail.items[1]
    assert rail.active == 1


def test_navigation_rail_sends_rail_item_keys():
    item = {"label": "Inbox", "icon": "inbox", "active_icon": "mail", "badge": "new", "href": "/inbox", "unknown": 1}
    rail = NavigationRail(items=[item, None, {"label": "---"}])
    items = rail._process_param_change({"items": rail.items})["items"]
    assert items == [{k: v for k, v in item.items() if k != "unknown"}, None, {"label": "---"}]
