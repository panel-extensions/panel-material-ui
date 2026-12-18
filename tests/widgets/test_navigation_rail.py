import pytest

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


MENU_ITEMS = [
    {"label": "Home", "icon": "home"},
    {"label": "Reports", "icon": "bar_chart", "menu": [
        {"label": "Sales", "icon": "show_chart"},
        None,
        {"label": "New report", "icon": "add", "selectable": False},
    ]},
]


def test_navigation_rail_sends_sub_destinations():
    rail = NavigationRail(items=MENU_ITEMS)
    items = rail._process_param_change({"items": rail.items})["items"]
    assert items == MENU_ITEMS


def test_navigation_rail_click_menu_destination_does_not_select():
    clicks = []
    rail = NavigationRail(items=MENU_ITEMS, active=0, on_click=clicks.append)
    rail._handle_msg({"type": "click", "item": 1})
    assert rail.active == 0
    assert rail.value == MENU_ITEMS[0]
    assert clicks == [MENU_ITEMS[1]]


def test_navigation_rail_click_sub_destination_selects_its_path():
    clicks = []
    rail = NavigationRail(items=MENU_ITEMS, active=0, on_click=clicks.append)
    rail._handle_msg({"type": "click", "item": [1, 0]})
    sales = MENU_ITEMS[1]["menu"][0]
    assert rail.active == (1, 0)
    assert rail.value == sales
    assert clicks == [sales]


def test_navigation_rail_click_unselectable_sub_destination():
    clicks = []
    rail = NavigationRail(items=MENU_ITEMS, active=0, on_click=clicks.append)
    rail._handle_msg({"type": "click", "item": [1, 2]})
    assert rail.active == 0
    assert clicks == [MENU_ITEMS[1]["menu"][2]]


def test_navigation_rail_sub_destination_value_syncs_active():
    rail = NavigationRail(items=MENU_ITEMS, value=MENU_ITEMS[1]["menu"][0])
    assert rail.active == (1, 0)


def test_navigation_rail_sub_destination_active_syncs_value():
    rail = NavigationRail(items=MENU_ITEMS, active=(1, 0))
    assert rail.value == MENU_ITEMS[1]["menu"][0]

    rail.active = (1, 1)
    assert rail.value is None


DUPLICATE_ITEMS = [
    {"label": "Sales"},
    {"label": "Dashboards", "menu": [{"label": "Overview"}]},
    {"label": "Reports", "menu": [{"label": "Overview"}, {"label": "Sales"}]},
]


@pytest.mark.parametrize("path", [(2, 0), (2, 1)])
def test_navigation_rail_click_sub_destination_equal_to_another_item(path):
    clicks = []
    rail = NavigationRail(items=DUPLICATE_ITEMS, active=0, on_click=clicks.append)
    rail._handle_msg({"type": "click", "item": list(path)})
    sub = DUPLICATE_ITEMS[2]["menu"][path[1]]
    assert rail.active == path
    assert rail.value is sub
    assert clicks == [sub]


def test_navigation_rail_value_equal_to_active_sub_destination_keeps_path():
    rail = NavigationRail(items=DUPLICATE_ITEMS, active=(2, 0))
    rail.value = {"label": "Overview"}
    assert rail.active == (2, 0)


def test_navigation_rail_value_prefers_destination_over_sub_destination():
    rail = NavigationRail(items=DUPLICATE_ITEMS, value={"label": "Sales"})
    assert rail.active == 0


@pytest.mark.parametrize("items", [
    [MENU_ITEMS[0], dict(MENU_ITEMS[1], menu=[])],
    [MENU_ITEMS[0], "Reports"],
    [MENU_ITEMS[0]],
], ids=["shrunk", "not-a-menu", "removed"])
def test_navigation_rail_ignores_stale_sub_destination_click(items):
    clicks = []
    rail = NavigationRail(items=items, active=0, on_click=clicks.append)
    rail._handle_msg({"type": "click", "item": [1, 2]})
    rail._handle_msg({"type": "click", "item": [1, 0]})
    assert rail.active == 0
    assert clicks == []


def test_navigation_rail_does_not_send_nested_menus():
    rail = NavigationRail(items=[{"label": "Reports", "menu": [{"label": "Sales", "menu": [{"label": "Q1"}], "badge": 1}]}])
    items = rail._process_param_change({"items": rail.items})["items"]
    assert items == [{"label": "Reports", "menu": [{"label": "Sales"}]}]


def test_navigation_rail_update_sub_destination():
    items = [MENU_ITEMS[0], dict(MENU_ITEMS[1])]
    rail = NavigationRail(items=items)
    rail.update_item(items[1]["menu"][0], label="Revenue")
    assert rail.items[1]["menu"][0] == {"label": "Revenue", "icon": "show_chart"}
    assert MENU_ITEMS[1]["menu"][0]["label"] == "Sales"


