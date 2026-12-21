```python
import panel as pn
import panel_material_ui as pmui

pn.extension()
```

The `CommandPalette` widget renders a search field trigger that opens a keyboard-driven command palette dialog (`⌘K` on macOS, `Ctrl+K` on Windows/Linux) with client-side fuzzy search, grouped commands, and optional standalone application keyboard shortcuts.

Only one palette per page should keep the global `shortcut`. Every palette on a page listens for it, so set `shortcut=None` on the others, as the examples below do for all but the one with standalone shortcuts.

#### Item Structure

Each entry in `items` may be a string or a dictionary with the following keys:

- **`label`** (`str`, required): Primary display text of the command.
- **`id`** (`str`, optional): Command identifier preserved on `value` and validated on selection.
- **`description`** (`str`, optional): Secondary text shown below the label and included in search.
- **`icon`** (`str`, optional): Material icon name or SVG string displayed beside the command.
- **`shortcut`** (`list | str`, optional): Shortcut chips shown on the right, e.g. `["Mod", "S"]` or `"Mod+S"`, or alternatives such as `["Mod+Shift+Z", "Ctrl+Y"]`.
- **`group`** (`str`, optional): Section heading under which the command is grouped (groups appear in first-seen order).
- **`disabled`** (`bool`, optional): Disables the command and skips it during keyboard navigation.
- **`keywords`** (`str | list[str]`, optional): Extra search terms matched during fuzzy search.
- **`hint`** (`str`, optional): Subtle right-aligned text shown when `shortcut` is not set.

Any extra keys on an item dictionary are kept in Python and passed through on `value` and `on_click` callbacks without being sent to the browser.

#### Shortcut Structure

Each entry in `shortcuts` is a dictionary with:

- **`keys`** (`list | str`, required): Key chord such as `["Mod", "S"]`, `"Mod+Shift+Z"`, or `"R"`, or a list of alternative chords such as `["Mod+Shift+Z", "Ctrl+Y"]`. `"Mod"` maps to Command on macOS and Control on Windows/Linux.
- **`label`** (`str`, required): Human-readable description shown in the shortcuts panel.
- **`id`** (`str`, optional): When set, pressing the shortcut globally (outside text inputs and dialogs) invokes `on_shortcut` and per-id callbacks in Python. Omit `id` for display-only entries.
- **`group`** (`str`, optional): Section heading in the shortcuts panel.
- **`disabled`** (`bool`, optional): Temporarily disables the shortcut without removing it from the list.
- **`allow_in_input`** (`bool`, optional): Allows the shortcut to fire while focused inside a text input.

#### Parameters:

