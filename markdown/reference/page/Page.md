```python
import panel as pn
from panel_material_ui import Page, Tabs

pn.extension()
```

The `Page` component is the equivalent of a `Template` in Panel, defining the overall layout of an application.

Unlike a `Template`, the `Page` component is implemented entirely in JavaScript, allowing dynamic updates of its contents without re-rendering the entire layout.

## Parameters:
For details on other options for customizing the component see the layout and styling how-to guides.

### Core

* **`apple_touch_icon`** (`Path | str`): Apple touch icon of the page (file path, URL or data URI). Updates `<link rel="apple-touch-icon">` live when changed on a served page.
* **`config`** (`Config`): Configuration object declaring custom CSS and JS files to load specifically for this template.
* **`favicon`** (`Path | str`): Favicon to render (file path, URL or data URI). Updates `<link rel="icon">` live when changed on a served page.
* **`leave_confirmation`** (`boolean`): Whether the browser prompts for confirmation before leaving, reloading or closing the page.
* **`logo`** (`Path | str | dict[str, str | Path]`): Logo to render in the header. Can be a string, a pathlib.Path, or a dictionary with breakpoints as keys, e.g. {'sm': 'logo_mobile.png', 'md': 'logo.png'} or themes as keys, e.g. `{'dark': 'logo_dark.png', 'light': 'logo.png'}`.
* **`meta`** (`Meta`): Meta tags and other HTML head elements.
* **`template`** (`str | Path | jinja2.Template`): Overrides the default jinja2 template.
* **`title`** (`str`): Title of the application. Updates the browser tab's `document.title` live when changed on a served page.

### Layout

* **`header`** (`Children`): Items rendered in the header.
* **`rail`** (`Children`): Items rendered in a navigation rail docked to the left edge. Below the `sm` breakpoint they move to the top of the sidebar drawer.
* **`main`** (`Children`): Items rendered in the main area.
* **`sidebar`** (`Children`): Items rendered in the sidebar.
* **`contextbar`** (`Children`): Items rendered in the contextbar.

### Header

* **`header_color`** (`Literal["primary", "paper"]`): Whether the header is filled with the primary color, giving its components an inverted palette, or rendered flat on the paper background with the page's own palette.

### Rail

* **`rail_collapse_button`** (`boolean`): Whether the navigation rail ends with a button that collapses it.
* **`rail_open`** (`boolean`): Whether the navigation rail is shown on screens at or above the `sm` breakpoint. The button at the bottom of the rail and `Ctrl/Cmd+\` collapse it, and a button at the left of the header shows it again.
* **`rail_width`** (`int`): Width of the navigation rail.

### Sidebar

* **`sidebar_open`** (`boolean`): Whether the sidebar is open or closed.
* **`sidebar_resizable`** (`boolean`): Whether the sidebar is resizable.
* **`sidebar_variant`** (`Literal["persistent", "temporary", "permanent", "auto"]`): Whether the sidebar is persistent, temporary, permanent or automatically adapts based on screen size.
* **`sidebar_width`** (`int`): Width of the sidebar.

### Contextbar

* **`contextbar_open`** (`boolean`): Whether the contextbar is open or closed.
* **`contextbar_resizable`** (`boolean`): Whether the contextbar is resizable.
* **`contextbar_variant`** (`Literal["persistent", "temporary", "permanent", "auto"]`): Whether the contextbar is persistent, temporary, permanent or automatically adapts based on screen size.
* **`contextbar_width`** (`int`): Width of the contextbar.

### Indicators

* **`breakpoint`** (`Literal["xs", "sm", "md", "lg", "xl"] | None`, readonly): Current Material UI viewport breakpoint, updated live from the browser via `matchMedia`.
* **`busy`** (`boolean`, readonly): Linked to global busy state.
* **`busy_indicator`** (`Literal["circular", "linear"] | None`): Whether to render a linear, circular or no busy indicator.
* **`theme_toggle`** (boolean): Whether to show a theme toggle button.
___

### 📄 Basic Example: Main, Sidebar, and Contextbar

This example creates a simple `Page` layout with content defined in the `main`, `sidebar`, and `contextbar` areas.


```python
page = Page(
    main=["## I'm the main area"],
    sidebar_width=250,
    sidebar=["## I'm the sidebar"],
    contextbar=["# I'm the contextbar"],
    title="I'm a title",
    height=500,
)

