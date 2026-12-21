import re

import pytest

pytest.importorskip("playwright")

import pandas as pd
import panel as pn
from panel.tests.util import serve_component, wait_until
from playwright.sync_api import expect

import panel_material_ui as pmui
from panel_material_ui.pane import Table

pytestmark = pytest.mark.ui

COLUMNS = [
    {"key": "name", "label": "Asset", "width": "2fr"},
    {"key": "owner", "label": "Owner", "width": "1fr", "kind": "person"},
    {"key": "versions", "label": "Versions", "width": "1fr", "kind": "number"},
    {"key": "on", "label": "On", "width": "64px", "kind": "switch"},
    {"key": "menu", "label": "", "width": "40px", "kind": "actions"},
]


def _rows(n=30):
    return [
        {
            "id": f"r{i}",
            "name": {"text": f"Dashboard {i:02d}", "secondary": "wind" if i % 3 == 0 else "solar"},
            "owner": f"user{i % 4}",
            "versions": (i * 7) % 13,
            "on": i % 2 == 0,
            "menu": [
                {"label": "Open", "icon": "open_in_new", "action": "open"},
                {"label": "Delete", "icon": "delete", "action": "delete", "disabled": i == 1},
            ],
        }
        for i in range(n)
    ]


def _serve(page, rows=None, **params):
    table = Table(_rows() if rows is None else rows, columns=COLUMNS, label_key="id", **params)
    events = []
    table.on_action(lambda row, action: events.append(("action", row, action)))
    table.on_click(lambda row: events.append(("click", row)))
    table.on_edit(lambda row, key, value: events.append(("edit", row, key, value)))
    serve_component(page, pmui.Page(main=[table]))
    expect(page.locator(".pmui-table-row").first).to_be_visible()
    return table, events


def _names(page):
    return page.locator(".pmui-table-row .pmui-cell-name .pmui-main").all_inner_texts()


def test_search_filters_in_the_browser_and_syncs_the_query(page):
    table, _ = _serve(page, searchable=True)

    page.locator(".pmui-table-search input").fill("wind")

    expect(page.locator(".pmui-table-row")).to_have_count(10)
    wait_until(lambda: table.search == "wind", page)
    page.locator(".pmui-table-search input").fill("dashboard 07")
    expect(page.locator(".pmui-table-row")).to_have_count(1)
    page.locator(".pmui-table-search input").fill("nothing like it")
    expect(page.locator(".pmui-table-empty")).to_have_text('Nothing matches "nothing like it".')


def test_clicking_a_header_sorts_up_then_down_then_not(page):
    table, _ = _serve(page)
    header = page.locator(".pmui-table-head-versions .MuiTableSortLabel-root")

    header.click()
    wait_until(lambda: table.sort == ["versions", "asc"], page)
    values = page.locator(".pmui-table-row .pmui-cell-versions").all_inner_texts()
    assert [int(v) for v in values] == sorted(int(v) for v in values)

    header.click()
    wait_until(lambda: table.sort == ["versions", "desc"], page)
    values = page.locator(".pmui-table-row .pmui-cell-versions").all_inner_texts()
    assert [int(v) for v in values] == sorted((int(v) for v in values), reverse=True)

    header.click()
    wait_until(lambda: table.sort == [], page)
    expect(page.locator(".pmui-table-row").first).to_contain_text("Dashboard 00")


def test_sorting_from_python_reorders_the_rows(page):
    table, _ = _serve(page)

    table.sort = ["name", "desc"]

    expect(page.locator(".pmui-table-row").first).to_contain_text("Dashboard 29")


def test_pages_hold_page_size_rows_and_search_goes_back_to_the_first(page):
    table, _ = _serve(page, page_size=10, searchable=True)

    expect(page.locator(".pmui-table-row")).to_have_count(10)
    expect(page.locator(".pmui-table-pager")).to_contain_text(re.compile(r"1\D10 of 30"))
    page.locator(".pmui-table-pager [aria-label='Go to next page']").click()
    expect(page.locator(".pmui-table-row").first).to_contain_text("Dashboard 10")
    wait_until(lambda: table.page == 1, page)

    page.locator(".pmui-table-search input").fill("dashboard 2")
    wait_until(lambda: table.page == 0, page)
    expect(page.locator(".pmui-table-row")).to_have_count(10)