SECTION_ITEMS = [
    {"label": "Home", "icon": "home"},
    {"label": "Assets", "icon": "folder", "items": [
        {"label": "Chats", "icon": "chat"},
        {"label": "Dashboards", "icon": "dashboard"},
    ]},
    {"label": "Data", "items": [
        {"label": "Data", "icon": "table_chart"},
        {"label": "Pages", "icon": "article", "menu": [{"label": "Sales"}, {"label": "Costs"}]},
    ]},
    None,
    {"label": "Settings", "icon": "settings"},
]


def test_navigation_rail_sends_sections():
    rail = NavigationRail(items=SECTION_ITEMS)
    items = rail._process_param_change({"items": rail.items})["items"]
    assert items == SECTION_ITEMS


def test_navigation_rail_does_not_send_nested_sections():
    rail = NavigationRail(items=[{"label": "Assets", "badge": 2, "menu": [], "items": [
        {"label": "Chats", "items": [{"label": "Old"}]},
    ]}])
    items = rail._process_param_change({"items": rail.items})["items"]
    assert items == [{"label": "Assets", "items": [{"label": "Chats"}]}]


def test_navigation_rail_active_with_sections_is_a_path():
    rail = NavigationRail(items=SECTION_ITEMS, active=(1, 1))
    assert rail.value == SECTION_ITEMS[1]["items"][1]

    rail.active = (2, 0)
    assert rail.value == SECTION_ITEMS[2]["items"][0]

    rail.active = (2, 1, 1)
    assert rail.value == {"label": "Costs"}

    rail.value = SECTION_ITEMS[4]
    assert rail.active == 4

    rail.value = SECTION_ITEMS[1]["items"][0]
    assert rail.active == (1, 0)


def test_navigation_rail_section_is_never_the_value():
    rail = NavigationRail(items=SECTION_ITEMS, active=0)
    rail.active = 1
    assert rail.active is None
    assert rail.value is None

    rail.active = 0
    rail.value = SECTION_ITEMS[1]
    assert rail.active is None


def test_navigation_rail_section_label_equal_to_a_destination():
    rail = NavigationRail(items=SECTION_ITEMS, value={"label": "Data", "icon": "table_chart"})
    assert rail.active == (2, 0)


def test_navigation_rail_click_in_section():
    clicks = []
    rail = NavigationRail(items=SECTION_ITEMS, on_click=clicks.append)
    rail._handle_msg({"type": "click", "item": [1, 1]})
    assert rail.active == (1, 1)
    assert rail.value == SECTION_ITEMS[1]["items"][1]
    assert clicks == [SECTION_ITEMS[1]["items"][1]]


def test_navigation_rail_click_menu_in_section():
    clicks = []
    rail = NavigationRail(items=SECTION_ITEMS, active=0, on_click=clicks.append)
    pages = SECTION_ITEMS[2]["items"][1]
    rail._handle_msg({"type": "click", "item": [2, 1]})
    assert rail.active == 0
    assert clicks == [pages]

    rail._handle_msg({"type": "click", "item": [2, 1, 1]})
    assert rail.active == (2, 1, 1)
    assert rail.value is pages["menu"][1]
    assert clicks[-1] is pages["menu"][1]


def test_navigation_rail_ignores_click_on_section():
    clicks = []
    rail = NavigationRail(items=SECTION_ITEMS, active=0, on_click=clicks.append)
    rail._handle_msg({"type": "click", "item": 1})
    rail._handle_msg({"type": "click", "item": [1, 5]})
    assert rail.active == 0
    assert clicks == []


def test_navigation_rail_none_items_is_a_destination():
    rail = NavigationRail(items=[{"label": "Home", "items": None}])
    assert not rail._is_section(rail.items[0])
    rail.active = 0
    assert rail.value == {"label": "Home", "items": None}


def test_navigation_rail_update_section():
    items = list(SECTION_ITEMS)
    rail = NavigationRail(items=items, active=(1, 1))
    rail.update_item(items[1], label="Library", icon="book")
    assert rail.items[1]["label"] == "Library"
    assert rail.items[1]["icon"] == "book"
    assert rail.items[1]["items"] == SECTION_ITEMS[1]["items"]
    assert rail.items[2] is SECTION_ITEMS[2]
    assert rail.active == (1, 1)
    assert rail.value == SECTION_ITEMS[1]["items"][1]


