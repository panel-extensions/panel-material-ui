```python
import panel as pn
import panel_material_ui as pmui

pn.extension()
```

The `NestedBreadcrumbs` component is part of the `Menu` family. `Menu` components provide a structured way for users to navigate or choose between a defined set of items. Unlike `Breadcrumbs`, `NestedBreadcrumbs` represents a **tree**: for each level, a small chevron opens a menu to switch between **siblings at that depth**. Clicking a segment navigates to that depth.

Each item in the `NestedBreadcrumbs` list is defined by a dictionary with several supported keys:

## Item Structure

Each item can include the following keys:

* **`label`** (`str`, required): The text displayed for the segment.
* **`href`** (`str`, optional): URL to link to (used on non-terminal segments).
* **`target`** (`str`, optional): Link target (e.g. `"_blank"`).
* **`icon`** (`str`, optional): Material icon name to render next to the label.
* **`avatar`** (`str`, optional): A short avatar/text badge to show beside the label.
* **`items`** (`list[dict]`, optional): Nested children for the next depth.
* **`selectable`** (`bool`, optional): Whether this item can be selected in the sibling menu (defaults to `True`).
* **`tooltip`** (`str`, optional): Tooltip text shown when hovering over the menu item.
* **`secondary`** (`str`, optional): Secondary text shown right-aligned in sibling menus, e.g. a relative time.
* **`group`** (`str`, optional): A heading the item is listed under in sibling menus. Consecutive items with the same `group` share one heading.

Items are passed via the `items` parameter as a list containing a single **root** item. When a depth is selected, the explicit selection path is stored in `active` (see below).

## Parameters

### Core

* **`active`** (`tuple[int, ...]`): The explicit selection path from the root (e.g. `(0, 2, 1)`).
  The UI may **auto-descend** for rendering (first-child tails), but only the explicit part is stored here.
* **`auto_descend`** (`bool`, default `True`): Controls whether the UI auto-descends via first children when rendering.
  * `True`: The UI appends a first-child tail to `active` to compute `path` (for display).
  * `False`: No auto-descent; if the last explicit node has children, the last breadcrumb renders as an unselected **“Select…”** segment with a chevron menu.
* **`disabled`** (`bool`): Whether the breadcrumb control is disabled.
* **`items`** (`list[dict]`): A list with **one** root item; children live in each item’s `items`.
* **`path`** (`tuple[int, ...]`): The currently visible path.
  The UI may **auto-descend** for rendering (first-child tails), but only the explicit part is stored here.

### Display

* **`color`** (`str`): Color variant for the **active** segment; one of your theme’s supported colors (e.g. `'primary'`, `'success'`, …).
* **`separator`** (`str`, optional): Custom separator between segments. Defaults to the MUI NavigateNext icon.
* **`max_items`** (`int`, optional): Maximum number of segments to display (older segments are collapsed per MUI behavior).

### Navigation

* **`compact`** (`bool`, default `False`): Render the compact form `‹ parent / current ▾`, where `‹` goes up one level and the current segment opens its sibling menu.
* **`compact_below`** (`int`, optional): Viewport width in pixels below which the compact form is used.
* **`current_opens_menu`** (`bool`, default `False`): Make the last segment a single button that opens its sibling menu, as in the compact form, instead of a label that emits a click next to a chevron.
* **`intercept_links`** (`bool`, default `False`): Send plain clicks on items with an `href` to Python only, without the browser following the link. Clicks with ctrl/cmd/shift or the middle button still follow the `href`, e.g. to open it in a new tab.
* **`max_label_chars`** (`int`, optional): The number of characters middle segments are shortened to when the trail collapses.
* **`menu_search_threshold`** (`int`, optional): Sibling menus with more items than this open with a search field.
* **`overflow`** (`str`, default `'wrap'`): `'wrap'` wraps a trail that does not fit onto further lines; `'collapse'` keeps it on one line and collapses it step by step (see below).

### Styling

* **`sx`** (`dict`): Component-level styling API.
* **`theme_config`** (`dict`): Theming API.

---

### Basic Usage

`NestedBreadcrumbs` like all menu components allows selecting between a number of `items` defined as dictionaries in a list. The 