def test_a_menu_item_calls_on_action_with_the_row(page):
    _, events = _serve(page)

    page.locator(".pmui-table-row-r1 .pmui-table-menu").click()
    expect(page.locator(".pmui-table-menu-item-delete")).to_have_attribute("aria-disabled", "true")
    page.locator(".pmui-table-menu-item-open").click()

    wait_until(lambda: events == [("action", "r1", "open")], page)


def test_clicking_a_row_calls_on_click_but_not_from_its_controls(page):
    _, events = _serve(page, clickable=True)

    page.locator(".pmui-table-row-r2 .pmui-cell-name").click()
    wait_until(lambda: events == [("click", "r2")], page)

    page.locator(".pmui-table-row-r3 .MuiSwitch-input").click()
    wait_until(lambda: events[-1] == ("edit", "r3", "on", True), page)
    assert [e for e in events if e[0] == "click"] == [("click", "r2")]


@pytest.mark.filterwarnings("ignore:out of range integer may result in loss of precision")
def test_large_row_ids_stay_distinct_for_clicks_selection_edits_and_actions(page):
    rows = _rows(2)
    rows[0]["id"], rows[1]["id"] = 2**53, 2**53 + 1
    table, events = _serve(page, rows, clickable=True, selectable=True)

    for i in (1, 0):
        key = str(rows[i]["id"])
        row = page.locator(".pmui-table-row").nth(i)
        row.locator(".pmui-cell-name").click()
        wait_until(lambda: len(events) == 1, page)
        assert events == [("click", key)]
        checkbox = row.get_by_label(f"Select {key}")
        checkbox.check()
        expect(page.locator(".pmui-table-row.pmui-selected")).to_have_count(1)
        wait_until(lambda: table.selection == [key], page)
        checkbox.uncheck()
        wait_until(lambda: not table.selection, page)
        row.locator(".MuiSwitch-input").click()
        wait_until(lambda: len(events) == 2, page)
        assert events[-1] == ("edit", key, "on", not rows[i]["on"])
        row.locator(".pmui-table-menu").click()
        page.locator(".pmui-table-menu-item-open").click()
        wait_until(lambda: len(events) == 3, page)
        assert events[-1] == ("action", key, "open")
        events.clear()


def test_selecting_rows_and_the_page(page):
    table, _ = _serve(page, selectable=True, page_size=10)

    page.get_by_label("Select r4", exact=True).check()
    wait_until(lambda: table.selection == ["r4"], page)
    page.get_by_label("Select the rows on this page").check()
    wait_until(lambda: len(table.selection) == 10, page)

    table.selection = []
    expect(page.locator(".pmui-table-row.pmui-selected")).to_have_count(0)


def test_a_search_drops_the_rows_it_hides_from_the_selection(page):
    table, _ = _serve(page, searchable=True, selectable=True)

    page.get_by_label("Select r0", exact=True).check()
    page.get_by_label("Select r1", exact=True).check()
    wait_until(lambda: sorted(table.selection) == ["r0", "r1"], page)

    page.locator(".pmui-table-search input").fill("wind")
    wait_until(lambda: table.selection == ["r0"], page)

    page.locator(".pmui-table-search input").fill("")
    expect(page.locator(".pmui-table-row")).to_have_count(30)
    expect(page.locator(".pmui-table-row.pmui-selected")).to_have_count(1)
    assert table.selection == ["r0"]


def test_a_refused_switch_edit_snaps_back(page):
    table, events = _serve(page)
    table.on_edit(lambda *_args: table.reset_edits())
    switch = page.locator(".pmui-table-row-r3 .MuiSwitch-input")
    expect(switch).not_to_be_checked()

    switch.click()

    wait_until(lambda: events == [("edit", "r3", "on", True)], page)
    expect(switch).not_to_be_checked()