def test_navigation_rail_update_destination_in_section_keeps_selection():
    rail = NavigationRail(items=SECTION_ITEMS, active=(1, 0))
    rail.update_item(SECTION_ITEMS[1]["items"][0], badge=3)
    assert rail.items[1]["items"][0]["badge"] == 3
    assert "badge" not in SECTION_ITEMS[1]["items"][0]
    rail.value = rail.items[1]["items"][0]
    assert rail.active == (1, 0)


def test_navigation_rail_update_section_not_in_items():
    rail = NavigationRail(items=SECTION_ITEMS)
    with pytest.raises(ValueError):
        rail.update_item({"label": "Assets", "items": []}, label="Library")


@pytest.mark.parametrize("active", [1, 3, (1, 5), (0, 0)])
def test_navigation_rail_active_without_a_destination_resets(active):
    rail = NavigationRail(items=SECTION_ITEMS)
    rail.active = active
    assert rail.active is None
    assert rail.value is None


def test_navigation_rail_nested_item_with_items_is_a_destination():
    sub = {"label": "Sub", "items": [{"label": "Old"}]}
    rail = NavigationRail(items=[{"label": "Section", "items": [{"label": "A"}, sub]}])
    rail._handle_msg({"type": "click", "item": [0, 1]})
    assert rail.active == (0, 1)
    assert rail.value is sub

    rail.active = None
    rail.value = sub
    assert rail.active == (0, 1)


def test_navigation_rail_replaced_items_keep_active_on_value():
    rail = NavigationRail(items=SECTION_ITEMS, active=(1, 1))
    dashboards = rail.value
    rail.items = [SECTION_ITEMS[0], {"label": "New", "items": [{"label": "Q"}]}, *SECTION_ITEMS[1:]]
    assert rail.active == (2, 1)
    assert rail.value == dashboards


def test_navigation_rail_replaced_items_without_value_reset_active():
    rail = NavigationRail(items=SECTION_ITEMS, active=(1, 1))
    rail.items = [SECTION_ITEMS[0], SECTION_ITEMS[4]]
    assert rail.active is None
    assert rail.value is None


def test_navigation_rail_duplicate_sublabel_badge_refresh_keeps_active_path():
    """Updating a badge must keep the active sub-destination when menus share labels (#862)."""
    rail = NavigationRail(
        items=[{"label": k, "menu": [{"label": "Overview"}]} for k in ["A", "B"]],
        active=(1, 0),
    )
    selected = rail.value
    rail.update_item(rail.items[1], badge=2)
    assert rail.active == (1, 0)
    assert rail.value is selected
    assert rail.items[1]["badge"] == 2

    # Replacing items with fresh dicts preserves the path and rebinds value to the live item
    rail.items = [
        {"label": "A", "menu": [{"label": "Overview"}]},
        {"label": "B", "badge": 3, "menu": [{"label": "Overview"}]},
    ]
    assert rail.active == (1, 0)
    assert rail.value is rail.items[1]["menu"][0]

    # Reordering right after the fresh-dict refresh still follows B, not A
    rail.items = list(reversed(rail.items))
    assert rail.active == (0, 0)
    assert rail.value is rail.items[0]["menu"][0]
    assert rail.items[0]["label"] == "B"

    # Equal fresh dicts (no badge change) also rebind value before a later reorder
    rail.items = [
        {"label": "B", "badge": 3, "menu": [{"label": "Overview"}]},
        {"label": "A", "menu": [{"label": "Overview"}]},
    ]
    assert rail.active == (0, 0)
    assert rail.value is rail.items[0]["menu"][0]
    rail.items = list(reversed(rail.items))
    assert rail.active == (1, 0)
    assert rail.value is rail.items[1]["menu"][0]

    # Updating the active sub-destination itself keeps its path and rebinds value
    rail.update_item(rail.items[1]["menu"][0], badge=4)
    assert rail.active == (1, 0)
    assert rail.value is rail.items[1]["menu"][0]
    assert rail.value["badge"] == 4
    rail.items = list(reversed(rail.items))
    assert rail.active == (0, 0)
    assert rail.value is rail.items[0]["menu"][0]


def test_navigation_rail_duplicate_sublabel_reorder_tracks_identity_and_id():
    """Reordering menus with duplicate sublabels follows object identity and stable id (#862)."""
    items = [{"label": k, "menu": [{"label": "Overview"}]} for k in ["A", "B"]]
    rail = NavigationRail(items=items, active=(0, 0))
    selected = rail.value

    rail.items = [items[1], items[0]]
    assert rail.active == (1, 0)
    assert rail.value is selected

    rail.items = [items[0], items[1]]
    assert rail.active == (0, 0)
    assert rail.value is selected

    # Fresh dicts with stable ids follow the id across reorder even when labels match
    id_rail = NavigationRail(
        items=[
            {"label": "A", "menu": [{"id": "a-overview", "label": "Overview"}]},
            {"label": "B", "menu": [{"id": "b-overview", "label": "Overview"}]},
        ],
        active=(0, 0),
    )
    id_rail.items = [
        {"label": "B", "badge": 2, "menu": [{"id": "b-overview", "label": "Overview"}]},
        {"label": "A", "menu": [{"id": "a-overview", "label": "Overview"}]},
    ]
    assert id_rail.active == (1, 0)
    assert id_rail.value["id"] == "a-overview"


