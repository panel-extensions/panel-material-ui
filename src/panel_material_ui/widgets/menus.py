from __future__ import annotations

import typing as t
from collections import defaultdict
from collections.abc import Callable
from functools import partial

import param
from panel._param import Margin
from panel.io.state import state
from panel.layout import Column
from panel.layout.base import ListLike
from panel.models.reactive_html import DOMEvent
from param.parameterized import _syncing

from ..base import COLOR_ALIASES, COLORS, ColorType, ThemedTransform, TooltipTransform
from .base import MaterialWidget
from .button import _ButtonBase, _CompactButtonMixin

#: Default MIME type of dragged MenuList items.
DRAG_TYPE = "application/x-pmui-menu-item"


class MenuBase(MaterialWidget):

    active = param.Integer(default=None, doc="""
        The index of the currently selected menu item.""")

    items = param.ClassSelector(default=[], class_=list, doc="""
        List of items to display. Each item may be a string, a tuple mapping from a label to a value,
        or an object with a few common properties and a few widget specific properties.""")

    margin = Margin(default=0)

    value = param.ClassSelector(default=None, class_=(dict, str), doc="""
        Last clicked menu item.""")

    width = param.Integer(default=None, doc="""
        The width of the menu.""")

    _item_keys = ['label', 'items', 'tooltip']
    _descend_children = True
    _rename = {'value': None}
    _source_transforms = {"value": None, "items": None, "attached": None}

    __abstract = True

    def __init__(self, **params):
        click_handler = params.pop('on_click', None)
        super().__init__(**params)
        if self.value is None and self.active is not None:
            self._sync_active()
        elif self.value is not None and self.active is None:
            self._sync_value()
        self._on_action_callbacks = defaultdict(list)
        self._on_click_callbacks = []
        if click_handler:
            self.on_click(click_handler)

    def _process_param_change(self, params):
        params = super()._process_param_change(params)
        if 'items' in params:
            if isinstance(params['items'], list) and any(isinstance(item, tuple) for item in params['items']):
                # Legacy format from Panel
                items = []
                for item in params['items']:
                    if isinstance(item, tuple):
                        items.append({"label": item[0], "value": item[1]})
                    else:
                        items.append(item)
            else:
                items = params['items']
            params['items'] = [self._filter_item(item, self._item_keys) for item in items]
        return params

    def _process_property_change(self, props):
        props = super()._process_property_change(props)
        if 'active' in props and isinstance(props['active'], list):
            props['active'] = tuple(props['active'])
        elif 'active' in props and isinstance(props['active'], bool):
            props['active'] = 0
        return props

    @param.depends('items', watch=True)
    def _sync_items(self):
        self.param.active.bounds = (0, len(self.items)-1)

    @param.depends('active', watch=True)
    def _sync_active(self):
        with _syncing(self, ['value']):
            self.value = self._lookup_item(self.active)

    @param.depends('value', watch=True)
    def _sync_value(self):
        index = self._lookup_path(self.value)
        with _syncing(self, ['active']):
            if index is None:
                self.active = None
            else:
                self.active = index if 'items' in self._item_keys else index[0]

    def _filter_item(self, item, keys: list[str], depth: int = 0, children: bool = True):
        if isinstance(item, dict):
            item = {k: v for k, v in item.items() if k in keys and (children or k != "items")}
            if 'items' in item:
                item['items'] = [
                    self._filter_item(child, keys, depth=depth+1)
                    for child in item['items']
                ]
        return item

    def _items_equal(self, item1, item2):
        if item1 is item2:
            return True
        elif not (isinstance(item1, dict) and isinstance(item2, dict)):
            return False
        id1 = item1.get("id")
        id2 = item2.get("id")
        if id1 is not None and item2 is not None:
            return id1 == id2
        filtered1 = self._filter_item(item1, self._item_keys, children=False)
        filtered2 = self._filter_item(item2, self._item_keys, children=False)
        return filtered1 == filtered2

    def _lookup_path(self, item, items=None):
        items = self.items if items is None else items
        if not items:
            return None
        queue = [([], 0, items)]
        while queue:
            path, depth, items = queue.pop(0)
            for i, current in enumerate(items):
                current_path = path + [i]
                if self._items_equal(current, item):
                    return tuple(current_path)
                if isinstance(current, dict) and 'items' in current and self._descend_children:
                    queue.append((current_path, depth + 1, current['items']))
        return None

    def _lookup_item(self, index, items=None):
        if index is None:
            return
        indexes = index if isinstance(index, (tuple, list)) else [index]
        value = self.items if items is None else items
        for i, idx in enumerate(indexes):
            if idx >= len(value):
                return None
            value = value[idx]
            if isinstance(value, dict) and (i != len(indexes)-1) and self._descend_children:
                value = value['items']

        if isinstance(value, tuple):
            value = {'label': value[0], 'value': value[1]}
        return value

    def _process_click(self, msg, index, value):
        if not isinstance(value, dict) or value.get('selectable', True):
            with _syncing(self, ['active', 'value']):
                self.param.update(active=index, value=value)
        self._run_click_callbacks(value)

    def _run_click_callbacks(self, value):
        for fn in self._on_click_callbacks:
            try:
                state.execute(partial(fn, value))
            except Exception as e:
                print(f'List on_click handler errored: {e}')  # noqa

    def _process_action(self, msg, index, value):
        name = msg['action']
        if 'value' in msg:
            value['actions'] = [
                dict(action, value=msg['value']) if action.get('action', action.get('label')) == name else action
                for action in value['actions']
            ]
        for fn in self._on_action_callbacks.get(name, []):
            try:
                state.execute(partial(fn, value))
            except Exception as e:
                print(f'List on_action handler errored: {e}')  # noqa

    def _handle_msg(self, msg):
        index = msg.get('item')
        if isinstance(index, list):
            index = tuple(index)
        value = None if index is None else self._lookup_item(index)
        if msg['type'] == 'click':
            self._process_click(msg, index, value)
        elif msg['type'] == 'action':
            self._process_action(msg, index, value)

    def update_item(self, item, **updates):
        """
        Update an item in the menu.

        Parameters
        ----------
        item: (dict)
            The item to update.
        updates: (dict)
            The updates to apply to the item.
        """
        path= self._lookup_path(item)
        new_item = dict(item, **updates)
        *path, index = path
        root_items = items = list(self.items)
        for p in path:
            subitem = dict(items[p])
            items[p] = subitem
            subitem["items"] = items = list(subitem["items"])
        items[index] = new_item
        self.items = root_items

    def on_click(self, callback: Callable[[DOMEvent], None]):
        """
        Register a callback to be executed when a list item
        is clicked.

        Parameters
        ----------
        callback: (callable)
            The callback to run on click events.
        """
        self._on_click_callbacks.append(callback)

    def remove_on_click(self, callback: Callable[[DOMEvent], None]):
        """
        Remove a previously added click handler.

        Parameters
        ----------
        callback: (callable)
            The callback to run on edit events.
        """
        self._on_click_callbacks.remove(callback)


class BreadcrumbsBase(MenuBase):

    color: ColorType = param.Selector(
        objects=COLORS, default="primary", doc="The color of the breadcrumbs."
    )  # type: ignore[assignment]

    max_items = param.Integer(default=None, bounds=(1, None), doc="""
        The maximum number of breadcrumb items to display.""")

    separator = param.String(default=None, doc="""
        The separator displayed between breadcrumb items.""")

    __abstract = True


class Breadcrumbs(BreadcrumbsBase):
    """
    The `Breadcrumbs` component is used to show the navigation path of a user within an application.
    It improves usability by allowing users to track their location and navigate back easily.

    Breadcrumb items can be strings or objects with properties:

    - `label`: The label of the breadcrumb item (required)
    - `icon`: The icon of the breadcrumb item (optional)
    - `avatar`: The avatar of the breadcrumb item (optional)
    - `href`: Link to navigate to when clicking the breadcrumb item (optional)
    - `tooltip`: The tooltip text shown on hover (optional)

    :References:

    - https://panel-material-ui.holoviz.org/reference/menus/Breadcrumbs.html
    - https://mui.com/material-ui/react-breadcrumbs/

    :Example:

    >>> pmui.Breadcrumbs(items=[
    ...     {'label': 'Documentation', 'icon': 'article'},
    ...     {'label': 'Reference Gallery', 'icon': 'category'},
    ...     {'label': 'Menus', 'icon': 'menu'},
    ...     {'label': 'Breadcrumbs', 'icon': 'grain'},
    ... ], active=3)
    """

    _esm_base = "Breadcrumbs.jsx"
    _item_keys = ['label', 'icon', 'avatar', 'href', 'target', 'tooltip']