def test_the_table_marks_its_roles_and_sort(page):
    table, _ = _serve(page)
    expect(page.locator(".pmui-table[role=table]")).to_have_count(1)
    head = page.locator(".pmui-table-head-versions")
    expect(head).to_have_attribute("aria-sort", "none")

    table.sort = ["versions", "desc"]

    expect(head).to_have_attribute("aria-sort", "descending")


def test_an_empty_table_says_so(page):
    table, _ = _serve(page)

    table.object = []

    expect(page.locator(".pmui-table-empty")).to_have_text("Nothing here yet.")


def test_it_follows_the_page_into_dark_mode(page):
    _serve(page)
    row = page.locator(".pmui-table-row").first
    light = row.evaluate("el => getComputedStyle(el).color")

    page.locator('[aria-label="Toggle theme"]').click()

    wait_until(lambda: row.evaluate("el => getComputedStyle(el).color") != light, page)


def test_a_column_is_left_out_below_its_width(page):
    columns = [*COLUMNS[:2], {**COLUMNS[2], "hide_below": 700}, *COLUMNS[3:]]
    table = Table(
        _rows(3), columns=columns, label_key="id", sizing_mode="fixed", width=600
    )
    serve_component(page, pmui.Page(main=[table]))

    expect(page.locator(".pmui-table-row").first).to_be_visible()
    expect(page.locator(".pmui-table-head-versions")).to_have_count(0)
    expect(page.locator(".pmui-table-head-owner")).to_be_visible()

    table.width = 900

    expect(page.locator(".pmui-table-head-versions")).to_be_visible()


def test_icons_show_their_labels(page):
    columns = [
        {"key": "name", "label": "Table", "width": "1fr"},
        {"key": "used", "label": "Used by", "width": "1fr", "kind": "icons"},
    ]
    rows = [
        {
            "id": "t",
            "name": {"text": "orders", "secondary": "Could not read", "tone": "error"},
            "used": [
                {"icon": "dashboard", "label": 3, "title": "Fleet, Ops, Sales"},
                {"icon": "functions", "label": 1, "title": "revenue"},
            ],
        }
    ]
    serve_component(page, pmui.Page(main=[Table(rows, columns=columns)]))

    used = page.locator(".pmui-table-row .pmui-cell-used")
    expect(used).to_contain_text("3")
    expect(used.locator(".pmui-table-icon-dashboard")).to_contain_text("3")
    expect(used.locator(".pmui-table-icon-functions")).to_contain_text("1")


def test_a_dataframe_shows_its_columns_and_sorts_numbers(page):
    df = pd.DataFrame({"name": ["b", "a", "c"], "mw": [20.5, 3.0, 100.0]})
    table = Table(df)
    serve_component(page, table)

    expect(page.locator(".pmui-table-row")).to_have_count(3)
    expect(page.locator(".pmui-table-head-mw")).to_have_text("mw")
    page.locator(".pmui-table-head-mw .MuiTableSortLabel-root").click()

    expect(page.locator(".pmui-table-row .pmui-cell-name")).to_have_text(["a", "b", "c"])
    wait_until(lambda: table.sort == ["mw", "asc"], page)


def test_clicking_a_dataframe_row_reports_its_index(page):
    df = pd.DataFrame({"v": [1, 2]}, index=["x", "y"])
    table = Table(df, clickable=True)
    events = []
    table.on_click(events.append)
    serve_component(page, table)

    page.locator(".pmui-table-row-y").click()

    wait_until(lambda: events == ["y"], page)


def test_the_text_can_be_translated(page):
    table = Table(
        _rows(),
        columns=COLUMNS,
        searchable=True,
        page_size=10,
        search_placeholder="Suchen",
        locale_text={
            "no_match": 'Keine Treffer für "{query}".',
            "displayed_rows": "{from}-{to} von {count}",
            "next_page": "Nächste Seite",
        },
    )
    serve_component(page, table)

    expect(page.get_by_label("Suchen")).to_be_visible()
    expect(page.locator(".pmui-table-pager")).to_contain_text("1-10 von 30")
    page.get_by_label("Nächste Seite").click()
    wait_until(lambda: table.page == 1, page)
    page.locator(".pmui-table-search input").fill("zzz")
    expect(page.locator(".pmui-table-empty")).to_have_text('Keine Treffer für "zzz".')


