import pytest

from panel_material_ui.widgets import NestedBreadcrumbs

ITEMS = [{
    "label": "App",
    "href": "/",
    "items": [
        {"label": "Browse", "href": "/browse", "group": "Main", "items": [
            {"label": "Sales", "href": "/asset/1", "secondary": "2 days ago"},
            {"label": "Energy", "href": "/asset/2", "secondary": "5 days ago"},
        ]},
        {"label": "Admin", "href": "/admin", "group": "Settings"},
    ],
}]


def test_nested_breadcrumbs_navigation_defaults_keep_existing_behaviour():
    widget = NestedBreadcrumbs(items=ITEMS)
    assert widget.compact is False
    assert widget.compact_below is None
    assert widget.intercept_links is False
    assert widget.max_label_chars is None
    assert widget.menu_search_threshold is None
    assert widget.overflow == "wrap"


def test_nested_breadcrumbs_forwards_secondary_and_group_item_keys():
    items = [{"label": "Root", "unknown": 1, "items": [
        {"label": "A", "secondary": "now", "group": "G", "current": True},
    ]}]
    widget = NestedBreadcrumbs(items=items)
    props = widget._process_param_change({"items": widget.items})
    root = props["items"][0]
    assert "unknown" not in root
    assert root["items"][0] == {"label": "A", "secondary": "now", "group": "G"}


def test_nested_breadcrumbs_navigation_params_reach_the_model(document, comm):
    widget = NestedBreadcrumbs(
        items=ITEMS, compact=True, compact_below=600, intercept_links=True,
        max_label_chars=8, menu_search_threshold=8, overflow="collapse",
    )
    model = widget.get_root(document, comm=comm)
    assert model.data.compact is True
    assert model.data.compact_below == 600
    assert model.data.intercept_links is True
    assert model.data.max_label_chars == 8
    assert model.data.menu_search_threshold == 8
    assert model.data.overflow == "collapse"

    widget.param.update(compact=False, overflow="wrap")
    assert model.data.compact is False
    assert model.data.overflow == "wrap"


def test_nested_breadcrumbs_rejects_invalid_navigation_params():
    with pytest.raises(ValueError):
        NestedBreadcrumbs(overflow="scroll")
    with pytest.raises(ValueError):
        NestedBreadcrumbs(max_label_chars=0)
    with pytest.raises(ValueError):
        NestedBreadcrumbs(menu_search_threshold=-1)


def test_nested_breadcrumbs_click_message_selects_and_calls_back():
    widget = NestedBreadcrumbs(items=ITEMS, active=(0,), intercept_links=True)
    clicked = []
    widget.on_click(clicked.append)

    widget._handle_msg({"type": "click", "item": [0, 0, 1], "path": [0, 0, 1]})

    assert widget.active == (0, 0, 1)
    assert widget.path == (0, 0, 1)
    assert widget.value["label"] == "Energy"
    assert [item["label"] for item in clicked] == ["Energy"]