```python
breadcrumb_items = [
    {
        'label': 'Home',
        'icon': 'home',
        'secondary': 'Overview page',
        'items': [
            {'label': 'Welcome', 'icon': 'handshake'},
            {'label': 'Getting Started', 'icon': 'rocket'}
        ]
    },
    {
        'label': 'Gallery',
        'icon': 'image',
        'secondary': 'Visual overview',
        'items': [
            {'label': 'Charts', 'icon': 'stacked_line_chart'},
            {'label': 'Maps', 'icon': 'map', 'items': [
                {'label': 'World', 'icon': 'public'},    
            ]},
            {'label': 'Animations', 'icon': 'animation'}
        ]
    },
    {
        'label': 'API',
        'icon': 'code',
        'secondary': 'API Reference',
        'items': [
            {'label': 'Endpoints', 'icon': 'terminal'},
            {'label': 'Schemas', 'icon': 'schema'}
        ]
    },
    {
        'label': 'About',
        'icon': 'info',
        'selectable': False,
        'items': [
            {'label': 'Team', 'icon': 'groups'},
            {'label': 'Contact', 'icon': 'mail'}
        ]
    },
]

breadcrumb_menu = pmui.NestedBreadcrumbs(
    items=breadcrumb_items
)

breadcrumb_menu
```

The `active` and `path` parameters represent the paths to the selected and rendered items expressed as tuples of indexes:


```python
pmui.NestedBreadcrumbs(
    items=breadcrumb_items, active=(1, 1), path=(1, 1, 0)
)
```

By default, the component will automatically descend the tree (`auto_descend=True`), extending the visible breadcrumb path by following the first child at each level below the current selection.

This behavior ensures that users always see a fully expanded path to a leaf item, even when only a higher-level node is explicitly selected. When `auto_descend=False`, the component instead stops at the last explicitly selected item and renders a “Select…” placeholder segment with a chevron menu, prompting the user to choose the next level manually.


```python
descend_menu = pmui.NestedBreadcrumbs(
    items=breadcrumb_items, auto_descend=False, active=(1, 1)
)

descend_menu
```

### Display Options

#### `color`


```python
pn.GridBox(*(
    breadcrumb_menu.clone(color=color, label=color, active=0)
    for color in pmui.NestedBreadcrumbs.param.color.objects
), ncols=2)
```

### Icon Labels

Material icon tokens like `:material/zoom_out_map:` render as icons in labels and option labels.


```python
items = [
    {"label": ":material/zoom_out_map: Home"},
    {"label": ":material/zoom_out_map: Reports"},
]

pmui.NestedBreadcrumbs(
    label=":material/zoom_out_map: Navigation",
    items=items,
    active=(0,),
)
```

### Navigation

`NestedBreadcrumbs` can serve as an application's navigation trail: each segment goes to its level and each sibling menu switches to another item at that level. Your application listens to clicks with `on_click` (or watches `active`) and routes to the page itself.

#### Menus: secondary text, groups and search

Items may carry a `secondary` text, shown right-aligned in sibling menus, and a `group`, under which they are listed. With `menu_search_threshold` set, a menu with more items than the threshold opens with a search field that filters its items as you type.


```python
dashboards = [
    {'label': name, 'icon': 'dashboard', 'secondary': f'{i + 1} days ago'}
    for i, name in enumerate([
        'Global Overview', 'Clean Electricity', 'Emissions by Sector', 'Energy Mix',
        'Fossil Fuel Subsidies', 'Grid Storage', 'Nuclear Capacity', 'Solar Growth',
        'Wind Growth', 'Electricity Prices',
    ])
]

app_items = [{
    'label': 'Energy',
    'icon': 'bolt',
    'items': [
        {'label': 'Home', 'icon': 'home', 'group': 'Explore'},
        {'label': 'Dashboards', 'icon': 'space_dashboard', 'group': 'Explore', 'items': dashboards},
        {'label': 'Reports', 'icon': 'article', 'group': 'Explore', 'items': [
            {'label': 'Who Emits the Most?', 'icon': 'description', 'secondary': 'yesterday'},
            {'label': 'Annual Review', 'icon': 'description', 'secondary': 'last week'},
        ]},
        {'label': 'Admin', 'icon': 'settings', 'group': 'Manage', 'items': [
            {'label': 'General'}, {'label': 'Theme'}, {'label': 'Permissions'},
        ]},
    ],
}]

pmui.NestedBreadcrumbs(items=app_items, active=(0, 1, 1), menu_search_threshold=8)
```