def test_loading_shows_progress_and_says_so_while_empty(page):
    table = Table(columns=COLUMNS, loading=True)
    serve_component(page, table)

    expect(page.locator(".pmui-table-progress")).to_be_visible()
    expect(page.locator(".pmui-table-empty")).to_have_text("Loading…")
    expect(page.locator(".pmui-table")).to_have_attribute("aria-busy", "true")

    table.loading = False

    expect(page.locator(".pmui-table-progress")).to_have_count(0)
    expect(page.locator(".pmui-table-empty")).to_have_text("Nothing here yet.")


def test_a_slot_cell_renders_its_component(page):
    button = pmui.Button(label="Run")
    clicks = []
    button.on_click(lambda _: clicks.append(1))
    table = Table(
        [{"id": "a", "name": "A", "run": button}],
        columns=[{"key": "name", "label": "Name"}, {"key": "run", "label": "", "kind": "slot"}],
        clickable=True,
    )
    rows = []
    table.on_click(rows.append)
    serve_component(page, table)

    page.locator(".pmui-cell-run button").click()

    wait_until(lambda: clicks == [1], page)
    assert rows == []


def test_density_sets_the_row_height(page):
    table = Table(_rows(2), columns=COLUMNS[:1], density="compact")
    serve_component(page, table)
    row = page.locator(".pmui-table-row").first
    expect(row).to_be_visible()
    compact = row.bounding_box()["height"]

    table.density = "comfortable"

    wait_until(lambda: row.bounding_box()["height"] > compact + 10, page)


def test_the_flat_variant_has_no_border(page):
    table = Table(_rows(2), columns=COLUMNS[:1], variant="flat")
    serve_component(page, table)
    root = page.locator(".pmui-table")

    expect(root).to_have_css("border-top-width", "0px")

    table.variant = "outlined"

    expect(root).to_have_css("border-top-width", "1px")


def test_a_polars_frame_renders_and_sorts_dates(page):
    pl = pytest.importorskip("polars")
    import datetime as dt
    df = pl.DataFrame({
        "name": ["late", "early"],
        "built": [dt.date(2022, 3, 1), dt.date(2019, 7, 4)],
    })
    table = Table(df)
    serve_component(page, table)

    expect(page.locator(".pmui-table-row")).to_have_count(2)
    page.locator(".pmui-table-head-built .MuiTableSortLabel-root").click()

    expect(page.locator(".pmui-table-row .pmui-cell-name")).to_have_text(["early", "late"])


def test_every_row_it_is_constructed_with_renders(page):
    first = Table(_rows(2), columns=COLUMNS, label_key="id")
    table = Table(first.object + _rows(4)[2:], columns=first.columns, label_key="id", width=640)
    serve_component(page, pmui.Column(first, table))

    expect(table_rows := page.locator(".pmui-table").nth(1).locator(".pmui-table-row")).to_have_count(4)
    expect(table_rows.nth(3)).to_contain_text("Dashboard 03")


def test_setting_the_object_rerenders_the_rows(page):
    table = Table(_rows(2), columns=COLUMNS, label_key="id")
    serve_component(page, table)
    expect(page.locator(".pmui-table-row")).to_have_count(2)

    table.object = _rows(5)

    expect(page.locator(".pmui-table-row")).to_have_count(5)

    table.object = pd.DataFrame({"name": ["only"]})

    expect(page.locator(".pmui-table-row")).to_have_count(1)
    expect(page.locator(".pmui-table-row")).to_contain_text("only")


def test_a_date_shows_the_same_day_west_of_utc(browser):
    import datetime as dt
    context = browser.new_context(timezone_id="America/New_York")
    page = context.new_page()
    try:
        serve_component(page, Table(pd.DataFrame({"name": ["new year"], "day": [dt.date(2024, 1, 1)]}), columns=[
            {"key": "name", "label": "Name"},
            {"key": "day", "label": "Day", "kind": "date"},
        ]))

        cell = page.locator(".pmui-table-row .pmui-cell-day")
        expect(cell).to_contain_text("2024")
        expect(cell).to_contain_text("Jan")
        expect(cell).to_contain_text(re.compile(r"\b1\b"))
    finally:
        context.close()