class TabMenu(MenuBase):
    """
    The `TabMenu` component is used to display a group of tabs that allow users to switch
    between different views or sections of content. It provides a clean, organized way to
    navigate between related items.

    Tab items can be strings or objects with properties:

    - `label`: The label of the tab item (required)
    - `icon`: The icon of the tab item (optional)
    - `avatar`: The avatar of the tab item (optional)
    - `href`: Link to navigate to when clicking the tab item (optional)
    - `target`: Link target (e.g. `"_blank"`) (optional)
    - `tooltip`: The tooltip text shown on hover (optional)

    :References:

    - https://panel-material-ui.holoviz.org/reference/menus/TabMenu.html
    - https://mui.com/material-ui/react-tabs/

    :Example:

    >>> pmui.TabMenu(items=[
    ...     {'label': 'Home', 'icon': 'home'},
    ...     {'label': 'Gallery', 'icon': 'image'},
    ...     {'label': 'Settings', 'icon': 'settings'},
    ... ], active=0)
    """

    centered = param.Boolean(default=False, doc="""
        Whether the tabs should be centered.""")

    color: ColorType = param.Selector(
        objects=COLORS, default="primary", doc="The color of the tabs."
    )  # type: ignore[assignment]

    icon_position: t.Literal["start", "top", "end", "bottom"] = param.Selector(objects=["start", "top", "end", "bottom"], doc="""
        The position of the icon relative to the tab label.""")  # type: ignore[assignment]

    scroll_buttons: t.Literal["auto", "true", "false"] = param.Selector(default="auto", objects=["auto", "true", "false"], doc="""
        Determine behavior of scroll buttons when tabs are set to scroll.
        - "auto" will only present them when not all the items are visible.
        - "true" will always present them.
        - "false" will never present them.""")  # type: ignore[assignment]

    variant: t.Literal["standard", "scrollable", "fullWidth"] = param.Selector(default="standard", objects=["standard", "scrollable", "fullWidth"], doc="""
        The variant to use for the tabs.""")  # type: ignore[assignment]

    _esm_base = "TabMenu.jsx"
    _item_keys = ['label', 'icon', 'avatar', 'href', 'target', 'tooltip']