page
```

#### 🔍 What’s Happening?

- **`main`**: The primary content area of the page, here showing a simple Markdown heading.
- **`sidebar`**: A side panel typically used for navigation or filters. Its width is set to `250` pixels.
- **`contextbar`**: An optional, secondary sidebar often used for auxiliary info or tools.
- **`title`**: Sets the page title shown in the browser tab and can be used in the layout.
- **`height`**: Only applies when the `Page` is rendered inline, e.g. in a notebook. A served `Page` always fills the browser window.

## Linking the header to a site

Set `site` and `site_url` when a dashboard belongs to a larger site. In a served app, the header displays the site name and app title separately: the site name and logo link to `site_url`, while the title links to the current app.

```python
from panel_material_ui import Page

Page(
    title="Sales dashboard",
    site="Analytics portal",
    site_url="/analytics",
    main=["## Sales overview"],
).servable()
```

Save this example in `dashboard.py` and run `panel serve dashboard.py`.

Without `site`, the title and logo link to `site_url` instead. The default URL, `"/"`, links to the server root in a served app. It is suppressed in inline notebook output and standalone HTML so it does not navigate to the embedding site's root. Use `site_url=""` to disable header links.

## Sidebar variants

By default the `sidebar_variant` is set to `auto`, which switches from a persistent to a temporary sidebar on mobile.


```python
temp_page = page.clone(
    sidebar_variant='temporary'
)

temp_page
```

The `sidebar` now overlays the main content.

We can also make the sidebar `permanent` (disabling the sidebar toggle):


```python
temp_page = page.clone(
    sidebar_variant='permanent'
)

temp_page
```

## Contextbar variants

The `contextbar_variant` works the same way as `sidebar_variant`. By default it is set to `"temporary"`, meaning the contextbar overlays the main content when opened. Setting it to `"persistent"` keeps it visible alongside the main content:


```python
persistent_context = page.clone(
    contextbar_variant='persistent',
    contextbar_open=True
)

persistent_context
```

Both the sidebar and contextbar can be resized by dragging when `sidebar_resizable` / `contextbar_resizable` is `True` (the default). Set either to `False` to disable resizing:


```python
fixed_page = page.clone(
    sidebar_resizable=False,
    contextbar_resizable=False,
    contextbar_variant='persistent',
    contextbar_open=True
)

fixed_page
```

## Navigation rail

The `rail` holds an app's top-level destinations in a narrow column (`rail_width`, 80px by default) docked to the left edge, below the header and next to the sidebar, so the `sidebar` stays free for page-specific content such as filters. Below the `sm` breakpoint (600px) the rail is hidden and its items are rendered at the top of the sidebar drawer instead, which the header's menu button opens.

A `NavigationRail` fills the rail with labelled destinations. The active one gets a filled icon in a tinted pill, items can carry a `badge`, and a `None` item acts as a spacer that pushes the items after it, such as Settings, to the bottom. It selects through `active`, `value` and `on_click` like the other menus:


```python
from panel_material_ui import NavigationRail

nav = [
    {'label': 'Home', 'icon': 'home'},
    {'label': 'Dashboards', 'icon': 'space_dashboard', 'badge': 3},
    None,
    {'label': 'Settings', 'icon': 'settings'},
]

rail_page = page.clone(
    rail=[NavigationRail(items=nav, active=0)],
    sidebar_open=False,
)

rail_page
```

If you prefer icons only, a collapsed `MenuList`, e.g. `MenuList(items=nav, collapsed=True)`, shows just the icons with the labels as tooltips.

### Hiding the rail

On screens at or above the `sm` breakpoint the rail ends with a « button that collapses it, and the page gets the rail's width back while it is hidden. The header then shows a » button at its far left that brings the rail back, and `Ctrl+\` (`⌘\` on macOS) toggles it. A served page takes the shortcut from anywhere, while a page shown inline, as in this notebook, only takes it while focus is inside it. On keyboard layouts that type `\` with AltGr or Option, such as German, the shortcut is the key left of Enter instead. Below the `sm` breakpoint the rail stays in the sidebar drawer as before. The state is the `rail_open` parameter, so an app can start with the rail collapsed or remember each user's choice by watching it. Set `rail_collapse_button=False` to leave the « button out, for example when the app offers its own control:


```python
hidden_rail_page = rail_page.clone(rail_open=False)

hidden_rail_page.param.watch(lambda event: print(f'Rail shown: {event.new}'), 'rail_open')

hidden_rail_page
```

## Header color

By default the header is filled with the primary color and the components in it get an inverted palette to match, which also applies to any dialog or menu they open. Set `header_color='paper'` for a flat header on the paper background, separated from the content by a divider, whose components keep the page's palette:


```python
paper_page = rail_page.clone(header_color='paper')

paper_page
```

### 🎨 Custom Theming with `theme_config`

This example demonstrates how to apply a custom theme to the `Page` layout using the `theme_config` option.


```python
HEADER_COLOR = "#2A3E5C"
PAPER_COLOR = "#f8f8f8"