def test_rows_that_are_gone_drop_out_of_the_selection(page):
    table, _ = _serve(page, selectable=True)

    page.get_by_label("Select r0", exact=True).check()
    page.get_by_label("Select r5", exact=True).check()
    wait_until(lambda: sorted(table.selection) == ["r0", "r5"], page)

    table.object = _rows(3)

    expect(page.locator(".pmui-table-row")).to_have_count(3)
    wait_until(lambda: table.selection == ["r0"], page)


TAG_COLUMNS = [
    {"key": "name", "label": "Name"},
    {"key": "tags", "label": "Tags", "width": "2fr", "kind": "tags"},
]


def _serve_tags(page):
    page.set_viewport_size({"width": 390, "height": 844})
    table = Table([{"id": "r0", "name": "Plant", "tags": {"value": [], "options": ["solar"]}}],
                  columns=TAG_COLUMNS, label_key="id")
    edits = []
    table.on_edit(lambda row, key, value: edits.append(value))
    serve_component(page, pmui.Page(main=[table]))
    field = page.locator(".pmui-table-row .pmui-cell-tags input")
    expect(field).to_be_visible()
    return field, edits


def test_a_typed_tag_is_added_when_the_field_loses_focus(page):
    field, edits = _serve_tags(page)

    field.fill("wind ")
    field.blur()
    wait_until(lambda: edits == [["wind"]], page)
    expect(page.locator(".pmui-cell-tags .MuiChip-root")).to_have_text(["wind"])
    expect(field).to_have_value("")

    field.fill("wind")
    field.blur()
    field.focus()
    field.blur()
    page.wait_for_timeout(300)
    assert edits == [["wind"]]
    expect(field).to_have_value("")


def _compose_and_enter(page, text):
    cdp = page.context.new_cdp_session(page)
    cdp.send("Input.imeSetComposition", {"text": text, "selectionStart": len(text), "selectionEnd": len(text)})
    cdp.send("Input.dispatchKeyEvent", {
        "type": "rawKeyDown", "windowsVirtualKeyCode": 229, "key": "Enter", "code": "Enter",
    })
    return cdp


@pytest.mark.parametrize("final", ["日本", "にほん"])
def test_an_ime_enter_adds_the_finished_composition_once(page, final):
    field, edits = _serve_tags(page)

    field.click()
    cdp = _compose_and_enter(page, "にほん")
    page.wait_for_timeout(200)
    assert edits == []
    cdp.send("Input.insertText", {"text": final})
    wait_until(lambda: edits == [[final]], page)
    expect(page.locator(".pmui-cell-tags .MuiChip-root")).to_have_text([final])
    field.blur()
    page.wait_for_timeout(300)
    assert edits == [[final]]


def test_an_ime_enter_commits_the_composition_on_blur(page):
    field, edits = _serve_tags(page)

    field.click()
    _compose_and_enter(page, "hydro")
    field.blur()
    wait_until(lambda: edits == [["hydro"]], page)
    page.wait_for_timeout(300)
    assert edits == [["hydro"]]
    expect(page.locator(".pmui-cell-tags .MuiChip-root")).to_have_count(1)


def test_a_keycode_229_enter_outside_a_composition_is_ignored(page):
    field, edits = _serve_tags(page)

    field.fill("wind")
    cdp = page.context.new_cdp_session(page)
    cdp.send("Input.dispatchKeyEvent", {
        "type": "rawKeyDown", "windowsVirtualKeyCode": 229, "key": "Enter", "code": "Enter",
    })
    page.wait_for_timeout(300)
    assert edits == []
    expect(field).to_have_value("wind")