def test_navigation_rail_duplicate_sublabel_removal():
    """Removing items with duplicate sublabels shifts or clears active without jumping (#862)."""
    # Removing a sibling before the active menu shifts active to the selected item's new path
    items = [{"label": k, "menu": [{"label": "Overview"}]} for k in ["A", "B"]]
    rail = NavigationRail(items=items, active=(1, 0))
    selected = rail.value
    rail.items = [items[1]]
    assert rail.active == (0, 0)
    assert rail.value is selected

    # Removing the selected branch without ids clears active instead of jumping to a sibling
    no_id_tail = NavigationRail(
        items=[{"label": k, "menu": [{"label": "Overview"}]} for k in ["A", "B"]],
        active=(1, 0),
    )
    no_id_tail.items = no_id_tail.items[:1]
    assert no_id_tail.active is None
    assert no_id_tail.value is None

    # Removing the first branch when it is selected also clears even though B shifts into (0, 0)
    no_id_head = NavigationRail(
        items=[{"label": k, "menu": [{"label": "Overview"}]} for k in ["A", "B"]],
        active=(0, 0),
    )
    no_id_head.items = no_id_head.items[1:]
    assert no_id_head.active is None
    assert no_id_head.value is None

    # Removing the selected branch with fresh dicts without ids clears instead of selecting A
    fresh_removed = NavigationRail(
        items=[{"label": k, "menu": [{"label": "Overview"}]} for k in ["A", "B"]],
        active=(1, 0),
    )
    fresh_removed.items = [{"label": "A", "menu": [{"label": "Overview"}]}]
    assert fresh_removed.active is None
    assert fresh_removed.value is None

    # Removing the unselected branch with fresh dicts without ids shifts selection to B
    fresh_shifted = NavigationRail(
        items=[{"label": k, "menu": [{"label": "Overview"}]} for k in ["A", "B"]],
        active=(1, 0),
    )
    fresh_shifted.items = [{"label": "B", "menu": [{"label": "Overview"}]}]
    assert fresh_shifted.active == (0, 0)
    assert fresh_shifted.value is fresh_shifted.items[0]["menu"][0]

    # Removing an active item with a stable id resets active even if another item shares its label
    id_rail = NavigationRail(
        items=[
            {"label": "A", "menu": [{"id": "a-overview", "label": "Overview"}]},
            {"label": "B", "menu": [{"id": "b-overview", "label": "Overview"}]},
        ],
        active=(1, 0),
    )
    id_rail.items = [{"label": "A", "menu": [{"id": "a-overview", "label": "Overview"}]}]
    assert id_rail.active is None
    assert id_rail.value is None

    # Same when the remaining equal-label item has no id
    mixed_rail = NavigationRail(
        items=[
            {"label": "A", "menu": [{"label": "Overview"}]},
            {"label": "B", "menu": [{"id": "b-overview", "label": "Overview"}]},
        ],
        active=(1, 0),
    )
    mixed_rail.items = [{"label": "A", "menu": [{"label": "Overview"}]}]
    assert mixed_rail.active is None
    assert mixed_rail.value is None

    # Setting value by identity selects that exact duplicate sub-destination even when equal
    dup = NavigationRail(items=DUPLICATE_ITEMS, active=0)
    dup.value = DUPLICATE_ITEMS[2]["menu"][0]
    assert dup.active == (2, 0)

    ab_rail = NavigationRail(
        items=[{"label": k, "menu": [{"label": "Overview"}]} for k in ["A", "B"]],
        active=(0, 0),
    )
    ab_rail.value = ab_rail.items[1]["menu"][0]
    assert ab_rail.active == (1, 0)
    assert ab_rail.value is ab_rail.items[1]["menu"][0]
    ab_rail.update_item(ab_rail.items[0], badge=1)
    assert ab_rail.active == (1, 0)
    assert ab_rail.value is ab_rail.items[1]["menu"][0]
    ab_rail.value = ab_rail.items[0]["menu"][0]
    assert ab_rail.active == (0, 0)
    assert ab_rail.value is ab_rail.items[0]["menu"][0]

    # Assigning a spacer dict clears active rather than matching anything
    ab_rail.value = {"label": "---"}
    assert ab_rail.active is None