class NavigationRail(MenuBase):
    """
    The `NavigationRail` component shows an app's top-level destinations as a
    vertical column of icons with their labels below, following the Material 3
    navigation rail. It is designed to fill the `rail` of a `Page`.

    The active destination is highlighted with a filled icon inside a tinted
    pill. Each destination can carry a badge, such as a count of unread items.

    Rail items can be strings or objects with properties:

    - `label`: The label of the destination (required)
    - `icon`: The icon of the destination, rendered outlined unless the destination is active (optional)
    - `active_icon`: The icon to show while the destination is active, defaults to `icon` (optional)
    - `badge`: A number or short text shown as a badge on the icon; numbers above `badge_max` are shown as e.g. `99+` and `0` hides the badge (optional)
    - `href`: Link to navigate to when the destination is clicked (optional)
    - `target`: Link target (e.g. `"_blank"`) (optional)
    - `tooltip`: The tooltip text shown on hover (optional)
    - `selectable`: Whether clicking the destination makes it active (optional)
    - `menu`: Sub-destinations shown in a menu beside the destination when it is clicked (optional)
    - `items`: Makes a top-level item a section grouping these destinations (see below)

    A top-level item with `items` is a section, e.g.
    `{'label': 'Assets', 'icon': 'folder', 'items': [...]}`, like a nested
    item of a `MenuList`. The narrow rail shows a section as a thin divider,
    while a wide rail, e.g. in the drawer of a `Page` on small screens, shows
    its label (and `icon`) as a header above its destinations. A section is
    never active and never the `value`, and a section without any destinations
    is not rendered. Sections do not nest: an item with `items` inside a
    section is an ordinary destination and its `items` are ignored. A
    top-level destination after a section is set apart from it by a divider.

    A destination with a `menu` opens it instead of becoming active. Clicking
    it still calls the `on_click` callbacks with the destination, e.g. to update
    its `menu` while it opens. Clicking a sub-destination calls them with that
    sub-destination and makes it the `value`, highlighting its destination.
    Sub-destinations support `label`, `icon`, `href`, `target`, `tooltip` and
    `selectable`, and a `None` sub-destination is shown as a divider. Menus are
    one level deep, and a destination with a `menu` ignores its `href`. An
    empty `menu` opens once `on_click` fills it.

    `active` is the index of a top-level destination, or a tuple path like the
    nested items of a `MenuList`: `(section, destination)` for a destination in
    a section, with the index in its `menu` appended for a sub-destination,
    e.g. `(destination, sub_destination)` or `(section, destination, sub_destination)`.

    A top-level `None` item (or `{'label': '---'}`), the divider used by the
    other menus, becomes a spacer in the rail which pushes the items after it
    to the bottom, e.g. to keep Settings at the bottom of the rail.

    :References:

    - https://panel-material-ui.holoviz.org/reference/menus/NavigationRail.html
    - https://m3.material.io/components/navigation-rail/overview

    :Example:

    >>> pmui.NavigationRail(items=[
    ...     {'label': 'Home', 'icon': 'home'},
    ...     {'label': 'Mail', 'items': [
    ...         {'label': 'Inbox', 'icon': 'inbox', 'badge': 4},
    ...         {'label': 'Sent', 'icon': 'send'},
    ...     ]},
    ...     None,
    ...     {'label': 'Settings', 'icon': 'settings'},
    ... ], active=0)
    """

    active = param.ClassSelector(default=None, class_=(int, tuple), doc="""
        The index of the active top-level destination, or a tuple path to a
        destination in a section or a sub-destination picked from a menu.""")

    badge_color: ColorType = param.Selector(
        objects=COLORS, default="error", doc="The color of the badges."
    )  # type: ignore[assignment]

    badge_max = param.Integer(default=99, bounds=(1, None), doc="""
        The largest badge count shown as is; larger counts are shown as e.g. '99+'.""")

    color: ColorType = param.Selector(
        objects=COLORS, default="primary", doc="The color of the active destination."
    )  # type: ignore[assignment]

    width = param.Integer(default=None, bounds=(0, None), allow_None=True, doc="""
        The width of the rail. By default the rail fills its container, e.g. the
        `rail` of a `Page`.""")

    _esm_base = "NavigationRail.jsx"
    _item_keys = ['label', 'icon', 'active_icon', 'badge', 'href', 'target', 'tooltip', 'selectable', 'menu']
    _section_keys = ['label', 'icon']
    _menu_item_keys = ['label', 'icon', 'href', 'target', 'tooltip', 'selectable']

    def __init__(self, **params):
        if not any(p in params for p in ('sizing_mode', 'width', 'height')):
            params['sizing_mode'] = 'stretch_both'
        super().__init__(**params)
        self.param.watch(self._sync_items, 'items', onlychanged=False)
        self.param.watch(self._sync_value, 'value', onlychanged=False)

    def _sync_items(self, event=None):
        # The base class bounds active by the number of items, but active may
        # be a path here. Re-derive the path from value instead, preserving
        # the selected destination across badge updates and duplicate labels.
        if self.value is None:
            return
        old_items = None if event is None else event.old
        path = self._lookup_path(self.value, prefer_active=True, old_items=old_items)
        if path is None:
            self.active = None
            return
        new_active = self._to_index(path)
        new_value = self._lookup_item(path)
        if new_active != self.active:
            self.active = new_active
        elif new_value is not self.value:
            with _syncing(self, ['value']):
                self.value = new_value

    @staticmethod
    def _is_spacer(item):
        return item is None or (isinstance(item, dict) and item.get('label') == '---')

    @staticmethod
    def _is_section(item):
        return isinstance(item, dict) and isinstance(item.get('items'), list)

    @staticmethod
    def _menu(item):
        menu = item.get('menu') if isinstance(item, dict) else None
        return menu if isinstance(menu, list) else None

    @staticmethod
    def _to_index(path):
        return path[0] if len(path) == 1 else path

    def _filter_item(self, item, keys: list[str], depth: int = 0, children: bool = True):
        if not isinstance(item, dict):
            return item
        if depth == 0 and self._is_section(item):
            section = {k: v for k, v in item.items() if k in self._section_keys}
            if children:
                section['items'] = [self._filter_item(child, keys, depth=1) for child in item['items']]
            return section
        filtered = {k: v for k, v in item.items() if k in keys and (children or k != 'menu')}
        if 'menu' in filtered:
            menu = self._menu(filtered)
            filtered['menu'] = None if menu is None else [
                {k: v for k, v in sub.items() if k in self._menu_item_keys} if isinstance(sub, dict) else sub
                for sub in menu
            ]
        return filtered

    def _items_equal(self, item1, item2):
        if any(self._is_spacer(item) for item in (item1, item2)):
            return False
        # A changing badge must not break the lookup of the active item, and
        # items only makes a top-level item a section, which callers exclude
        # by path; a nested item with items is an ordinary destination.
        if isinstance(item1, dict) and isinstance(item2, dict):
            item1 = {k: v for k, v in item1.items() if k not in ('badge', 'items')}
            item2 = {k: v for k, v in item2.items() if k not in ('badge', 'items')}
        return super()._items_equal(item1, item2)

    def _walk(self, items=None):
        """Yields the path and item of every section, destination and sub-destination."""
        for i, item in enumerate(self.items if items is None else items):
            yield (i,), item
            if self._is_section(item):
                for j, child in enumerate(item['items']):
                    yield (i, j), child
                    for k, sub in enumerate(self._menu(child) or []):
                        yield (i, j, k), sub
            else:
                for j, sub in enumerate(self._menu(item) or []):
                    yield (i, j), sub

    @staticmethod
    def _normalize_path(path):
        if isinstance(path, int) and not isinstance(path, bool) and path >= 0:
            return (path,)
        if (
            isinstance(path, tuple)
            and path
            and all(isinstance(i, int) and not isinstance(i, bool) and i >= 0 for i in path)
        ):
            return path
        return None

    def _resolve(self, path, items=None):
        """
        Returns the item at a path and its kind: 'section', 'destination' or
        'menu' for a sub-destination, or (None, None) if there is none.
        """
        path = self._normalize_path(path)
        if path is None:
            return None, None
        kind, children, item = None, (self.items if items is None else items), None
        for i in path:
            if children is None or i >= len(children):
                return None, None
            item = children[i]
            if kind is None and self._is_section(item):
                kind, children = 'section', item['items']
            elif kind in (None, 'section'):
                kind, children = 'destination', self._menu(item)
            else:
                kind, children = 'menu', None
        return item, kind

    def _lookup_item(self, index, items=None):
        item, kind = self._resolve(index, items)
        if kind == 'section' or self._is_spacer(item):
            return None
        if isinstance(item, tuple):
            item = {'label': item[0], 'value': item[1]}
        return item

    def _ancestors(self, path, items=None):
        items = self.items if items is None else items
        ancestors = []
        for depth in range(1, len(path)):
            ancestor, _ = self._resolve(path[:depth], items)
            ancestors.append(ancestor)
        return ancestors

    def _ancestors_equal(self, ancestors1, ancestors2):
        return (
            len(ancestors1) == len(ancestors2)
            and all(self._items_equal(a1, a2) for a1, a2 in zip(ancestors1, ancestors2, strict=True))
        )

    def _lookup_path(self, item, items=None, *, prefer_active: bool = False, old_items=None):
        if item is None or self._is_spacer(item):
            return None
        entries = [
            (path, current) for path, current in self._walk(items)
            if self._resolve(path, items)[1] != 'section' and not self._is_spacer(current)
        ]
        active_path = self._normalize_path(self.active) if prefer_active else None

        def pick(paths):
            if not paths:
                return None
            if active_path in paths:
                return active_path
            # Prefer the shallowest match, e.g. a destination over an equal sub-destination.
            return min(paths, key=len)

        identity_paths = [path for path, current in entries if current is item]
        if identity_paths:
            return pick(identity_paths)

        item_id = item.get('id') if isinstance(item, dict) else None
        if item_id is not None:
            id_paths = [
                path for path, current in entries
                if isinstance(current, dict) and current.get('id') == item_id
            ]
            return pick(id_paths)

        excluded_ids = set()
        old_ancestors = None
        sibling_ancestors = []
        if old_items is not None:
            old_entries = [
                (path, current) for path, current in self._walk(old_items)
                if self._resolve(path, old_items)[1] != 'section' and not self._is_spacer(current)
            ]
            old_selected_path = next(
                (path for path, current in old_entries if current is item),
                active_path,
            )
            if old_selected_path is not None and self._lookup_item(old_selected_path, old_items) is not None:
                old_ancestors = self._ancestors(old_selected_path, old_items)
            for path, current in old_entries:
                if current is item or path == old_selected_path:
                    continue
                if isinstance(current, dict):
                    excluded_ids.add(id(current))
                if old_ancestors is not None and self._items_equal(current, item):
                    sibling_ancestors.append(self._ancestors(path, old_items))

        def is_surviving_sibling(path, current):
            if isinstance(current, dict) and id(current) in excluded_ids:
                return True
            if old_ancestors is not None and sibling_ancestors:
                cand_ancestors = self._ancestors(path, items)
                if (
                    not self._ancestors_equal(cand_ancestors, old_ancestors)
                    and any(self._ancestors_equal(cand_ancestors, sib) for sib in sibling_ancestors)
                ):
                    return True
            return False

        if active_path is not None:
            current = self._lookup_item(active_path, items)
            if (
                current is not None
                and not is_surviving_sibling(active_path, current)
                and self._items_equal(current, item)
            ):
                return active_path

        equal_paths = [
            path for path, current in entries
            if not is_surviving_sibling(path, current) and self._items_equal(current, item)
        ]
        return pick(equal_paths)

    @param.depends('active', watch=True)
    def _sync_active(self):
        if self.active is not None and self._lookup_item(self.active) is None:
            # A section, a spacer or a path that addresses nothing.
            self.active = None
            return
        super()._sync_active()

    def _sync_value(self, event=None):
        if event is not None and (
            'value' in self._param__private.syncing
            or event.old is event.new
        ):
            return
        # Keep the active path while it holds the value, since sub-destinations
        # in different menus often share a label.
        path = None if self.value is None else self._lookup_path(self.value, prefer_active=True)
        with _syncing(self, ['active']):
            self.active = None if path is None else self._to_index(path)

    def _process_click(self, msg, index, value):
        if value is None:
            # A section, a spacer or a stale click on an item that was removed.
            return
        index = self._to_index(index) if isinstance(index, tuple) else index
        _, kind = self._resolve(index)
        if kind == 'destination' and self._menu(value) is not None:
            self._run_click_callbacks(value)
            return
        super()._process_click(msg, index, value)

    def update_item(self, item, **updates):
        # Sections never match in _items_equal, so look items up by identity first.
        path = next((path for path, current in self._walk() if current is item), None)
        if path is None:
            path = self._lookup_path(item)
        if path is None:
            raise ValueError(f"{item!r} is not one of the rail's items.")

        def replace(items, path, top=True):
            items = list(items)
            i, *rest = path
            if rest:
                parent = dict(items[i])
                key = 'items' if top and self._is_section(parent) else 'menu'
                parent[key] = replace(parent[key], rest, top=False)
                items[i] = parent
            else:
                items[i] = dict(item, **updates)
            return items

        self.items = replace(self.items, path)