@pytest.mark.parametrize("input_type", ["insertLineBreak", "insertParagraph"])
def test_a_line_break_followed_by_blur_adds_the_tag_once(page, input_type):
    field, edits = _serve_tags(page)

    field.fill("wind")
    field.evaluate("""(el, inputType) => {
        el.dispatchEvent(new InputEvent("beforeinput", {inputType, bubbles: true, cancelable: true}))
        el.blur()
    }""", input_type)
    wait_until(lambda: edits == [["wind"]], page)
    page.wait_for_timeout(300)
    assert edits == [["wind"]]
    expect(page.locator(".pmui-cell-tags .MuiChip-root")).to_have_text(["wind"])


@pytest.mark.parametrize("enter_first", [True, False])
def test_enter_and_blur_trim_and_skip_duplicates(page, enter_first):
    field, edits = _serve_tags(page)

    field.fill("   ")
    field.press("Enter")
    page.wait_for_timeout(200)
    assert edits == []

    field.fill("wind ")
    field.press("Enter") if enter_first else field.blur()
    wait_until(lambda: edits == [["wind"]], page)
    field.fill("wind")
    field.blur() if enter_first else field.press("Enter")
    page.wait_for_timeout(300)
    assert edits == [["wind"]]
    expect(page.locator(".pmui-cell-tags .MuiChip-root")).to_have_text(["wind"])



LONG_SENTENCE = (
    "Supplier concentration risk: three vendors supply most of the parts, "
    "so a delay at any one of them stalls the whole line for weeks"
)
LONG_TOKEN = "https://example.com/reports/" + "x" * 90 + "/summary.csv"
LONG_NOTE = " ".join(["The supplier missed two deliveries this quarter and the backlog is growing."] * 6)
LONG_URL = "https://example.com/" + "/".join(["reports-2026-q4-supplier-risk"] * 5)
WRAP_COLUMNS = [
    {"key": "note", "label": "Risk notes reviewed by the planning team"},
    {"key": "source", "label": "Source", "kind": "link"},
    {"key": "amount", "label": "Amount", "kind": "number"},
]
SHAPE_COLUMNS = [*WRAP_COLUMNS, {"key": "load", "label": "Load"}, {"key": "owner", "label": "Owner"}]
SHORT_ROWS = [
    {"id": "a", "note": "Late delivery", "source": {"text": "Q4 report", "action": "open"}, "amount": 12,
     "load": {"text": "45%", "bar": {"share": 0.45}}, "owner": {"text": "Ana", "secondary": "Planning", "icon": "person"}},
    {"id": "b", "note": "On time", "source": {"text": "Q3 report", "action": "open"}, "amount": 1234,
     "load": {"text": "90%", "bar": {"share": 0.9, "tone": "warning"}}, "owner": {"text": "Ben", "secondary": "Ops", "icon": "person"}},
]
CAP = 320


def _long_rows():
    return [{"id": "a", "note": LONG_NOTE, "source": {"text": LONG_URL, "action": "open"}, "amount": 12}]


def _serve_narrow(page, columns, width=360, badges=None):
    rows = [{
        "id": "a",
        "note": {"text": LONG_SENTENCE, "secondary": LONG_TOKEN, **({"badges": badges} if badges else {})},
        "source": {"text": LONG_TOKEN, "action": "open"},
        "amount": 1234567,
    }]
    table = pn.ui.Table(rows, columns=columns)
    serve_component(page, pn.ui.Column(table, width=width))
    expect(page.locator(".pmui-table-row")).to_have_count(1)
    return page.locator(".pmui-table")


def _clipped(locator):
    return locator.evaluate("el => el.scrollWidth > el.clientWidth + 1")


def _lines(locator):
    return locator.evaluate(
        "el => Math.round(el.getBoundingClientRect().height / parseFloat(getComputedStyle(el).lineHeight))"
    )


def _widths(page, row=".pmui-table-row"):
    return page.locator(f"{row} [role=cell]").evaluate_all(
        "els => els.map(el => Math.round(el.getBoundingClientRect().width))"
    )