themed = page.clone(theme_config={
    'palette': {
        'primary': {
            'main': HEADER_COLOR # The header is styled by the primary palette
        },
        'background': {
          'paper': PAPER_COLOR, # The remaining areas are paper colored
        },
    }
}, theme_toggle=False)

themed
```

#### 🎯 Key Customizations

- **Primary Palette (`primary.main`)**: Sets the header color using a deep, modern blue-gray (`#2A3E5C`).
- **Background (`background.paper`)**: Applies a light neutral background (`#f8f8f8`) to content areas like the main, sidebar, and contextbar.

:::note
By setting `theme_toggle=False`, the user is not shown a button to switch between light and dark modes — keeping the design consistent.
:::

### 🎨 Advanced Styling with `sx`

This example builds on the previous themed layout, applying fine-grained custom styles using the `sx` parameter (which accepts CSS-like syntax).


```python
styled = themed.clone(sx={
    "& .header": {
        "backgroundColor": "#673AB7"
    },
    "& .title": {
        "fontSize: 2.5em"
    },
    "& .main": {
        "backgroundColor": "#c3c3c3",
    },
    "&.mui-dark .main": {
        "backgroundColor": "#3f3f3f",
    },
    "& .sidebar": {
        "backgroundColor": "#e9e9e9"
    },
    "&.mui-dark .sidebar": {
        "backgroundColor": "#2a2a2a",
    },
    "& .contextbar": {
        "backgroundColor": "#525252",
        "color": "white"
    },
}, theme_toggle=True)

styled
```

#### 🌗 Theme Toggle Enabled

Unlike the previous example, this version re-enables the **theme toggle**, letting users switch between light and dark modes. The `sx` rules adapt accordingly — as shown with the conditional `".mui-dark .main"` style.

## Navigation progress

Set `pending="main"` while replacing the main content. The outgoing view stays mounted but hidden and cannot receive focus. Put section controls in `main_sidebar` to keep them available. Use `pending="section"` to hide those controls too, for example when leaving Data. The header, rail and page drawers stay available in either case. Set `pending=None` to reveal the new view or cancel a navigation.

The progress bar replaces the header busy indicator immediately. Changing from one pending scope to the other keeps the timers running. After `pending_delay` (300 ms by default), a spinner and a loading label appear. After `pending_slow_delay` (15 seconds from the start), `pending_slow` replaces the label if supplied. You can include a Retry button and handle it like any other button. Neither indicator animates when the browser requests reduced motion.

Click Tables to simulate a slow query. The context manager restores the previous state even if the query fails.


```python
import asyncio

open_tables = pn.ui.Button(label="Tables", width=160)
page = pn.ui.Page(
    title="Data",
    main_sidebar=[open_tables],
    main=["## Sources"],
    pending_slow=["Still loading tables."],
    pending_slow_delay=1000,
    height=350,
)

async def show_tables(event):
    with open_tables.param.update(disabled=True), page.param.update(pending="main"):
        await asyncio.sleep(3)  # Simulate a query.
        page.main = ["## Tables\n\n- Customers\n- Orders"]

open_tables.on_click(show_tables)
page
```

### Starting progress in the browser

If your router knows a click will navigate, it can start progress without waiting for Python. From an element inside the page, dispatch a bubbling, composed `pmui-pending` event. Set `detail` to `"main"` or `"section"` to override the nearest Page's scope locally. The next change to `pending` from Python releases the override. If Python leaves `pending` unchanged, for example when cancelling a navigation, send `null` to restore the Python value. The app decides which request is current.

```js
function showPending(element, scope) {
  element.dispatchEvent(new CustomEvent("pmui-pending", {
    bubbles: true, composed: true, detail: scope
  }))
}
```

### Configuring the page loader

