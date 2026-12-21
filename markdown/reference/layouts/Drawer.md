```python
import panel as pn

pn.extension()
```

The `Drawer` component (akin to a sidebar) provides ergonomic access to destinations in a site or app functionality.

## Parameters:
For details on other options for customizing the component see the layout and styling how-to guides.

### Core

* **`initial_focus`** (`str`): When a temporary drawer opens, focus the first editable field (`"auto"`), a widget with the given CSS class, or the drawer itself (`"paper"`). Closing it returns focus to the opener.
* **`label`** (`str`): Accessible name for the drawer. A labeled persistent, permanent or docked drawer is a region landmark.
* **`open`** (`boolean`): Whether the `Drawer` is open.

### Display

* **`anchor`** (`Literal["left", "right", "top", "bottom"]`): Where to position the `Drawer`.
* **`dock_position`** (`Literal["start", "middle", "end"]`): Position of the toggle tab along the drawer edge (only applies to the `docked` variant).
* **`inline`** (`boolean`): Whether the drawer is positioned inline within its parent container rather than fixed/absolute to the page. When `True`, a `persistent`, `permanent` or `docked` drawer participates in normal flow layout and pushes or shrinks sibling items, while a `temporary` drawer overlays its parent container as a modal scoped to that container.
* **`size`** (`int`): The width or height depending on whether the `Drawer` is rendered on the left/right or top/bottom respectively.
* **`variant`** (`Literal["temporary", "persistent", "permanent", "docked"]`): Whether the Drawer is temporary, persistent, permanent, or docked.

### Methods

* **`on_transition`**: Registers a callback, called with whether the drawer is open once it has finished opening or closing.
* **`remove_on_transition`**: Removes a callback registered with `on_transition`.

---

Temporary navigation drawers can toggle open or closed. Closed by default, the drawer opens temporarily above all other content until a section is selected.

The `Drawer` can be cancelled by clicking the overlay or pressing the Esc key. It closes when an item is selected, handled by controlling the `open` parameter.


```python
drawer = pn.ui.Drawer(pn.ui.TextInput(label="Search"), label="Filters", size=300)

button = pn.ui.Button(label='Open Drawer')

button.js_on_click(args={'drawer': drawer}, code='drawer.data.open = true')

pn.ui.Container(button, drawer).preview()
```

`Drawer` also provides the `create_toggle` helper method to create a toggle that controls the `open` state of the drawer:


```python
drawer = pn.ui.Drawer("# My Drawer")

toggle = drawer.create_toggle(align='end')

pn.ui.Container(drawer, toggle, width_option='sm').preview()
```

### Anchor

Use the `anchor` parameter to specify which side of the screen the `Drawer` should originate from (the default value is `left`).


```python
container = pn.ui.Row()
for anchor in pn.ui.Drawer.param.anchor.objects:
    drawer = pn.ui.Drawer(f"I'm in a Drawer on the {anchor}", size=300, anchor=anchor)
    button = pn.ui.Button(label=anchor.upper(), width=100)
    button.js_on_click(args={'drawer': drawer}, code='drawer.data.open = true')
    container.extend([button, drawer])

container.preview()
```

### Persistent drawer

Persistent navigation drawers can toggle open or closed, but unlike a `temporary` they sit at the same elevation as the content and participate in the document flow.

This means that the `Drawer` should be placed in the correct position in the layout hierarchy:


```python
drawer = pn.ui.Drawer("## I'm in a Drawer", size=300, variant="persistent")

button = drawer.create_toggle(styles={'margin-left': 'auto'})
content = pn.ui.Row('# Title', button, sizing_mode='stretch_width')

pn.ui.Row(
    drawer, pn.ui.Container(content, width_option='sm'),
).preview()
```

### Docked drawer

A docked drawer renders a small toggle tab on the edge where it's anchored, allowing users to open and close it without needing a separate button. When closed, only the tab is visible; when open, the drawer slides out with the tab attached to close it again.