def test_long_text_wraps_inside_a_narrow_table(page):
    table = _serve_narrow(page, WRAP_COLUMNS)
    row = page.locator(".pmui-table-row")

    for cell in (".pmui-cell-note .pmui-main", ".pmui-cell-note .pmui-secondary", ".pmui-cell-source .pmui-main"):
        text = row.locator(cell)
        assert not _clipped(text), cell
        assert _lines(text) > 1, cell
    expect(row.locator(".pmui-cell-note .pmui-main")).to_have_text(LONG_SENTENCE)
    assert _lines(row.locator(".pmui-cell-amount .pmui-main")) == 1
    head = page.locator(".pmui-table-head-note")
    assert not _clipped(head)
    assert head.evaluate(
        "el => { const r = document.createRange(); r.selectNodeContents(document.createTreeWalker(el, NodeFilter.SHOW_TEXT).nextNode()); return new Set([...r.getClientRects()].map(b => Math.round(b.top))).size }"
    ) > 1

    body = page.locator(".pmui-table-body")
    assert not _clipped(body)
    assert table.bounding_box()["width"] <= 360


def test_an_oversized_lock_badge_stays_inside_its_cell(page):
    _serve_narrow(page, WRAP_COLUMNS, badges=[{"lock": "Fixed by another team " * 4}])
    cell = page.locator(".pmui-table-row .pmui-cell-note").bounding_box()
    badge = page.locator(".pmui-table-row .pmui-lock").bounding_box()
    assert badge["x"] + badge["width"] <= cell["x"] + cell["width"] + 1
    assert not _clipped(page.locator(".pmui-table-body"))


PARENTS = {
    "column": lambda table: pn.ui.Column(table),
    "fixed-column-in-row": lambda table: pn.ui.Row(pn.ui.Column(table, sizing_mode="fixed")),
    "card": lambda table: pn.ui.Card(table, title="Notes"),
    "tabs": lambda table: pn.ui.Tabs(("Notes", table)),
    "dialog": lambda table: pn.ui.Dialog(table, open=True),
}


@pytest.mark.parametrize("sizing_mode", ["stretch_width", "fixed"])
@pytest.mark.parametrize("parent", list(PARENTS))
def test_long_text_columns_stop_at_the_cap_without_a_width_limit(page, parent, sizing_mode):
    page.set_viewport_size({"width": 1400, "height": 800})
    table = pn.ui.Table(_long_rows(), columns=WRAP_COLUMNS, sizing_mode=sizing_mode)
    serve_component(page, PARENTS[parent](table))
    expect(page.locator(".pmui-table-row")).to_have_count(1)

    box = page.locator(".pmui-table").bounding_box()
    assert box["x"] >= 0 and box["x"] + box["width"] <= 1400
    assert page.evaluate("document.documentElement.scrollWidth") <= 1400
    assert not _clipped(page.locator(".pmui-table-body"))
    for cell in (".pmui-cell-note", ".pmui-cell-source"):
        text = page.locator(f".pmui-table-row {cell} .pmui-main")
        width = round(text.bounding_box()["width"])
        # A Dialog is at most 600px wide, which makes its columns narrower.
        assert width < CAP if parent == "dialog" else width == CAP, cell
        assert not _clipped(text), cell
        assert _lines(text) > 1, cell
    expect(page.locator(".pmui-table-row .pmui-cell-note .pmui-main")).to_have_text(LONG_NOTE)


def test_a_table_sized_to_its_content_stops_growing_at_the_cap(page):
    page.set_viewport_size({"width": 1400, "height": 800})
    table = pn.ui.Table(_long_rows(), columns=WRAP_COLUMNS, sizing_mode="fixed")
    serve_component(page, pn.ui.Row(pn.ui.Column(table, sizing_mode="fixed")))
    expect(page.locator(".pmui-table-row")).to_have_count(1)

    # Three equal 1fr columns at the cap, the gaps and the padding.
    assert round(page.locator(".pmui-table").bounding_box()["width"]) <= 3 * CAP + 2 * 12 + 2 * 12 + 2