class StepperMenu(MenuBase):
    """
    The `StepperMenu` displays progress through a sequence of numbered steps
    and emits the active step as users navigate. It is a menu-style indicator:
    it is driven by a declarative list of `items` and reports the selection via
    the `active` and `value` parameters.

    Two variants are available via `variant`: the default `standard` variant
    renders a labelled horizontal strip of steps, while the `compact` variant
    renders a minimal mobile-style bar with a dots, progress, or text indicator
    and back/next navigation.

    Step items can be strings or dictionaries with the following properties:

    - `label`: The label of the step (required)
    - `icon`: Icon name or inline SVG shown for pending steps (optional)
    - `active_icon`: Icon shown when the step is active or completed; falls back
      to the filled version of `icon` when not provided (optional)
    - `completed`: Whether the step is marked complete (optional)
    - `error`: Whether the step is in an error state (optional)
    - `optional`: Whether to show an "Optional" caption under the label (optional)
    - `disabled`: Whether the step is disabled (optional)
    - `tooltip`: The tooltip text shown on hover (optional)

    :References:

    - https://panel-material-ui.holoviz.org/reference/menus/StepperMenu.html
    - https://mui.com/material-ui/react-stepper/

    :Example:

    >>> pmui.StepperMenu(items=[
    ...     {'label': 'Account', 'icon': 'person', 'completed': True},
    ...     {'label': 'Shipping', 'icon': 'local_shipping'},
    ...     {'label': 'Review', 'icon': 'check', 'optional': True},
    ... ], active=1)
    """

    active = param.Integer(default=0, bounds=(0, None), doc="""
        The index of the currently active step.""")

    alternative_label = param.Boolean(default=False, doc="""
        Whether to place the step label below the step icon. Only applies to
        the 'standard' variant.""")

    back_text = param.String(default="Back", doc="""
        Label for the back navigation button. Only applies to the 'compact'
        variant.""")

    color: ColorType = param.Selector(
        objects=COLORS, default="primary", doc="The color of the active and completed steps."
    )  # type: ignore[assignment]

    connector = param.Boolean(default=True, doc="""
        Whether to display the connector line between steps. Only applies to
        the 'standard' variant.""")

    indicator: t.Literal["dots", "progress", "text"] = param.Selector(default="dots", objects=["dots", "progress", "text"], doc="""
        The type of progress indicator to display. Only applies to the
        'compact' variant.""")  # type: ignore[assignment]

    next_text = param.String(default="Next", doc="""
        Label for the next navigation button. Only applies to the 'compact'
        variant.""")

    non_linear = param.Boolean(default=False, doc="""
        Whether steps can be clicked to navigate non-linearly. Only applies to
        the 'standard' variant.""")

    orientation: t.Literal["horizontal", "vertical"] = param.Selector(default="horizontal", objects=["horizontal", "vertical"], doc="""
        The orientation of the stepper. Use 'vertical' to stack the steps from
        top to bottom (e.g. in a narrow sidebar). Only applies to the
        'standard' variant.""")  # type: ignore[assignment]

    position: t.Literal["bottom", "static", "top"] = param.Selector(default="static", objects=["bottom", "static", "top"], doc="""
        The positioning of the bar. Only applies to the 'compact' variant.""")  # type: ignore[assignment]

    variant: t.Literal["standard", "compact"] = param.Selector(default="standard", objects=["standard", "compact"], doc="""
        The stepper variant. 'standard' renders a labelled horizontal strip;
        'compact' renders a minimal mobile-style bar with an indicator and
        navigation buttons.""")  # type: ignore[assignment]

    _esm_base = "StepperMenu.jsx"
    _item_keys = ['label', 'icon', 'active_icon', 'completed', 'error', 'optional', 'disabled', 'tooltip']

    def _num_steps(self):
        return len(self.items)

    def next(self):
        """Advance to the next step."""
        self.active = min(self.active + 1, max(self._num_steps() - 1, 0))

    def back(self):
        """Return to the previous step."""
        self.active = max(self.active - 1, 0)

    def reset(self):
        """Reset to the first step."""
        self.active = 0


class NestedMenuBase(MenuBase):

    active = param.ClassSelector(default=None, class_=(int, tuple), doc="""
        The index of the currently selected item. Can be a tuple of indices for nested items.""")

    __abstract = True

    @param.depends('items', watch=True, on_init=True)
    def _sync_items(self):
         pass

    def _process_property_change(self, props):
        props = super()._process_property_change(props)
        if 'active' in props and isinstance(props['active'], list):
            props['active'] = tuple(props['active'])
        return props


class NestedBreadcrumbs(NestedMenuBase, BreadcrumbsBase):
    """
    The `NestedBreadcrumbs` component provides breadcrumb-style navigation
    for hierarchical data. It extends standard breadcrumbs by allowing each
    non-root segment to open a sibling selector menu via a chevron, enabling
    users to navigate between branches at any level.

    Nested breadcrumbs help users visualize their position in a nested structure
    and move both upward (via breadcrumb clicks) and sideways (via sibling menus).

    Breadcrumb items are defined as objects with the following properties:

    - `label`: The label of the breadcrumb item (required)
    - `icon`: The icon of the breadcrumb item (optional)
    - `avatar`: The avatar of the breadcrumb item (optional)
    - `href`: Link to navigate to when clicking the breadcrumb item (optional)
    - `target`: Link target (e.g. `"_blank"`) (optional)
    - `items`: List of nested child items (optional)
    - `selectable`: Whether the item can be selected in sibling menus (optional, defaults to True)
    - `tooltip`: The tooltip text shown on hover (optional)
    - `secondary`: Secondary text shown right-aligned in sibling menus, e.g. a relative time (optional)
    - `group`: A heading the item is listed under in sibling menus; consecutive items
      with the same group share one heading (optional)

    The trail is a single tab stop: the arrow keys move between segments, Enter
    follows a segment and ArrowDown or Space opens its sibling menu, which in turn
    supports ArrowUp/ArrowDown, Home/End, type-ahead, Escape and ArrowLeft/ArrowRight
    to move to the neighbouring segment's menu.

    :References:

    - https://panel-material-ui.holoviz.org/reference/menus/NestedBreadcrumbs.html
    - https://mui.com/material-ui/react-breadcrumbs/

    :Example:

    >>> pmui.NestedBreadcrumbs(items=[
    ...     {
    ...         'label': 'Projects', 'icon': 'folder', 'items': [
    ...             {'label': 'A', 'icon': 'category', 'items': [
    ...                 {'label': 'A1', 'icon': 'grain'},
    ...                 {'label': 'A2', 'icon': 'grain'},
    ...             ]},
    ...             {'label': 'B', 'icon': 'category', 'items': [
    ...                 {'label': 'B1', 'icon': 'grain'},
    ...             ]},
    ...         ]
    ...     }
    ... ], active=(0,))
    """

    active = param.ClassSelector(default=None, class_=(int, tuple), doc="""
        The index of the currently selected item. Can be a tuple of indices for nested items.""")

    auto_descend = param.Boolean(default=True, doc="""
        Whether to automatically descend through the first child of each
        selected item when rendering the breadcrumb path.

        When ``True`` (default), the component will automatically extend the
        visible path by following first-child items below the current selection.

        When ``False``, the last breadcrumb segment will instead display a
        "Select…" placeholder with a chevron menu, allowing the user to pick
        a child manually.""")

    compact = param.Boolean(default=False, doc="""
        Whether to render the compact form ``‹ parent / current ▾``, where the
        current segment opens its sibling menu and ``‹`` goes up one level.""")

    compact_below = param.Integer(default=None, bounds=(0, None), doc="""
        Viewport width (in pixels) below which the compact form is used.
        ``None`` (default) only uses it when ``compact`` is set.""")

    current_opens_menu = param.Boolean(default=False, doc="""
        Whether the last segment is a single button that opens its sibling
        menu, as in the compact form, instead of a label that emits a click
        next to a chevron.""")

    intercept_links = param.Boolean(default=False, doc="""
        Whether a plain click on an item with an ``href`` is only sent to Python
        instead of also being followed by the browser. Clicks with a modifier
        (ctrl, cmd, shift) or the middle button still follow the ``href``, e.g.
        to open it in a new tab, and sibling menu rows with an ``href`` become
        links too. Use this when the application routes clicks itself.""")

    max_label_chars = param.Integer(default=None, bounds=(1, None), doc="""
        The number of characters middle segments are shortened to when the
        trail collapses (see ``overflow``). ``None`` skips this step.""")

    menu_search_threshold = param.Integer(default=None, bounds=(0, None), doc="""
        Sibling menus with more items than this open with a search field that
        filters the items. ``None`` (default) never shows a search field.""")

    overflow: t.Literal["wrap", "collapse"] = param.Selector(  # type: ignore[assignment]
        default="wrap", objects=["wrap", "collapse"], doc="""
        What happens when the trail does not fit its width. ``"wrap"`` (default)
        wraps it onto further lines. ``"collapse"`` keeps it on one line and,
        step by step until it fits, shortens middle segments to ``max_label_chars``,
        folds them into one ``…`` segment whose menu lists them, truncates the
        last segment and finally switches to the compact form. Requires the
        component to have a constrained width, e.g. ``sizing_mode="stretch_width"``.""")

    path = param.ClassSelector(default=None, class_=tuple, doc="""
        The tuple containing indices of the currently rendered path.""")

    _esm_base = "NestedBreadcrumbs.jsx"
    _item_keys = [
        'label', 'icon', 'avatar', 'href', 'target', 'items', 'selectable',
        'tooltip', 'secondary', 'group'
    ]

    def _handle_msg(self, msg):
        index = msg.get('item')
        if isinstance(index, list):
            index = tuple(index)
        path = msg.get('path')
        if isinstance(path, list):
            path = tuple(path)
        value = None if index is None else self._lookup_item(index)
        if value is not None:
            self._process_click(msg, index, value)
        if path is not None:
            with _syncing(self, ['path']):
                self.path = path

    @classmethod
    def _truncate_path(cls, path1, path2, extend=True):
        new_path = []
        for i, p in enumerate(path1 or ()):
            if i < len(path2) and path2[i] != p:
                if extend:
                    new_path.append(path2[i])
                break
            else:
                new_path.append(p)
        if extend:
            new_path.extend(path2[len(new_path):])
        return tuple(new_path)

    def _process_param_change(self, params):
        props = super()._process_param_change(params)
        if props.get("active") is not None and "path" not in props:
            active = props["active"]
            if isinstance(active, int):
                active = (active,)
            self.path = props["path"] = self._truncate_path(self.path, active)
        elif props.get("path") is not None and "active" not in props:
            self.active = props["active"] = self._truncate_path(self.active, props["path"], extend=False)
        return props

    def _process_property_change(self, props):
        props = super()._process_property_change(props)
        if 'path' in props and isinstance(props['path'], list):
            props['path'] = tuple(props['path'])
        return props


