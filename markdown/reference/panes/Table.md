```python
import panel as pn
import panel_material_ui as pmui

pn.extension()
```

The `Table` displays rows of data as a Material UI table. Every row lives in the browser, so it suits up to a few thousand rows; for large data use Panel's [`Tabulator`](https://panel.holoviz.org/reference/widgets/Tabulator.html). Search, sorting, paging and selection all run in the browser, and the cells can be more than text: chips, icons, avatars, status dots, switches, editable tags, links, buttons, a per-row action menu, or any Panel component.

The `Table` is a pane: its `object` holds the rows, as a list of dicts or a data frame, and they are sent to the browser once. Typing in the search box, sorting and paging don't make a round trip to Python; Python only hears about what the user does with a row: a menu item, a button, a link, a switch or tags edit, a row click and the selection.

:::{note} Scope
Every row lives in the browser, so the `Table` suits tables of up to a few thousand rows, such as the lists of an admin page or a catalog. For large data, server-side pagination, editing cells in place, filters per column or frozen columns, use Panel's [`Tabulator`](https://panel.holoviz.org/reference/widgets/Tabulator.html), which panel-material-ui styles to match (see [Style Tabulator Tables](https://panel-material-ui.holoviz.org/how_to/style_tabulator.html)).
:::

#### Parameters:

