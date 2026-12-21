```python
import panel as pn
import panel_material_ui as pmui

pn.extension()
```

The `NavigationRail` component is part of the `Menu` family of components. It shows an app's top-level destinations as a vertical column of icons with their labels below them, following the [Material 3 navigation rail](https://m3.material.io/components/navigation-rail/overview). It is designed to fill the `rail` of a [`Page`](../page/Page.ipynb), where it stretches to the full height of the rail.

The active destination is shown with a filled icon inside a tinted pill and a stronger label, and is marked with `aria-current="page"` for assistive technology. Each destination is rendered as a real button, or as a link when it has an `href`.

## Item Structure

Each item can be a string or a dictionary with the following keys:

- **`label`** (`str`, required): The text displayed below the icon.
- **`icon`** (`str`, optional): The icon of the destination. It is rendered outlined while the destination is inactive and filled while it is active.
- **`active_icon`** (`str`, optional): A different icon to show while the destination is active.
- **`badge`** (`int | str`, optional): A count or short text shown as a badge on the icon. Counts above `badge_max` are shown as e.g. `99+`, and `0` hides the badge. The badge text is included in the accessible name of the destination.
- **`href`** (`str`, optional): A URL to link to. If provided, the destination becomes a link.
- **`target`** (`str`, optional): The target of the link, e.g. `'_blank'`.
- **`tooltip`** (`str`, optional): Tooltip text shown when hovering over the destination.
- **`selectable`** (`bool`, optional): Whether clicking the destination makes it active (default `True`).
- **`menu`** (`list`, optional): Sub-destinations shown in a menu beside the destination when it is clicked, see [Menus](#Menus).
- **`items`** (`list`, optional): Turns a top-level item into a section grouping these destinations under its `label` and `icon`, see [Sections](#Sections).

A top-level `None` item (or `{'label': '---'}`), the divider used by the other menus, becomes a spacer in the rail which pushes the items after it to the bottom.

Since only the allowed keys are synced with the frontend, other information can be stored in the item dictionaries.

## Parameters:

### Core

* **`active`** (`int | tuple`): The index of the active destination, or its path when it is in a section or was chosen from a menu, e.g. `(1, 0)`.
* **`items`** (`list`): List of destinations.
* **`value`** (`dict`): The active destination, or the sub-destination last chosen from a menu.

##### Display

* **`badge_color`** (`str`): The color of the badges, one of `'default'`, `'primary'`, `'secondary'`, `'error'` (default), `'info'`, `'success'`, `'warning'`, `'light'`, `'dark'` or `'danger'`.
* **`badge_max`** (`int`): The largest count shown as is, larger counts are shown as e.g. `'99+'`.
* **`color`** (`str`): The color of the active destination.
* **`disabled`** (`bool`): Whether the rail is disabled.

##### Styling

- **`sx`** (`dict`): Component level styling API.
- **`theme_config`** (`dict`): Theming API.

#### Methods

- **`on_click`**: Registers a callback to be executed when a destination is clicked.
- **`remove_on_click`**: Removes a callback that was previously registered.
- **`update_item`**: Updates a single item, e.g. to change its `badge`.

---

### Basic Usage

`NavigationRail` like all menu components allows selecting between a number of `items` defined as dictionaries in a list. Outside a `Page` give it a `height` so it has room to lay out its items:


```python
items = [
    {'label': 'Home', 'icon': 'home'},
    {'label': 'Inbox', 'icon': 'inbox', 'badge': 4},
    {'label': 'Reports', 'icon': 'bar_chart'},
    None,
    {'label': 'Settings', 'icon': 'settings'},
]

rail = pmui.NavigationRail(items=items, active=0, width=80, height=400)

rail
```

Clicking on a destination makes it active and sets both the `active` and `value` parameters:


```python
print(f'Active: {rail.active}')
print(f'Value: {rail.value}')
```

Alternatively you may also register `on_click` handlers:


```python
row = pmui.Column('# Click Events')

rail.on_click(row.append)

row
```

### Badges

Badges are read from the `badge` key of each item, so updating the items updates the badges. `update_item` replaces a single item, and the active destination stays selected while its badge changes:


```python
inbox = rail.items[1]

rail.update_item(inbox, badge=120)
```

A count of `0` hides the badge, and a string such as `'new'` is shown as is. The `badge_color` and `badge_max` parameters control how badges are drawn:


```python
pmui.NavigationRail(
    items=[
        {'label': 'Inbox', 'icon': 'inbox', 'badge': 12},
        {'label': 'Updates', 'icon': 'notifications', 'badge': 'new'},
        {'label': 'Archive', 'icon': 'archive', 'badge': 0},
    ],
    active=0, badge_color='primary', badge_max=9, width=80, height=240,
)
```

### Menus

A destination with a `menu` opens a menu of sub-destinations beside the rail instead of becoming active. Sub-destinations support `label`, `icon`, `href`, `target`, `tooltip` and `selectable`, and a `None` entry is shown as a divider. Choosing a sub-destination sets it as the `value`, sets `active` to its path, e.g. `(1, 0)`, and highlights its destination, while an unselectable entry such as "New report" only calls the `on_click` callbacks. Menus are one level deep, and a destination with a `menu` ignores its `href`:


```python
menu_rail = pmui.NavigationRail(items=[
    {'label': 'Home', 'icon': 'home'},
    {'label': 'Reports', 'icon': 'bar_chart', 'menu': [
        {'label': 'Sales', 'icon': 'show_chart'},
        {'label': 'Traffic', 'icon': 'traffic'},
        None,
        {'label': 'New report', 'icon': 'add', 'selectable': False},
    ]},
], active=0, width=80, height=240)

pmui.Row(menu_rail, pmui.Typography(menu_rail.rx()['label']))
```

Clicking the destination itself calls the `on_click` callbacks with it, so the menu can be filled lazily. A destination with an empty `menu` list opens its menu once the callback has filled it:


```python
def load_reports(item):
    if item['label'] == 'Reports' and not item['menu']:
        lazy_rail.update_item(item, menu=[{'label': f'Report {i}'} for i in range(1, 4)])

lazy_rail = pmui.NavigationRail(items=[
    {'label': 'Home', 'icon': 'home'},
    {'label': 'Reports', 'icon': 'bar_chart', 'menu': []},
], active=0, on_click=load_reports, width=80, height=240)

lazy_rail
```

### Sections

A top-level item with `items` is a section that groups those destinations, like a nested item of a `MenuList`. The narrow rail shows a section as a thin divider, while a wide rail, such as the rail in the drawer of a `Page` on small screens, shows its `label` as a header above its destinations, next to its `icon` if it has one. Each section is announced to screen readers as a group named after its label. Destinations in a section can have a `menu`, but sections do not nest and spacers only work at the top level.

`active` is the path of a destination in a section, e.g. `(1, 2)` for Reports below, while a section itself is never active and never the `value`:


```python
section_items = [
    {'label': 'Home', 'icon': 'home'},
    {'label': 'Assets', 'icon': 'folder', 'items': [
        {'label': 'Chats', 'icon': 'chat'},
        {'label': 'Dashboards', 'icon': 'dashboard'},
        {'label': 'Reports', 'icon': 'article'},
    ]},
    {'label': 'Data', 'items': [
        {'label': 'Data', 'icon': 'table_chart'},
        {'label': 'Components', 'icon': 'widgets'},
    ]},
    None,
    {'label': 'Settings', 'icon': 'settings'},
]

pmui.Row(
    pmui.NavigationRail(items=section_items, active=(1, 2), width=80, height=560),
    pmui.NavigationRail(items=section_items, active=(1, 2), width=240, height=560),
)
```

### In a Page

The rail is designed for the `rail` of a `Page`, where it fills the full height of the rail so the items after a `None` spacer, such as Settings, sit at the bottom. On wider screens the « button at the bottom of the rail, or `Ctrl/Cmd+\`, collapses it and a » button in the header brings it back; the `Page` tracks this in its `rail_open` parameter. Below the `sm` breakpoint the `Page` moves its rail into the sidebar drawer, where the destinations are laid out as rows with the label next to the icon and sections show their headers. Use the theme toggle in the header to see the rail in light and dark mode. Combined with the `value` of the rail you can switch between views:


```python
destinations = [
    destination
    for item in section_items if item
    for destination in item.get('items', [item])
]
views = {item['label']: pmui.Typography(f"# {item['label']}") for item in destinations}

nav = pmui.NavigationRail(items=section_items, active=0)

pmui.Page(
    title='Navigation rail',
    rail=[nav],
    main=[nav.rx()['label'].rx.pipe(views.get)],
    sidebar_open=False,
)
```

### Color Options

The `color` parameter controls the tint of the active destination:


```python
pmui.FlexBox(*(
    pmui.NavigationRail(items=items[:3], color=color, active=0, width=80, height=240, margin=10)
    for color in ['primary', 'secondary', 'success', 'warning', 'danger']
))
```

### API Reference

#### Parameters

The `NavigationRail` menu exposes a number of options which can be changed from both Python and Javascript. Try out the effect of these parameters interactively:


```python
pmui.NavigationRail(items=items, active=0, width=80, height=400).api(jslink=True)
```

### References

**Panel Documentation:**

- [How-to guides on interactivity](https://panel.holoviz.org/how_to/interactivity/index.html) - Learn how to add interactivity to your applications using widgets
- [Declarative UIs with Param](https://panel.holoviz.org/how_to/param/index.html) - Build parameter-driven applications

**Material Design:**

- [Material 3 navigation rail](https://m3.material.io/components/navigation-rail/overview) - The design the component follows