class TreeLikeBase(NestedMenuBase):
    """
    The `TreeLikeBase` component is a base class for components that are tree-like, such as `MenuList` and `Tree`.
    """

    expanded = param.List(default=[], doc="""
        List of tree paths (tuples of indices) that are currently expanded.""")

    level_indent = param.Integer(default=16, doc="""
        Indentation, in pixels, used for each nested level of the tree.""")

    show_children = param.Boolean(default=True, doc="Whether to render children.")

    __abstract = True

    def __init__(self, **params):
        super().__init__(**params)
        self.param.watch(self._update_expanded, "items")
        self.param.trigger("items")

    @property
    def _descend_children(self):
        return self.show_children

    def on_action(self, action: str, callback: Callable[[DOMEvent], None]):
        """
        Register a callback to be executed when an action is clicked.

        Parameters
        ----------
        action: (str)
            The action to register a callback for.
        callback: (callable)
            The callback to run on action events.
        """
        self._on_action_callbacks[action].append(callback)

    def toggle_action(self, item: dict, action: str, value: bool):
        """
        Toggle an action for an item.

        Parameters
        ----------
        item: (dict)
            The item to toggle the action on.
        action: (str)
            The label of the action to toggle.
        value: (bool)
            The value to set the action to.
        """
        index = self._lookup_path(item)
        if index is None:
            raise ValueError("Item {item} was not found.")
        self._send_msg({"type": "toggle_action", "index": index, "action": action, "value": value})

    def remove_on_action(self, action: str, callback: Callable[[DOMEvent], None]):
        """
        Remove a previously added action handler.

        Parameters
        ----------
        action: (str)
            The action to remove a callback for.
        callback: (callable)
            The callback to remove.
        """
        self._on_action_callbacks[action].remove(callback)

    def _update_expanded(self, event):
        """
        Remap self.expanded (paths into old items) to paths into new items
        based on stable item['id'] values.
        """
        old_items = event.old or []
        new_items = event.new or []

        expanded_items = []
        for path in self.expanded:
            item = self._lookup_item(path, old_items)
            if item is not None:
                expanded_items.append(item)

        def descend(items, path=()):
            for idx, item in enumerate(items):
                current_path = path + (idx,)
                if isinstance(item, dict):
                    if item.get("open", False):
                        expanded_items.append(item)
                    if "items" in item and self.show_children:
                        descend(item["items"], current_path)

        descend(new_items)

        expanded = []
        for item in expanded_items:
            path = self._lookup_path(item, new_items)
            if path is not None:
                expanded.append(path)
        self.expanded = expanded


class MenuList(TreeLikeBase):
    """
    The `MenuList` component is used to display a structured group of items, such as menus,
    navigation links, or settings.

    List items can be strings or objects with properties:
      - `label`: The label of the list item (required)
      - `secondary`: The secondary text of the list item (optional)
      - `icon`: The icon of the list item (optional)
      - `avatar`: The avatar of the list item (optional)
      - `color`: The color of the list item (optional)
      - `actions`: Actions to display on the list item (optional)
      - `items`: Nested items (optional)
      - `selectable`: Whether the list item is selectable (optional)
      - `href`: The URL to navigate to when the list item is clicked (optional)
      - `target`: The target to open the URL in (optional)
      - `tooltip`: The tooltip text shown on hover (optional)
      - `draggable`: Whether the item can be dragged, overriding `draggable` (optional)

    :References:

    - https://panel-material-ui.holoviz.org/reference/menus/MenuList.html
    - https://mui.com/material-ui/react-list/

    :Example:

    >>> pmui.MenuList(items=[
    ...     {'label': 'Home', 'icon': 'home', 'secondary': 'Overview page'},
    ...     {'label': 'Gallery', 'icon': 'image', 'secondary': 'Visual overview'},
    ...     {'label': 'API', 'icon': 'code', 'secondary': 'API Reference'},
    ...     {'label': 'About', 'icon': 'info'},
    ... ], active=3)
    """

    color: ColorType = param.Selector(
        default="primary", objects=COLORS, doc="The color of the selected list item."
    )  # type: ignore[assignment]

    collapsed = param.Boolean(default=False, doc="Whether to collapse the tree to show only the icons and no child items.")

    dense = param.Boolean(default=True, doc="Whether to show the list items in a dense format.")

    drag_type = param.String(default=DRAG_TYPE, doc="""
        MIME type under which a dragged item's payload is set, so drop
        targets can accept items from specific lists only.""")

    draggable = param.Boolean(default=False, doc="""
        Whether items can be dragged. A dragged item carries
        ``{"path": [...], "label": ...}`` as JSON under ``drag_type``. An
        item's own ``draggable`` key overrides this.""")

    highlight = param.Boolean(default=True, doc="""
        Whether to highlight the currently selected menu item.""")

    removable = param.Boolean(default=False, doc="Whether to allow deleting items.")

    _esm_base = "List.jsx"

    _item_keys = [
        'label', 'items', 'icon', 'avatar', 'color', 'secondary', 'actions', 'selectable',
        'href', 'target', 'buttons', 'disable_link', 'tooltip', 'draggable'
    ]

List = MenuList