For details on other options for customizing the component see the [customization guides](https://panel-material-ui.holoviz.org/customization/index.html).

##### Core

- **`disabled`** (`bool`): Whether the trigger, palette, and shortcuts are disabled.
- **`items`** (`list`): Command entries shown in the palette.
- **`open`** (`bool`): Whether the command palette dialog is currently open.
- **`shortcut`** (`list[str] | str | None`, default=`["Mod", "K"]`): Global shortcut toggling the palette.
- **`shortcuts`** (`list`): Standalone application keyboard shortcuts.
- **`value`** (`dict | str | None`): Most recently selected command item.

##### Display

- **`compact`** (`bool`, default=`False`): Render the trigger as an icon button instead of a search field.
- **`empty_text`** (`str`): Message shown when no commands match the query.
- **`help_shortcut`** (`str | None`, default=`"?"`): Shortcut opening the keyboard shortcuts reference view when `shortcuts` is non-empty.
- **`max_results_per_group`** (`int | None`): Optional cap on matching commands displayed per group.
- **`locale_text`** (`dict`): Overrides for the palette's fixed text (`"Commands"`, `"to navigate"`, ...), keyed as in `panel_material_ui.widgets.command_palette.LOCALE_TEXT`, e.g. to translate it.
- **`placeholder`** (`str`): Placeholder text in the trigger and search input.
- **`query_icon`** (`str | None`, default=`"search"`): Icon of the query item.
- **`query_label`** (`str | None`): When set, the typed query is also offered as an item, `'<query_label>: "<query>"'`, which runs `on_query` callbacks with the query.
- **`show_shortcuts`** (`bool`, default=`True`): Whether to display the shortcuts column beside results.
- **`show_trigger`** (`bool`, default=`True`): Whether to render the trigger button.

##### Styling

- **`color`** (`str`): Theme accent color for active highlights and focus rings.
- **`size`** (`str`, default=`"medium"`): Visual size of the trigger (`"small"`, `"medium"`, or `"large"`).
- **`sx`** (`dict`): Component-level styling API.
- **`theme_config`** (`dict`): Theming API.

---

### Basic Usage

Pass grouped commands via `items` and handle selections with `on_click` or by watching `value`. Click the search field or press `⌘K` / `Ctrl+K` to open the palette:


```python
commands = [
    {"id": "nav:home", "label": "Home", "description": "Return to workspace overview", "icon": "home", "group": "Navigation"},
    {"id": "nav:data", "label": "Data catalog", "description": "Browse tables and metrics", "icon": "storage", "group": "Navigation"},
    {"id": "act:save", "label": "Save changes", "description": "Persist current edits", "icon": "save", "group": "Actions", "shortcut": ["Mod", "S"]},
    {"id": "act:theme", "label": "Toggle dark mode", "description": "Switch light and dark themes", "icon": "dark_mode", "group": "Actions", "keywords": ["appearance", "palette"]},
    {"id": "act:delete", "label": "Delete workspace", "description": "Requires admin permission", "icon": "delete", "group": "Actions", "disabled": True},
]

palette = pmui.CommandPalette(
    items=commands,
    placeholder="Search commands...",
    width=360,
)

palette
```

### Standalone Keyboard Shortcuts

Declare shortcuts in `shortcuts` or call `register_shortcut` to bind global keyboard shortcuts directly to Python callbacks. Shortcuts with an `id` fire `on_shortcut` (and any callback passed to `register_shortcut`), while entries without an `id` appear in the reference column as documentation. A shortcut's `keys` may list alternative chords that all trigger it. Pressing `?` outside text inputs opens the shortcuts reference view. This palette keeps the global `⌘K` / `Ctrl+K` shortcut, so it is listed in the reference column.


```python
log = pmui.Typography("Press a command or shortcut.")

shortcut_palette = pmui.CommandPalette(
    items=commands,
    shortcuts=[
        {"label": "Open command palette", "keys": ["Mod", "K"], "group": "General"},
        {"id": "refresh", "label": "Refresh data", "keys": ["R"], "group": "Viewing"},
    ],
    on_click=lambda item: setattr(log, "object", f"Ran command: **{item['label']}**"),
    on_shortcut=lambda sc: setattr(log, "object", f"Triggered shortcut: **{sc['label']}**"),
    width=360,
)
shortcut_palette.register_shortcut("Mod+S", "Save changes", id="save", group="Editing")
shortcut_palette.register_shortcut(["Mod+Shift+Z", "Ctrl+Y"], "Redo", id="redo", group="Editing")

pmui.Column(shortcut_palette, log)
```

### Compact and Triggerless Modes

Use `compact=True` to render an icon button in tight toolbars, or `show_trigger=False` for a keyboard-only palette opened via its global shortcut or by setting `open=True`:


```python
compact_palette = pmui.CommandPalette(items=commands, compact=True, shortcut=None)
open_btn = pmui.Button(
    label="Open palette",
    icon="search",
    on_click=lambda _: setattr(compact_palette, "open", True),
)

pmui.Row(compact_palette, open_btn)
```

### Lazy Loading with `on_open`

Pass an `on_open` callback to populate or refresh `items` only when the user opens the palette:


```python
lazy_palette = pmui.CommandPalette(
    on_open=lambda: [
        {"id": "sync", "label": "Sync now", "icon": "sync", "group": "Dynamic"},
        {"id": "export", "label": "Export report", "icon": "download", "group": "Dynamic"},
    ],
    placeholder="Open to load commands...",
    shortcut=None,
    width=360,
)

lazy_palette
```

### Offering the Query Itself

Set `query_label` to also offer whatever the user typed as an item, for example to search a catalog or ask an assistant. The item comes first when nothing matches or the query has three or more words, and last otherwise. Choosing it calls `on_query` with the query instead of `on_click`:


```python
query_log = pmui.Typography("Type a question and press Enter.")

query_palette = pmui.CommandPalette(
    items=commands,
    query_label="Ask the assistant",
    query_icon="auto_awesome",
    on_query=lambda query: setattr(query_log, "object", f"Asked: **{query}**"),
    shortcut=None,
    width=360,
)

pmui.Column(query_palette, query_log)
```

### Disabled and Loading

Like other widgets, `CommandPalette` supports `disabled` and `loading` states:


```python
pmui.Row(
    pmui.CommandPalette(items=commands, disabled=True, shortcut=None, width=260),
    pmui.CommandPalette(items=commands, loading=True, shortcut=None, width=260),
)
```

### Example: Interactive Command Log

Bind `value` to react to whichever command the user selects:


```python
app_palette = pmui.CommandPalette(items=commands, shortcut=None, width=360)

def describe_selection(item):
    if not item:
        return "No command selected yet."
    return f"Selected **{item['label']}** (`{item.get('id', '')}`)"

pmui.Column(
    app_palette,
    pn.bind(describe_selection, app_palette),
)
```

### API Reference

#### Parameters


```python
pmui.CommandPalette(items=commands, shortcut=None).api(jslink=True)
```

### References

Discover more on using widgets to add interactivity to your applications in the [how-to guides on interactivity](https://panel.holoviz.org/how_to/interactivity/index.html).

Learn [how to set up callbacks and (JS-)links between parameters](https://panel.holoviz.org/how_to/links/index.html) or [how to use them as part of declarative UIs with Param](https://panel.holoviz.org/how_to/param/index.html).