Use `dock_position` to control where the tab appears along the drawer edge (`"start"`, `"middle"`, or `"end"`):


```python
drawer = pn.ui.Drawer(
    "## Navigation",
    pn.ui.Button(label="Home"),
    pn.ui.Button(label="Settings"),
    size=250,
    variant="docked",
    anchor="left",
    dock_position="middle",
)

pn.ui.Row(drawer, pn.ui.Container("# Main Content", width_option='sm')).preview()
```

### Inline drawers

By default drawers are fixed or absolute to the page, overlaying other content. Setting `inline=True` makes the drawer participate in normal flow layout — when placed inside a `Row` or `Column` it pushes or shrinks sibling items rather than overlaying them.

`inline` is independent of `variant`, so all combinations are supported. A `temporary` drawer is the exception to pushing its siblings: inline it overlays its parent container instead (see [Scoped temporary drawer](#scoped-temporary-drawer) below).

An inline docked drawer inside a `Row`:


```python
drawer = pn.ui.Drawer(
    "## Navigation",
    pn.ui.Button(label="Home"),
    pn.ui.Button(label="Settings"),
    size=250,
    variant="docked",
    anchor="left",
    inline=True,
)

pn.ui.Row(drawer, pn.ui.Container("# Main Content", width_option='sm'), sizing_mode='stretch_width').preview()
```

An inline persistent drawer:


```python
drawer = pn.ui.Drawer("## I'm in a Drawer", size=300, variant="persistent", inline=True)

button = drawer.create_toggle(styles={'margin-left': 'auto'}, color="light")
content = pn.ui.Row('# Title', sizing_mode='stretch_width')

pn.ui.Column(
    pn.ui.AppBar(drawer_toggle=button, title="Hello", sizing_mode="stretch_width"),
    pn.ui.Row(
        drawer, pn.ui.Container(content, width_option='sm'),
    )
).preview()
```

### Scoped temporary drawer

An inline `temporary` drawer behaves like a regular temporary drawer, but scoped to its parent container instead of the whole page: it takes no space in the layout, slides in over its siblings and dims only that container with a backdrop. A click on the backdrop or Escape while focus is in the drawer closes it, and opening it moves focus into the drawer and closing it moves focus back. Escape in a menu opened from the drawer only closes the menu, and the rest of the page stays interactive and scrollable, so several scoped drawers can be open at once.

This makes it a good fit for controls that sit over a plot:


```python
import numpy as np
from bokeh.plotting import figure

x, y = np.random.default_rng(0).normal(size=(2, 500))

def scatter(color, marker_size):
    fig = figure(sizing_mode="stretch_both", toolbar_location=None)
    fig.scatter(x, y, size=marker_size, color=color, alpha=0.6)
    return fig

color = pn.ui.Select(label="Color", options={"Blue": "#1f77b4", "Orange": "#ff7f0e", "Green": "#2ca02c"})
marker_size = pn.ui.IntSlider(label="Marker size", start=2, end=20, value=6)

drawer = pn.ui.Drawer("### Controls", color, marker_size, inline=True, variant="temporary", size=260)
toggle = drawer.create_toggle(icon="tune", active_icon="tune")

pn.ui.Row(
    pn.ui.Column(toggle, width=50),
    pn.panel(pn.bind(scatter, color, marker_size), sizing_mode="stretch_both"),
    drawer,
    height=400,
    sizing_mode="stretch_width",
).preview()
```

### Transitions

Opening and closing a drawer animates it. Use `on_transition` to run a callback once the animation has finished, e.g. to update content that depends on the space the drawer leaves.


```python
status = pn.ui.Button(label="Drawer closed", variant="text", disabled=True)
drawer = pn.ui.Drawer("## I'm in a Drawer", size=300, variant="persistent", inline=True)
drawer.on_transition(lambda open: status.param.update(label=f"Drawer {'opened' if open else 'closed'}"))

toggle = drawer.create_toggle()
pn.ui.Row(drawer, pn.ui.Column(toggle, status), height=300).preview()
```