class Tree(TreeLikeBase):
    """
    The `Tree` component displays hierarchical data using a Material UI
    `RichTreeView`, with optional checkboxes and multi-selection.

    Items follow the same convention as `MenuList`:

    Each item is a dictionary with at least:

      - ``label`` (str): Display label of the node.

    The ``id`` field is optional. When omitted, a stable internal id is generated
    from the item's position, so the simplest ``{"label": "Node"}`` form works
    without any additional bookkeeping.

    Optional item fields:

      - ``items`` (list): Nested children, each with the same schema.
      - ``icon`` (str): MUI icon name (rendered via ``<Icon>``).
      - ``file_type`` (str): Helper for common icons, one of
        ``"image"``, ``"pdf"``, ``"doc"``, ``"video"``, ``"folder"``,
        ``"pinned"``, ``"trash"``.
      - ``disabled`` (bool): Whether the item is disabled.
      - ``selectable`` (bool): Whether the item is selectable.
      - ``secondary`` (str): The secondary text of the item.
      - ``actions`` (list): Actions to display on the item.
      - ``buttons`` (list): Buttons to display on the item.
      - ``color`` (str): The color of the item.
      - ``tooltip`` (str): The tooltip text shown on hover.

    :Example:

    >>> pmui.Tree(
    ...     items=[
    ...         {
    ...             "id": "documents",
    ...             "label": "Documents",
    ...             "file_type": "folder",
    ...             "items": [
    ...                 {
    ...                     "id": "invoice",
    ...                     "label": "Invoice Q1.pdf",
    ...                     "file_type": "pdf",
    ...                 },
    ...                 {
    ...                     "id": "notes",
    ...                     "label": "Meeting notes.docx",
    ...                     "file_type": "doc",
    ...                 },
    ...             ],
    ...         },
    ...         {
    ...             "id": "trash",
    ...             "label": "Trash",
    ...             "file_type": "trash",
    ...         },
    ...     ],
    ...     active=[(0,)],
    ... )
    """

    active = param.List(default=None, item_type=tuple, doc="""
        The index(es) of currently selected items. Provide a list of tuples of indices,
        e.g. ``[(0, 1)]`` to refer to the second child beneath the first root
        node.""")  # type: ignore[assignment]

    checkboxes = param.Boolean(default=False, doc="""
        Whether to show selection checkboxes next to each tree item.""")

    color: ColorType = param.Selector(
        default="primary", objects=COLORS, doc="Color palette key for the selected node styling."
    )  # type: ignore[assignment]

    multi_select = param.Boolean(default=True, doc="""
        Whether multiple tree items can be selected at once.""")

    propagate_to_parent = param.Boolean(default=False, doc="""
        Whether checkbox selection propagates from child nodes to parent nodes.
        If True, selecting a child will also select its parent(s).""")

    propagate_to_child = param.Boolean(default=False, doc="""
        Whether checkbox selection propagates from parent nodes to child nodes.
        If True, selecting a parent node will automatically select all its child nodes.
        If False, selection is independent for each node.""")

    value = param.List(default=[], item_type=dict, doc="""
        The list of currently selected item dictionaries. This parameter is
        synchronized with the `active` parameter and reflects the items that
        are currently selected in the tree. Each item is represented as a
        dictionary containing its properties (e.g., 'id', 'label', etc.).
        """)

    _esm_base = "Tree.jsx"

    _item_keys = [
        "id",
        "label",
        "items",
        "icon",
        "file_type",
        "disabled",
        "selectable",
        "secondary",
        "actions",
        "buttons",
        "color",
        "tooltip"
    ]

    @param.depends('active', watch=True)
    def _sync_active(self):
        with _syncing(self, ['value']):
            self.value = [self._lookup_item(s) for s in self.active]

    @param.depends('value', watch=True)
    def _sync_value(self):
        index = [self._lookup_path(v) for v in self.value]
        with _syncing(self, ['active']):
            self.active = index

    def _process_property_change(self, props):
        props = super()._process_property_change(props)
        if 'active' in props:
            props['active'] = [tuple(sel) for sel in props['active']]
        if 'expanded' in props:
            props['expanded'] = [tuple(sel) for sel in props['expanded']]
        return props


def _alias_item_colors(params):
    for item in params.get('items', []):
        if isinstance(item, dict) and 'color' in item:
            item['color'] = COLOR_ALIASES.get(item['color'], item['color'])
    return params


class MenuButton(_CompactButtonMixin, MenuBase, _ButtonBase):
    """
    The `MenuButton` component is a button component that allows selecting from a list of items.

    MenuButton items can be strings or objects with properties:
      - `label`: The label of the menu button item (required)
      - `icon`: The icon of the menu button item (optional)
      - `color`: Palette color such as `'error'`, or a CSS color, for the label and icon
      - `hint`: Shortcut text on the right, e.g. `'Ctrl+S'`. Does not bind a key.
      - `href`: The URL to navigate to when the menu button item is clicked (optional)
      - `target`: The target to open the URL in (optional)
      - `tooltip`: The tooltip text shown on hover (optional)

    :References:

    - https://panel-material-ui.holoviz.org/reference/menus/MenuButton.html
    - https://mui.com/material-ui/react-menu-button/

    :Example:

    >>> pn.ui.MenuButton(items=[
    ...     {'label': 'Open', 'icon': 'description'},
    ...     {'label': 'Save', 'hint': 'Ctrl+S'},
    ...     {'label': 'Delete', 'icon': 'delete', 'color': 'error'},
    ... ], label='File', icon='storage')
    """

    margin = Margin(default=(5, 10))

    disable_elevation = param.Boolean(default=False, doc="Removes the menu's box-shadow for a flat appearance.")

    size: t.Literal["small", "medium", "large"] = param.Selector(
        default="medium", objects=["small", "medium", "large"], doc="The size of the menu button."
    )  # type: ignore[assignment]

    _esm_base = "MenuButton.jsx"
    _esm_transforms = [TooltipTransform, ThemedTransform]
    _source_transforms = {
        "attached": None,
        "button_type": None,
        "button_style": None
    }
    _item_keys = ['label', 'icon', 'color', 'hint', 'href', 'target', 'icon_size', 'tooltip']

    def _process_param_change(self, params):
        return _alias_item_colors(super()._process_param_change(params))


class SplitButton(MenuBase, _ButtonBase):
    """
    The `SplitButton` component combines a button with a dropdown menu, allowing users to quickly access a primary action and related alternatives.

    This component supports two modes:

    - **`split`**: The main button performs a default action, while the dropdown lets users trigger related but independent actions.
    - **`select`**: Users select an option from the dropdown, and the main button triggers the selected action when clicked.

    Each menu item can be a string or a dictionary with the following keys:
      - **`label`** (`str`, required): The text displayed for the menu item.
      - **`icon`** (`str`, optional): An icon to display next to the label.
      - **`color`** (`str`, optional): Palette color such as `'error'`, or a CSS color, for the label and icon.
      - **`hint`** (`str`, optional): Shortcut text on the right, e.g. `'Ctrl+S'`. Does not bind a key.
      - **`href`** (`str`, optional): A URL to open when the menu item is clicked.
      - **`target`** (`str`, optional): Where to open the linked URL (e.g., `_blank`).
      - **`tooltip`** (`str`, optional): Tooltip text shown on hover.

    The `SplitButton` is ideal for workflows where a primary action is most common, but users may occasionally need to choose an alternative.

    :References:

    - https://panel-material-ui.holoviz.org/reference/menus/SplitButton.html
    - https://mui.com/material-ui/react-button-group/#split-button

    :Example:

    >>> pmui.SplitButton(items=[
    ...     {'label': 'Open'},
    ...     {'label': 'Save'},
    ... ], label='Save')
    """

    mode: t.Literal['split', 'select'] = param.Selector(default='split', objects=['split', 'select'], doc="""
        Allows toggling button behavior between split mode (button click and menu click actions raise events) and
        select mode (only button click raise events).""")  # type: ignore[assignment]

    margin = Margin(default=5)

    _esm_base = "SplitButton.jsx"
    _esm_transforms = [TooltipTransform, ThemedTransform]
    _source_transforms = {
        "attached": None,
        "button_type": None,
        "button_style": None
    }
    _item_keys = ['label', 'icon', 'color', 'hint', 'href', 'target', 'icon_size', 'tooltip']

    def _process_param_change(self, params):
        return _alias_item_colors(super()._process_param_change(params))

    @staticmethod
    def _is_divider(item):
        return item is None or (isinstance(item, dict) and item.get('label') == '---')

    @param.depends('mode', watch=True, on_init=True)
    def _switch_mode(self):
        if self.mode == 'select' and self.value is None:
            active, value = next(
                (
                    (index, item)
                    for index, item in enumerate(self.items)
                    if not self._is_divider(item)
                ),
                (None, None)
            )
            with _syncing(self, ['active', 'value']):
                self.param.update(active=active, value=value)

    def _process_click(self, msg, index, value):
        if self.mode == 'select' and 'item' in msg:
            with _syncing(self, ['active', 'value']):
                self.param.update(active=index, value=value)
            return
        updates = {'clicks': self.clicks+1}
        if value is None:
            value = self.value if self.mode == 'select' else self.label
        elif not isinstance(value, dict) or value.get('selectable', True):
            updates.update(active=index, value=value)
        with _syncing(self, list(updates)):
            self.param.update(updates)
        for fn in self._on_click_callbacks:
            try:
                state.execute(partial(fn, value))
            except Exception as e:
                print(f'List on_click handler errored: {e}')  # noqa