The `Page` component renders into a `template`, which, by default, includes a loading spinner. This loading spinner can be overridden with a custom template, e.g. below we define a custom loader generated with [loading.io](https://loading.io):


```python
template = """
{% extends "base.html" %}

{% block loader_css %}
@keyframes ldio-yzaezf3dcmj-1 {
    0% { transform: rotate(0deg) }
   50% { transform: rotate(-45deg) }
  100% { transform: rotate(0deg) }
}
@keyframes ldio-yzaezf3dcmj-2 {
    0% { transform: rotate(180deg) }
   50% { transform: rotate(225deg) }
  100% { transform: rotate(180deg) }
}
.ldio-yzaezf3dcmj > div:nth-child(2) {
  transform: translate(-15px,0);
}
.ldio-yzaezf3dcmj > div:nth-child(2) div {
  position: absolute;
  top: 40px;
  left: 40px;
  width: 120px;
  height: 60px;
  border-radius: 120px 120px 0 0;
  background: #fee547;
  animation: ldio-yzaezf3dcmj-1 1s linear infinite;
  transform-origin: 60px 60px
}
.ldio-yzaezf3dcmj > div:nth-child(2) div:nth-child(2) {
  animation: ldio-yzaezf3dcmj-2 1s linear infinite
}
.ldio-yzaezf3dcmj > div:nth-child(2) div:nth-child(3) {
  transform: rotate(-90deg);
  animation: none;
}@keyframes ldio-yzaezf3dcmj-3 {
    0% { transform: translate(190px,0); opacity: 0 }
   20% { opacity: 1 }
  100% { transform: translate(70px,0); opacity: 1 }
}
.ldio-yzaezf3dcmj > div:nth-child(1) {
  display: block;
}
.ldio-yzaezf3dcmj > div:nth-child(1) div {
  position: absolute;
  top: 92px;
  left: -8px;
  width: 16px;
  height: 16px;
  border-radius: 50%;
  background: #000000;
  animation: ldio-yzaezf3dcmj-3 1s linear infinite
}
.ldio-yzaezf3dcmj > div:nth-child(1) div:nth-child(1) { animation-delay: -0.67s }
.ldio-yzaezf3dcmj > div:nth-child(1) div:nth-child(2) { animation-delay: -0.33s }
.ldio-yzaezf3dcmj > div:nth-child(1) div:nth-child(3) { animation-delay: 0s }
.loadingio-spinner-bean-eater-2by998twmg8 {
  width: 200px;
  height: 200px;
  display: inline-block;
  overflow: hidden;
  background: #ffffff;
}
.ldio-yzaezf3dcmj {
  width: 100%;
  height: 100%;
  position: relative;
  transform: translateZ(0) scale(1);
  backface-visibility: hidden;
  transform-origin: 0 0; /* see note above */
}
.ldio-yzaezf3dcmj div { box-sizing: content-box; }

.loading {
  position: fixed;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  top: 0;
  right: 0;
  bottom: 0;
  left: 0;
  z-index: 1050;
  height: 100%;
  width: 100%;
  background-color: rgba(0, 0, 0, 0.6);
  font-size: 1.5rem;
  color: #ffffff;

  -webkit-animation: fadein 0.5s; /* Safari, Chrome and Opera > 12.1 */
     -moz-animation: fadein 0.5s; /* Firefox < 16 */
      -ms-animation: fadein 0.5s; /* Internet Explorer */
       -o-animation: fadein 0.5s; /* Opera < 12.1 */
          animation: fadein 0.5s;
}
{% endblock %}

{% block loader %}
<div class="loading" id="loader">
  <div class="loadingio-spinner-bean-eater-2by998twmg8">
    <div class="ldio-yzaezf3dcmj">
      <div><div></div><div></div><div></div></div><div><div></div><div></div><div></div></div>
    </div>
  </div>
</div>
{% endblock %}

{% block loader_script %}
<!--  Ordinarily this would hide the loader --!>
{% endblock %}
"""

Page(template=template).preview()
```

:::note
Above we overrode the `loader`, `loader_css` and `loader_script` block. The `loader_script` is responsible for hiding the element with `id="loader"`, ensuring that once the page is fully loaded the loading screen is hidden. Ordinarily you would only override the `loader` and `loader_css` blocks.
:::

## Live Page Helpers

On a `Page` served full-page (with `.servable()`), several browser-level properties update live from Python without reloading. A `Page` rendered inline, like the one below in a notebook or on this docs site, leaves the browser tab alone, so here only the breakpoint readout responds:

- Updating **`title`** updates both the header title and `document.title`.
- Updating **`favicon`** or **`apple_touch_icon`** replaces the `<link>` tag in `<head>` (accepting a file path, URL or data URI). Setting them to `None` falls back to the `meta` icons, or removes the tag when `meta` sets none.
- Setting **`leave_confirmation=True`** asks the browser to confirm before closing, reloading or navigating away from the page (useful while a form or editor has unsaved changes).
- Reading or watching **`breakpoint`** reports the active Material UI viewport breakpoint (`'xs'`, `'sm'`, `'md'`, `'lg'` or `'xl'`) as the window resizes.


```python
import panel_material_ui as pmui

helper_page = Page(title="My App", height=240)
bp_text = pmui.Typography(
    pn.bind(lambda bp: f"Current breakpoint: {bp or 'pending'}", helper_page.param.breakpoint)
)
guard = pmui.Switch.from_param(
    helper_page.param.leave_confirmation, label="Prompt before leaving"
)
helper_page.main = [pmui.Column(bp_text, guard)]
helper_page
```

### Controls

The `Page` exposes a number of options which can be changed from both Python and Javascript. Try out the effect of these parameters interactively:


```python
control_page = Page()
control_page.main = [control_page.controls(jslink=True)]
control_page
```