For details on other options for customizing the component see the [customization guides](https://panel-material-ui.holoviz.org/customization/index.html).

##### Core

* **`object`** (list[dict] | pd.DataFrame): The rows, one dict each keyed by the column keys, or a DataFrame. It is the first argument, and setting it shows the new rows.
* **`columns`** (list[dict]): The columns, each with a `key`, `label`, `kind`, `width`, `align`, `hide_below`, `max_width`, `sortable` and `searchable`. Empty shows every key of the rows.
* **`row_key`** (str): The key of the rows' unique ids, `"id"` by default. The rows of a DataFrame without such a column are identified by their index.
* **`label_key`** (str): The key of the rows' names, used in the accessible labels of their checkbox and action menu.
* **`show_index`** (bool): Whether to show the index of a DataFrame as a column.
* **`search`** (str): What the rows are searched for; updated as the user types.
* **`sort`** (list): The column key and direction (`"asc"` or `"desc"`), or empty.
* **`page`** (int): The current page, from 0.
* **`page_size`** (int | None): Rows per page, or None to show all rows.
* **`selection`** (list): The ids of the selected rows.

##### Behavior

* **`searchable`** (bool): Whether to show a search box.
* **`selectable`** (bool): Whether rows have a selection checkbox.
* **`clickable`** (bool): Whether clicking a row calls the `on_click` callbacks.
* **`loading`** (bool): Shows a progress bar under the header, and says so while there are no rows.

##### Display

* **`density`** (str): How much vertical space each row takes: `"compact"`, `"standard"` (default) or `"comfortable"`.
* **`max_column_width`** (int | None): The widest, in px, a text column without a `width` shows its text, 320 by default; longer text wraps. `None` lets such a column grow to its longest value on one line.
* **`size`** (str): The size of the controls in the table: `"small"` (default) or `"medium"`.
* **`variant`** (str): `"outlined"` (default), `"elevation"` or `"flat"`.
* **`toolbar`** (Viewable): A component above the header.
* **`footer`** (Viewable): A component below the rows and pager.
* **`row_class`** (str): The CSS class of each row, which also gets the class suffixed with the row's id.

##### Text

* **`empty`** (str): What an empty table says.
* **`search_placeholder`** (str): The placeholder and label of the search box.
* **`locale_text`** (dict): Overrides for any other text the table shows or reads out, e.g. to translate it.

##### Styling

- **`sx`** (dict): Component level styling API for advanced customization
- **`theme_config`** (dict): Theming API for consistent design system integration

#### Methods

* **`on_action(callback)`**: Calls `callback(row_id, action)` when a menu item, button or link is clicked.
* **`on_click(callback)`**: Calls `callback(row_id)` when a row is clicked; needs `clickable=True`.
* **`on_edit(callback)`**: Calls `callback(row_id, key, value)` when a switch or tags cell changes.
* **`reset_edits()`**: Shows the rows' own values again in the switch and tags cells, after an `on_edit` callback refused an edit.

The callbacks may be coroutine functions.

___

### Basic Usage

Without `columns` the table shows every key of the rows, with numbers right-aligned and dates formatted for the browser's locale:


```python
pmui.Table([
    {"id": 1, "name": "Ada Lovelace", "born": "1815-12-10", "papers": 3},
    {"id": 2, "name": "Grace Hopper", "born": "1906-12-09", "papers": 42},
    {"id": 3, "name": "Alan Turing", "born": "1912-06-23", "papers": 17},
])
```

### DataFrames

A data frame works the same way: the column kinds follow the dtypes. Any frame or series [narwhals](https://narwhals-dev.github.io/narwhals/) supports will do, such as pandas, polars or pyarrow, and a lazy frame is collected. A pandas index identifies the rows (set `show_index=True` to show it too); other frames are identified by their `row_key` column, or else by position.

```python
import polars as pl

pmui.Table(pl.read_parquet("turbines.parquet"), searchable=True)
```

`Table` applies to frames just below Panel's own `DataFrame` pane, so `pn.panel(df)` keeps rendering an HTML table; create a `Table` explicitly to get this one. `pn.panel` never picks `Table` for a lazy frame, such as a polars `LazyFrame` or a DuckDB relation, as that would run the whole query; `Table(lazy)` collects it when you ask for it.


```python
import pandas as pd

df = pd.DataFrame({
    "project": ["Alta Wind", "Shepherds Flat", "Roscoe", "Horse Hollow", "Capricorn Ridge"],
    "state": ["CA", "OR", "TX", "TX", "TX"],
    "capacity_mw": [1548.0, 845.0, 781.5, 735.5, 662.5],
    "online": pd.to_datetime(["2010-01-01", "2012-09-22", "2009-10-01", "2006-01-01", "2008-01-01"]),
})

pmui.Table(df, searchable=True, sort=["capacity_mw", "desc"])
```

### Columns

Each column is a dict with a `key` into the rows and a `label`. The `width` is either fixed (`"64px"`) or a share of the rest (`"2fr"`), and a column with `hide_below` is left out when the table is narrower than that many pixels. A text, person, link or plain-text slot column without a `width` shows its text at most `max_column_width` (320px by default) wide, so a long value can't stretch the table, and longer text wraps onto more lines; the column's own `max_width` overrides that (`None` for no cap), and text without a cap stays on one line with an ellipsis, as numbers and dates always do. The `kind` says how a cell is rendered:

| kind | value |
|---|---|
| `text` | a string, or `{"text", "secondary", "mono", "muted", "badges", "icon", "bar", "tone", "title"}` |
| `number`, `date` | a value, or `{"value", "text", "secondary"}` that shows *text* and sorts by *value* |
| `chip` | a label, `{"label", "tone", "title"}` or a list of them |
| `icons` | Material icon names or `{"icon", "label", "title", "tone", "off"}` |
| `person` | a name, or `{"name", "color", "secondary"}`, with an avatar |
| `status` | `{"tone", "text", "title"}`, a coloured dot and its text |
| `switch` | a bool or `{"value", "disabled", "title"}`, editable |
| `tags` | `{"value", "options", "fixed", "disabled", "placeholder"}`, editable |
| `button` | `{"icon", "action", "title", "color", "disabled"}` |
| `link` | like `text`, plus an `action` |
| `actions` | a list of menu items `{"label", "icon", "action", "disabled"}` |
| `slot` | a Panel component |

Tones are `primary`, `success`, `warning`, `error` and, for chips, `outlined`; they take their colours from the theme, so they follow the palette and dark mode.


```python
people = pmui.Table(
    [
        {
            "id": "ada", "name": {"name": "Ada Lovelace", "secondary": "ada@example.com"},
            "role": {"label": "Admin", "tone": "primary"}, "status": {"tone": "success", "text": "Active"},
            "access": [{"icon": "dashboard", "label": 12, "title": "12 dashboards"}, "functions"],
            "groups": {"value": ["analysts"], "options": ["analysts", "engineering", "finance"]},
            "notify": True,
            "menu": [{"label": "Open", "icon": "open_in_new", "action": "open"},
                     {"label": "Remove", "icon": "delete", "action": "remove"}],
        },
        {
            "id": "alan", "name": "Alan Turing",
            "role": "Viewer", "status": {"tone": "warning", "text": "Invited", "title": "Sent yesterday"},
            "access": [{"icon": "dashboard", "label": 2}, {"icon": "functions", "off": True}],
            "groups": {"value": [], "fixed": ["everyone"], "options": ["analysts", "engineering"]},
            "notify": {"value": False, "disabled": True, "title": "Set by the admin"},
            "menu": [{"label": "Open", "icon": "open_in_new", "action": "open"},
                     {"label": "Remove", "icon": "delete", "action": "remove", "disabled": True}],
        },
    ],
    columns=[
        {"key": "name", "label": "Person", "kind": "person", "width": "2fr"},
        {"key": "role", "label": "Role", "kind": "chip", "width": "1fr"},
        {"key": "status", "label": "Status", "kind": "status", "width": "1fr", "hide_below": 700},
        {"key": "access", "label": "Uses", "kind": "icons", "width": "1fr", "sortable": False},
        {"key": "groups", "label": "Groups", "kind": "tags", "width": "2fr"},
        {"key": "notify", "label": "Notify", "kind": "switch", "width": "72px"},
        {"key": "menu", "label": "", "kind": "actions", "width": "48px"},
    ],
    label_key="id",
)
people
```

### Search, Sort and Pages

`searchable=True` adds a search box that matches every word typed against the searchable cells, plus a row's hidden `"_search"` text. Clicking a header sorts up, then down, then not at all; a cell may carry `"sort"` to sort by something other than what it shows. `page_size` splits the rows into pages. The `search`, `sort` and `page` parameters follow the browser and can be set from Python:


```python
products = pmui.Table(
    [{"id": i, "product": f"Product {i:03d}", "price": round(3.5 * i % 97, 2), "_search": "sale" if i % 5 == 0 else ""} for i in range(120)],
    columns=[
        {"key": "product", "label": "Product", "width": "2fr"},
        {"key": "price", "label": "Price", "kind": "number", "width": "1fr"},
    ],
    searchable=True,
    page_size=10,
)

pn.Column(products, pn.pane.Str(products.param.search), pn.pane.Str(products.param.sort), pn.pane.Str(products.param.page))
```

### Selection, Clicks, Actions and Edits

`selectable=True` adds a checkbox to each row and one to the header that selects the rows on the page; `selection` holds their ids. `selection` only ever holds the ids of rows in the table, and a search drops the rows it hides from it, so an action on the selection normally reaches only rows the user can see.

`on_click`, `on_action` and `on_edit` register callbacks with the row's id. A switch or tags cell shows an edit as soon as it is made; when a callback refuses one without changing the rows, `reset_edits()` shows the rows' own values again:


```python
log = pmui.Typography("Click a row, a menu item or a switch.")

def on_action(row, action):
    log.object = f"{action} {row}"

def on_edit(row, key, value):
    if row == "alan" and key == "groups":
        log.object = f"{row} may not change {key}"
        people.reset_edits()
    else:
        log.object = f"{row}: {key} = {value}"

people.on_action(on_action)
people.on_edit(on_edit)
people.on_click(lambda row: setattr(log, "object", f"clicked {row}"))
people.param.update(clickable=True, selectable=True)

pn.Column(people, log, pn.pane.Str(people.param.selection))
```

### Components in Cells

A `slot` column renders any Panel component in its cells. Clicks inside it don't count as row clicks:


```python
pmui.Table(
    [
        {"id": n, "name": n, "trend": pmui.LinearProgress(value=v, sizing_mode="stretch_width"), "run": pmui.Button(label="Run", size="small")}
        for n, v in [("ingest", 80), ("transform", 45), ("publish", 10)]
    ],
    columns=[
        {"key": "name", "label": "Job", "width": "1fr"},
        {"key": "trend", "label": "Progress", "kind": "slot", "width": "2fr"},
        {"key": "run", "label": "", "kind": "slot", "width": "96px"},
    ],
)
```

### Empty and Loading

An empty table says `empty`; while `loading` it shows a progress bar under the header and says so until rows arrive:


```python
pn.Row(
    pmui.Table(columns=[{"key": "name", "label": "Name"}], empty="No people yet. Invite someone to start.", margin=5),
    pmui.Table(columns=[{"key": "name", "label": "Name"}], loading=True, margin=5),
)
```

### Toolbar and Footer

`toolbar` and `footer` put any component above the header and below the pager, e.g. buttons acting on the selection:


```python
pmui.Table(
    df,
    toolbar=pmui.Row(pmui.Button(label="Add", icon="add", variant="text"), pmui.Button(label="Export", icon="download", variant="text")),
    footer=pmui.Typography("Source: USWTDB", variant="caption", margin=(8, 12)),
)
```

### Text and Translation

All the text the table shows or reads out to screen readers can be replaced. `empty` and `search_placeholder` are parameters of their own; `locale_text` overrides the rest, with placeholders in braces filled in by the browser:


```python
from panel_material_ui.pane.table import LOCALE_TEXT

LOCALE_TEXT
```


```python
pmui.Table(
    df,
    searchable=True,
    page_size=2,
    search_placeholder="Suchen",
    empty="Keine Zeilen.",
    locale_text={
        "no_match": 'Keine Treffer für "{query}".',
        "clear_search": "Suche löschen",
        "displayed_rows": "{from}–{to} von {count}",
        "previous_page": "Vorherige Seite",
        "next_page": "Nächste Seite",
    },
)
```

### Styling

`density` sets the row height, `size` the size of the controls in the cells and `variant` whether the table sits in an outlined box, on raised paper or directly on the page. `sx` styles the table's root, and the table's parts carry class names to target: `pmui-table-header`, `pmui-table-row`, `pmui-cell-<key>`, `pmui-table-pager` and so on:


```python
pn.Column(
    pmui.Table(df, density="compact", variant="flat", margin=5),
    pmui.Table(df, density="comfortable", variant="elevation", size="medium", margin=5),
    pmui.Table(df, sx={"& .pmui-table-header": {"bgcolor": "primary.main", "color": "primary.contrastText"}}, margin=5),
)
```


```python

```