class MenuToggle(MenuBase, _ButtonBase):
    """
    The `MenuToggle` component is a menu button where individual items can be toggled on/off.

    Unlike MenuButton, MenuToggle allows each menu item to have a toggle state with
    different icons for active/inactive states (e.g., filled/unfilled heart for favorites).

    MenuToggle items can be strings or objects with properties:
      - `label`: The label of the menu toggle item (required)
      - `icon`: The icon when item is not toggled (optional)
      - `active_icon`: The icon when item is toggled (optional)
      - `toggled`: Whether the item is currently toggled (optional, default: false)
      - `color`: The color of the menu toggle item (optional)
      - `active_color`: The color when toggled (optional)
      - `tooltip`: The tooltip text shown on hover (optional)

    :References:

    - https://panel-material-ui.holoviz.org/reference/menus/MenuToggle.html
    - https://mui.com/material-ui/react-toggle-button/

    :Example:

    >>> pmui.MenuToggle(items=[
    ...     {'label': 'Favorite', 'icon': 'favorite_border', 'active_icon': 'favorite', 'toggled': False},
    ...     {'label': 'Bookmark', 'icon': 'bookmark_border', 'active_icon': 'bookmark', 'toggled': True},
    ...     {'label': 'Star', 'icon': 'star_border', 'active_icon': 'star', 'toggled': False},
    ... ], label='Actions', icon='more_vert')
    """

    toggle_icon = param.String(default=None, doc="""
        Icon to display when menu is open (if different from base icon).""")

    toggled = param.List(default=[], doc="""
        List of indices of currently toggled items.""")

    margin = Margin(default=5)

    persistent = param.Boolean(default=True, doc="""
        Whether the menu stays open after toggling an item.""")

    size: t.Literal["small", "medium", "large"] = param.Selector(
        default="medium", objects=["small", "medium", "large"], doc="The size of the menu toggle."
    )  # type: ignore[assignment]

    _esm_base = "MenuToggle.jsx"
    _esm_transforms = [TooltipTransform, ThemedTransform]
    _source_transforms = {
        "attached": None,
        "button_type": None,
        "button_style": None,
    }
    _item_keys = ['label', 'icon', 'active_icon', 'toggled', 'color', 'active_color', 'icon_size', 'tooltip']
    _rename = {'value': None}

    @param.depends('items', watch=True, on_init=True)
    def _sync_toggled(self):
        if self.items:
            self.toggled = [
                i for i, item in enumerate(self.items)
                if isinstance(item, dict) and item.get('toggled', False)
            ]
        else:
            self.toggled = []

    def _handle_msg(self, msg):
        if msg['type'] != 'toggle_item':
            return
        index = msg['item']
        if index in self.toggled:
            self.toggled = [i for i in self.toggled if i != index]
        else:
            self.toggled = self.toggled + [index]
        # Update the item's toggled state
        if isinstance(self.items[index], dict):
            self.items[index]['toggled'] = index in self.toggled
        # Update value to the clicked item
        value = self._lookup_item(index)
        if value.get('selectable', True):
            self.value = value
        for fn in self._on_click_callbacks:
            state.execute(partial(fn, value))


