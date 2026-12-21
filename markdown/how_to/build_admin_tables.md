# Build Admin Tables

[`Table`](https://panel-material-ui.holoviz.org/reference/panes/Table.html) is made for the lists of an application: the people with access, the data sources, the saved dashboards. Each row is a record with a few rich cells and a menu of things to do with it. This guide builds such a list, wires its actions to Python, refuses an edit, and translates its text.

## `Table` or `Tabulator`?

The two cover different ground:

- **`Table`** sends every row to the browser once. Search, sorting, paging and selection run there, without a round trip, and cells can be chips, avatars, status dots, switches, tags, links, buttons, an action menu or any Panel component. Python hears only about actions. It suits up to a few thousand rows.
- **Panel's [`Tabulator`](https://panel.holoviz.org/reference/widgets/Tabulator.html)** is a data grid: it pages and filters on the server for large data, edits cells in place, filters per column, freezes and groups columns and streams or patches rows. panel-material-ui gives it a matching Material look; see [Style Tabulator Tables](style_tabulator.md).

Reach for `Table` when a row is an object with actions, and for `Tabulator` when the table is the data.

## A list of data sources

Keep the records in Python and turn each into a row: the cell values say what to show, and the columns say how.

```{pyodide}
import panel as pn
import panel_material_ui as pmui

pn.extension()

SOURCES = {
    "warehouse": {"kind": "Snowflake", "tables": 214, "owner": "Ada Lovelace", "ok": True, "shared": True},
    "events": {"kind": "DuckDB", "tables": 12, "owner": "Alan Turing", "ok": False, "shared": False},
    "crm": {"kind": "PostgreSQL", "tables": 48, "owner": "Grace Hopper", "ok": True, "shared": True},
}

def row(name, source):
    return {
        "id": name,
        "name": {"text": name, "secondary": source["kind"], "icon": "storage"},
        "tables": source["tables"],
        "owner": source["owner"],
        "health": {"tone": "success", "text": "Connected"} if source["ok"] else {"tone": "error", "text": "Failing", "title": "Last check timed out"},
        "shared": source["shared"],
        "menu": [
            {"label": "Open", "icon": "open_in_new", "action": "open"},
            {"label": "Test connection", "icon": "network_check", "action": "test"},
            {"label": "Remove", "icon": "delete", "action": "remove"},
        ],
    }

table = pmui.Table(
    [row(name, source) for name, source in SOURCES.items()],
    columns=[
        {"key": "name", "label": "Source", "width": "2fr"},
        {"key": "tables", "label": "Tables", "kind": "number", "width": "1fr"},
        {"key": "owner", "label": "Owner", "kind": "person", "width": "2fr", "hide_below": 640},
        {"key": "health", "label": "Health", "kind": "status", "width": "1fr"},
        {"key": "shared", "label": "Shared", "kind": "switch", "width": "80px"},
        {"key": "menu", "label": "", "kind": "actions", "width": "48px"},
    ],
    label_key="id",
    searchable=True,
    search_placeholder="Search sources",
    empty="No sources yet. Connect one to start.",
)
table
```

`label_key` names each row in the accessible labels of its checkbox and menu ("More actions for crm"), and `hide_below` drops the owner column on narrow screens.

## Act on rows

`on_action` receives the row's id and the menu item's `action`; `on_edit` the row's id, the column key and the new value. Update the records and send the rows again:

```{pyodide}
status = pmui.Typography()

def refresh():
    table.object = [row(name, source) for name, source in SOURCES.items()]

def on_action(name, action):
    if action == "remove":
        SOURCES.pop(name)
        refresh()
    status.object = f"{action}: {name}"

EDITABLE = {"shared"}

def on_edit(name, key, value):
    if key not in EDITABLE:
        return
    if not SOURCES[name]["ok"]:
        status.object = f"Fix {name} before sharing it."
        table.reset_edits()
        return
    SOURCES[name][key] = value
    refresh()

table.on_action(on_action)
table.on_edit(on_edit)

pn.Column(table, status)
```

A switch moves as soon as it is clicked. When the callback refuses the change and the rows stay the same, `reset_edits()` puts the switch back.

The table checks every message from the browser against the current rows and columns before a callback sees it: the row must exist, an action must be one of that row's enabled menu items, buttons or links, and an edit must be a `True` or `False` for an enabled switch or a list of tags for an enabled tags cell. A crafted message can still name any row and any of those, so write the callbacks as you would any handler of user input: `on_edit` above only writes the keys it knows to be editable rather than whatever key arrives.

## Bulk actions on a selection

With `selectable=True`, `selection` holds the ids of the checked rows. A `toolbar` above the header is a natural place for the buttons that act on them:

```{pyodide}
remove = pmui.Button(label="Remove selected", icon="delete", variant="text", disabled=True)

def on_selection(event):
    remove.disabled = not event.new

def on_remove(_):
    for name in table.selection:
        SOURCES.pop(name, None)
    table.selection = []
    refresh()

table.param.watch(on_selection, "selection")
remove.on_click(on_remove)
table.param.update(selectable=True, toolbar=remove)
table
```

The selection only ever holds the ids of rows in the table, and in the browser a search drops the rows it hides from it, so a bulk action normally reaches only the rows the user can see. Which rows a search hides is decided in the browser, though, so if a user must not act on some rows, leave them out of the table or check them in the callback.

## Translate the table

`empty` and `search_placeholder` are parameters; `locale_text` replaces any other text the table shows or reads out. Placeholders in braces are filled in by the browser:

```python
pmui.Table(
    rows,
    columns=columns,
    search_placeholder="Quellen suchen",
    empty="Noch keine Quellen.",
    locale_text={
        "no_match": 'Keine Treffer für "{query}".',
        "clear_search": "Suche löschen",
        "select_page": "Zeilen dieser Seite auswählen",
        "select_row": "{label} auswählen",
        "row_actions": "Weitere Aktionen für {label}",
        "displayed_rows": "{from}–{to} von {count}",
        "previous_page": "Vorherige Seite",
        "next_page": "Nächste Seite",
        "loading": "Wird geladen…",
    },
)
```

`panel_material_ui.pane.table.LOCALE_TEXT` lists every key with its English default.