#### Keyboard

The trail is a single tab stop. The arrow keys move between its segments, Home and End jump to the first and last, Enter follows a segment, and ArrowDown or Space opens its sibling menu. Inside a menu ArrowUp, ArrowDown, Home and End move between rows, typing jumps to the first matching row (or goes to the search field), Enter selects a row, Escape closes the menu and returns to its segment, and ArrowLeft and ArrowRight move to the neighbouring segment's menu.

#### Links and server-side routing

Items with an `href` render as links. By default the browser follows them as well as sending the click to Python. With `intercept_links=True` a plain click is only sent to Python, so the application can route it, while a click with ctrl/cmd/shift or the middle button still opens the `href`, e.g. in a new tab. Sibling menu rows with an `href` become links too.


```python
routed_items = [{
    'label': 'Docs', 'href': '#docs', 'items': [
        {'label': 'Guide', 'href': '#guide'},
        {'label': 'Reference', 'href': '#reference', 'items': [
            {'label': 'Breadcrumbs', 'href': '#breadcrumbs'},
            {'label': 'NestedBreadcrumbs', 'href': '#nested-breadcrumbs'},
        ]},
    ],
}]

routed = pmui.NestedBreadcrumbs(items=routed_items, active=(0, 1, 1), intercept_links=True)
route = pn.pane.Markdown('Route: #nested-breadcrumbs')
routed.on_click(lambda item: route.param.update(object=f"Route: {item['href']}"))

pn.Column(routed, route)
```

#### Long trails

With `overflow='collapse'` the trail stays on one line. When it does not fit its width it steps down, until it fits: middle segments are shortened to `max_label_chars`, then folded into a single `…` segment whose menu lists them, then the last segment is truncated, and finally the trail takes its compact form. The component needs a constrained width for this, e.g. `sizing_mode='stretch_width'` or a fixed `width`.


```python
long_items = [{
    'label': 'Workspace',
    'items': [{
        'label': 'Department of Energy Planning',
        'items': [{
            'label': 'Quarterly Planning Documents',
            'items': [
                {'label': 'Clean Electricity Transition Overview'},
                {'label': 'Grid Storage Outlook'},
            ],
        }],
    }],
}]

pn.Column(*(
    pmui.NestedBreadcrumbs(
        items=long_items, active=(0, 0, 0, 0), overflow='collapse', max_label_chars=8, width=width
    ) for width in (900, 640, 480, 300, 180)
))
```

#### Compact form

`compact=True` renders the trail as `‹ parent / current ▾`: `‹` goes up one level and the current segment opens its sibling menu. `compact_below` switches to this form only when the viewport is narrower than the given width, e.g. on phones.

With `current_opens_menu=True` the last segment behaves like it does in the compact form at every width: clicking it opens its sibling menu rather than emitting a click, while the earlier segments still navigate.


```python
pmui.NestedBreadcrumbs(items=app_items, active=(0, 1, 1), compact=True)
```


```python
pmui.NestedBreadcrumbs(items=app_items, active=(0, 1, 1), compact_below=600)
```


```python
pmui.NestedBreadcrumbs(items=app_items, active=(0, 1, 1), current_opens_menu=True)
```

### API Reference

#### Parameters

The `NestedBreadcrumbs` exposes a number of options which can be changed from both Python and Javascript. Try out the effect of these parameters interactively:


```python
pmui.NestedBreadcrumbs(items=breadcrumb_items).api(jslink=True)
```

### References

**Panel Documentation:**

- [How-to guides on interactivity](https://panel.holoviz.org/how_to/interactivity/index.html) - Learn how to add interactivity to your applications using widgets
- [Setting up callbacks and links](https://panel.holoviz.org/how_to/links/index.html) - Connect parameters between components and create reactive interfaces
- [Declarative UIs with Param](https://panel.holoviz.org/how_to/param/index.html) - Build parameter-driven applications

**Material UI Breadcrumbs:**

- [Material UI Breadcrumbs Reference](https://mui.com/material-ui/react-breadcrumbs) - Complete documentation for the underlying Material UI component
- [Material UI Breadcrumbs API](https://mui.com/material-ui/api/breadcrumbs/) - Detailed API reference and configuration options