class Pagination(MaterialWidget):
    """
    The `Pagination` component allows selecting from a list of pages.

    :References:

    - https://panel-material-ui.holoviz.org/reference/menus/Pagination.html
    - https://mui.com/material-ui/react-pagination/

    :Example:

    >>> pmui.Pagination(count=100)
    """

    boundary_count = param.Integer(default=1, bounds=(0, None), doc="The number of boundary pages to show.")

    color: ColorType = param.Selector(
        default="primary", objects=COLORS, doc="The color of the pagination."
    )  # type: ignore[assignment]

    count = param.Integer(default=1, bounds=(0, None), doc="The total number of pages.")

    shape: t.Literal["circular", "rounded"] = param.Selector(
        default="circular", objects=["circular", "rounded"], doc="The shape of the pagination."
    )  # type: ignore[assignment]

    size: t.Literal["small", "medium", "large"] = param.Selector(
        default="medium", objects=["small", "medium", "large"], doc="The size of the pagination."
    )  # type: ignore[assignment]

    sibling_count = param.Integer(default=1, bounds=(0, None), doc="The number of sibling pages to show.")

    show_first_button = param.Boolean(default=False, doc="Whether to show the first button.")

    show_last_button = param.Boolean(default=False, doc="Whether to show the last button.")

    value = param.Integer(default=None, doc="The current zero-indexed page number.")

    variant: t.Literal["outlined", "text"] = param.Selector(
        default="text", objects=["outlined", "text"], doc="The variant of the pagination."
    )  # type: ignore[assignment]

    width = param.Integer(default=None, doc="The width of the pagination.")

    _esm_base = "Pagination.jsx"

    @param.depends('count', watch=True, on_init=True)
    def _update_count(self):
        self.param.value.bounds = (0, self.count - 1 if self.count else 0)
        if self.count != 0 and self.value is None:
            self.value = 0

    @classmethod
    def paginate(cls, objects: list, layout: type[ListLike] = Column, page_size: int = 10, **params):
        """
        Paginate the items based on the current page and page size.

        Parameters
        ----------
        objects: list
            The list of objects to paginate.
        layout: type[LayoutBase]
            The layout to use for the paginated items.
        page_size: int
            The number of items to display per page.
        params: dict
            Additional parameters to pass to the layout.

        Returns
        -------
        layout
            The layout with the paginated items.
        """
        pagination = Pagination(count=len(objects)//page_size)
        val_rx = pagination.rx()
        objects_rx = param.rx(objects)[val_rx * page_size:(val_rx + 1) * page_size]
        return Column(
            layout(objects=objects_rx, **params),
            pagination
        )


class MenuBar(NestedMenuBase):
    """
    The `MenuBar` component provides a horizontal application menu bar, similar
    to those found in desktop applications (File, Edit, View, Help, etc.). It
    supports nested submenus, keyboard shortcut hints, icons, checkboxes, radio
    groups, item groups, and dividers.

    The top-level `items` list defines the menu triggers (buttons) in the bar.
    Each top-level item should have:

    - `label` (str, required): The button text.
    - `icon` (str, optional): Icon displayed before the label.
    - `disabled` (bool, optional): Whether the menu is disabled.
    - `items` (list[dict], required): The dropdown items for this menu.

    Each dropdown item can be:

    - A regular item: `{'label': 'Save', 'icon': 'save', 'hint': 'Ctrl+S'}`
    - A divider: `None` or `{'label': '---'}`
    - A submenu: `{'label': 'Share', 'icon': 'share', 'items': [...]}`
    - A group header: `{'label': 'Alignment', 'group': True, 'items': [...]}`
    - A checkbox item: `{'label': 'Show Toolbar', 'checkbox': True}`
    - A radio item: `{'label': 'Light', 'radio': 'light'}`

    Radio items within a group share state: selecting one deselects the others.

    :References:

    - https://panel-material-ui.holoviz.org/reference/menus/MenuBar.html
    - https://mui.com/material-ui/react-menubar/

    :Example:

    >>> pmui.MenuBar(items=[
    ...     {'label': 'File', 'items': [
    ...         {'label': 'New', 'icon': 'note_add', 'hint': 'Ctrl+N'},
    ...         {'label': 'Open', 'icon': 'folder_open', 'hint': 'Ctrl+O'},
    ...         {'label': 'Save', 'icon': 'save', 'hint': 'Ctrl+S'},
    ...         None,
    ...         {'label': 'Exit', 'icon': 'close'},
    ...     ]},
    ...     {'label': 'Edit', 'items': [
    ...         {'label': 'Undo', 'icon': 'undo', 'hint': 'Ctrl+Z'},
    ...         {'label': 'Redo', 'icon': 'redo', 'hint': 'Ctrl+Y'},
    ...     ]},
    ... ])
    """

    color: ColorType = param.Selector(
        objects=COLORS, default="default", doc="The color of the menu bar buttons."
    )  # type: ignore[assignment]

    size: t.Literal["small", "medium", "large"] = param.Selector(
        default="small", objects=["small", "medium", "large"], doc="The size of the menu bar buttons."
    )  # type: ignore[assignment]

    variant: t.Literal["elevation", "outlined"] = param.Selector(
        default="elevation", objects=["elevation", "outlined"],
        doc="The visual variant of the menu bar container."
    )  # type: ignore[assignment]

    width = param.Integer(default=None, doc="The width of the menu bar.")

    _esm_base = "MenuBar.jsx"
    _item_keys = ['label', 'icon', 'hint', 'items', 'disabled', 'checkbox', 'radio', '_radio_selected', 'group']
    _rename = {'value': None}

    def _process_param_change(self, params):
        params = super()._process_param_change(params)
        if 'items' in params:
            params['items'] = self._prepare_items(params['items'])
        return params

    def _prepare_items(self, items):
        prepared = []
        for item in items:
            if item is None or (isinstance(item, dict) and item.get('label') == '---'):
                prepared.append(None)
                continue
            if not isinstance(item, dict):
                prepared.append(item)
                continue
            processed = {k: v for k, v in item.items() if k in self._item_keys}
            if 'items' in processed:
                processed['items'] = self._prepare_subitems(processed['items'])
            prepared.append(processed)
        return prepared

    def _prepare_subitems(self, items):
        prepared = []
        for item in items:
            if item is None or (isinstance(item, dict) and item.get('label') == '---'):
                prepared.append(None)
                continue
            if not isinstance(item, dict):
                prepared.append(item)
                continue
            processed = {k: v for k, v in item.items() if k in self._item_keys}
            if processed.get('group') and 'items' in processed:
                processed['items'] = self._prepare_subitems(processed['items'])
            elif 'items' in processed:
                processed['items'] = self._prepare_subitems(processed['items'])
            prepared.append(processed)
        # Resolve radio selections within groups
        self._resolve_radio_selections(prepared)
        return prepared

    def _resolve_radio_selections(self, items):
        radio_groups = {}
        for item in items:
            if item is None:
                continue
            if isinstance(item, dict) and item.get('group') and 'items' in item:
                self._resolve_radio_selections(item['items'])
            elif isinstance(item, dict) and 'radio' in item:
                group_key = 'default'
                if group_key not in radio_groups:
                    radio_groups[group_key] = []
                radio_groups[group_key].append(item)
        for group_items in radio_groups.values():
            selected = [i for i in group_items if i.get('_radio_selected')]
            if not selected and group_items:
                group_items[0]['_radio_selected'] = True

    def _find_item_at_path(self, path):
        items = self.items
        item = None
        for i, idx in enumerate(path):
            if idx >= len(items):
                return None
            item = items[idx]
            if i < len(path) - 1 and isinstance(item, dict) and 'items' in item:
                items = item['items']
        return item

    def _handle_msg(self, msg):
        msg_type = msg.get('type')
        path = msg.get('path')

        if msg_type == 'click':
            item = self._find_item_at_path(path)
            if item is not None:
                index = tuple(path)
                self._process_click(msg, index, item)

        elif msg_type == 'checkbox':
            new_value = msg.get('value')
            self._update_item_at_path(path, 'checkbox', new_value)
            item = self._find_item_at_path(path)
            if item is not None:
                for fn in self._on_click_callbacks:
                    state.execute(partial(fn, item))

        elif msg_type == 'radio':
            radio_value = msg.get('value')
            self._select_radio(path, radio_value)
            item = self._find_item_at_path(path)
            if item is not None:
                for fn in self._on_click_callbacks:
                    state.execute(partial(fn, item))

    def _update_item_at_path(self, path, key, value):
        root_items = items = [
            dict(item) if isinstance(item, dict) else item
            for item in self.items
        ]
        for idx in path[:-1]:
            item = dict(items[idx])
            items[idx] = item
            if 'items' in item:
                item['items'] = items = [
                    dict(sub) if isinstance(sub, dict) else sub
                    for sub in item['items']
                ]
        final_idx = path[-1]
        if isinstance(items[final_idx], dict):
            items[final_idx] = dict(items[final_idx])
            items[final_idx][key] = value
        self.items = root_items

    def _select_radio(self, path, radio_value):
        root_items = items = [
            dict(item) if isinstance(item, dict) else item
            for item in self.items
        ]
        for idx in path[:-1]:
            item = dict(items[idx])
            items[idx] = item
            if 'items' in item:
                item['items'] = items = [
                    dict(sub) if isinstance(sub, dict) else sub
                    for sub in item['items']
                ]
        # Deselect all radios at this level, select the clicked one
        for i, item in enumerate(items):
            if isinstance(item, dict) and 'radio' in item:
                items[i] = dict(item)
                items[i]['_radio_selected'] = (item['radio'] == radio_value)
        self.items = root_items


class SpeedDial(MenuBase):
    """
    The `SpeedDial` component is a menu component that allows selecting from a
    list of items.

    SpeedDial items can be strings or objects with properties:

    - `label`: The label of the speed dial item (required)
    - `icon`: The icon of the speed dial item (optional)
    - `avatar`: The avatar of the speed dial item (optional)
    - `color`: The color of the speed dial item (optional)

    :References:

    - https://panel-material-ui.holoviz.org/reference/menus/SpeedDial.html
    - https://mui.com/material-ui/react-speed-dial/

    :Example:

    >>> pmui.SpeedDial(items=[
    ...     {'label': 'Camera', 'icon': 'camera'},
    ...     {'label': 'Photos', 'icon': 'photo'},
    ...     {'label': 'Documents', 'icon': 'article'},
    ... ], active=2, margin=(50, 20))
    """

    color: ColorType = param.Selector(
        default="primary", objects=COLORS, doc="The color of the menu."
    )  # type: ignore[assignment]

    direction: t.Literal["right", "left", "up", "down"] = param.Selector(default="right", objects=["right", "left", "up", "down"], doc="""
        The direction of the menu.""")  # type: ignore[assignment]

    icon = param.String(default=None, doc="""
        The icon to display when the menu is closed.""")

    open_icon = param.String(default=None, doc="""
        The icon to display when the menu is open.""")

    persistent_tooltips = param.Boolean(default=False, doc="""
        Whether to show persistent tooltips next to the menu items.""")

    size: t.Literal["small", "medium", "large"] = param.Selector(
        default="medium", objects=["small", "medium", "large"], doc="The size of the dial."
    )  # type: ignore[assignment]

    _esm_base = "SpeedDial.jsx"

    _item_keys = ['label', 'icon', 'avatar', 'color']



__all__ = [
    "Breadcrumbs",
    "MenuBar",
    "MenuButton",
    "MenuList",
    "MenuToggle",
    "NavigationRail",
    "NestedBreadcrumbs",
    "Pagination",
    "SpeedDial",
    "SplitButton",
    "StepperMenu",
    "TabMenu",
    "Tree"
]