def test_short_values_look_the_same_with_and_without_the_cap(page):
    page.set_viewport_size({"width": 1400, "height": 800})
    capped = pn.ui.Table(SHORT_ROWS, columns=SHAPE_COLUMNS, width=900, css_classes=["capped"])
    uncapped = pn.ui.Table(SHORT_ROWS, columns=SHAPE_COLUMNS, width=900, max_column_width=None, css_classes=["uncapped"])
    serve_component(page, pn.ui.Column(capped, uncapped))
    expect(page.locator(".pmui-table-row")).to_have_count(4)

    tables = page.locator(".pmui-table")
    assert tables.nth(0).bounding_box()["width"] == tables.nth(1).bounding_box()["width"]
    rows = page.locator(".pmui-table-row")
    for i in range(2):
        assert _widths(page, f".pmui-table >> nth=0 >> .pmui-table-row >> nth={i}") == _widths(page, f".pmui-table >> nth=1 >> .pmui-table-row >> nth={i}")
        assert rows.nth(i).bounding_box()["height"] == rows.nth(i + 2).bounding_box()["height"]
    for main in page.locator(".pmui-table-row .pmui-main").all():
        assert _lines(main) == 1
    # Bars and link targets fill their column, whatever the cap.
    for selector in (".pmui-bar", ".pmui-table-link", ".pmui-secondary"):
        widths = page.locator(f".pmui-table >> nth=0 >> {selector}").evaluate_all("els => els.map(el => Math.round(el.getBoundingClientRect().width))")
        assert widths == page.locator(f".pmui-table >> nth=1 >> {selector}").evaluate_all("els => els.map(el => Math.round(el.getBoundingClientRect().width))")
    for key in ("load", "source"):
        cell = page.locator(f".pmui-table >> nth=0 >> .pmui-table-row >> nth=0 >> .pmui-cell-{key}")
        inner = ".pmui-bar" if key == "load" else ".pmui-table-link"
        assert round(cell.locator(inner).bounding_box()["width"]) == round(cell.bounding_box()["width"])


def test_an_explicit_column_width_beats_the_cap(page):
    page.set_viewport_size({"width": 1400, "height": 800})
    columns = [{**WRAP_COLUMNS[0], "width": "500px"}, *WRAP_COLUMNS[1:]]
    serve_component(page, pn.ui.Column(pn.ui.Table(_long_rows(), columns=columns)))
    expect(page.locator(".pmui-table-row")).to_have_count(1)

    note = page.locator(".pmui-table-row .pmui-cell-note")
    assert round(note.bounding_box()["width"]) == 500
    assert _lines(note.locator(".pmui-main")) == 1
    assert note.locator(".pmui-main").evaluate("el => getComputedStyle(el).textOverflow") == "ellipsis"
    assert round(page.locator(".pmui-table-row .pmui-cell-source .pmui-main").bounding_box()["width"]) <= CAP


def test_a_column_max_width_overrides_the_tables(page):
    page.set_viewport_size({"width": 1400, "height": 800})
    columns = [{**WRAP_COLUMNS[0], "max_width": 200}, *WRAP_COLUMNS[1:]]
    serve_component(page, pn.ui.Column(pn.ui.Table(_long_rows(), columns=columns)))
    expect(page.locator(".pmui-table-row")).to_have_count(1)

    note = page.locator(".pmui-table-row .pmui-cell-note")
    assert round(note.locator(".pmui-main").bounding_box()["width"]) == 200
    assert _lines(note.locator(".pmui-main")) > 1
    assert round(page.locator(".pmui-table-row .pmui-cell-source .pmui-main").bounding_box()["width"]) == CAP


def test_no_cap_keeps_long_text_on_one_line(page):
    page.set_viewport_size({"width": 1400, "height": 800})
    table = pn.ui.Table(_long_rows(), columns=WRAP_COLUMNS, max_column_width=None)
    serve_component(page, pn.ui.Column(table))
    expect(page.locator(".pmui-table-row")).to_have_count(1)

    note = page.locator(".pmui-table-row .pmui-cell-note")
    main = note.locator(".pmui-main")
    assert _lines(main) == 1
    assert note.bounding_box()["width"] > CAP
    assert main.evaluate("el => getComputedStyle(el).whiteSpace") == "nowrap"
    head = page.locator(".pmui-table-head-note")
    assert head.evaluate("el => getComputedStyle(el).whiteSpace") == "nowrap"
