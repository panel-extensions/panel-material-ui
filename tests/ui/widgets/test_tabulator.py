import base64
import datetime as dt
import os

import pytest

pytest.importorskip('playwright')
pd = pytest.importorskip('pandas')

import panel as pn
from packaging.version import Version
from panel.tests.util import serve_component, wait_until
from playwright.sync_api import expect

from panel_material_ui.layout import Column, Tabs
from panel_material_ui.template import Page
from panel_material_ui.widgets import Button

pytestmark = pytest.mark.ui

# Set to a directory to keep a screenshot of every example for visual review.
SCREENSHOTS = os.environ.get('PMUI_TABULATOR_SCREENSHOTS')

ROWS = [
    ("Roscoe Wind Farm", "TX", "Mitsubishi", 627, 781.5, 2008, "Operating"),
    ("Horse Hollow", "TX", "GE", 421, 735.5, 2006, "Operating"),
    ("Capricorn Ridge", "TX", "Siemens", 407, 662.5, 2007, "Operating"),
    ("Fowler Ridge", "IN", "Vestas", 355, 600.0, 2009, "Operating"),
    ("Sweetwater", "TX", "GE", 392, 585.3, 2005, "Operating"),
    ("Buffalo Gap", "TX", "Vestas", 155, 523.3, 2006, "Operating"),
    ("Panther Creek", "TX", "GE", 305, 458.0, 2008, "Operating"),
    ("Meadow Lake", "IN", "Vestas", 414, 801.3, 2009, "Operating"),
    ("Traverse", "OK", "GE", 356, 998.0, 2022, "Operating"),
    ("Sundance", "OK", "GE", 90, 199.0, 2021, "Planned"),
    ("Highland", "IA", "Siemens", 214, 502.0, 2015, "Operating"),
    ("Rippey", "IA", "Gamesa", 40, 50.0, 2012, "Retired"),
    ("Pomeroy", "IA", "Siemens", 286, 286.0, 2007, "Operating"),
    ("Shepherds Flat", "OR", "GE", 338, 845.0, 2012, "Operating"),
]


def farms():
    df = pd.DataFrame(ROWS, columns=["project", "state", "manufacturer", "turbines", "capacity_mw", "online", "status"])
    df["share"] = (df.capacity_mw / df.capacity_mw.max()).round(2)
    df["active"] = df.status == "Operating"
    df["commissioned"] = [dt.date(y, 1 + i % 12, 1 + (i * 7) % 28) for i, y in enumerate(df.online)]
    df["notes"] = [
        "Repowered in 2019 with longer blades; curtailment during spring maintenance is scheduled with the grid operator."
        if i % 3 == 0 else "Owned by NextEra." for i in range(len(df))
    ]
    return df


DF = farms()
ICON = "<span class=\"material-icons\" style=\"font-size: 20px\">{}</span>"
NUMERIC = {c: 'right' for c in ("turbines", "capacity_mw", "online", "share")}


def table(data=DF, classes=(), **kw):
    params = dict(
        sizing_mode='stretch_width', theme_classes=list(classes),
        header_align={c: a for c, a in NUMERIC.items() if c in data.columns},
    )
    return pn.widgets.Tabulator(data, **dict(params, **kw))


EXAMPLES = {
    'pagination': lambda: table(pagination='local', page_size=10, show_index=False),
    'filters': lambda: table(
        DF[["project", "state", "manufacturer", "online", "capacity_mw"]],
        header_filters={
            "project": {"type": "input", "func": "like", "placeholder": "Filter project"},
            "state": {"type": "list", "valuesLookup": True, "placeholder": "Any state"},
            "online": {"type": "number", "func": ">=", "placeholder": "From year"},
        },
        show_index=False,
    ),
    'selection': lambda: table(
        DF.head(6)[["project", "state", "turbines"]], selectable='checkbox', selection=[1, 3], show_index=False,
    ),
    'editors': lambda: table(
        DF.head(6)[["project", "state", "capacity_mw", "active"]],
        editors={"state": {"type": "list", "values": sorted(DF.state.unique())}, "active": {"type": "tickCross"}},
        formatters={"active": {"type": "tickCross", "crossElement": False}},
        show_index=False,
    ),
    'grouping': lambda: table(DF[["project", "state", "capacity_mw"]], groupby=["state"], show_index=False),
    'frozen': lambda: table(DF.head(6), frozen_columns=["project"], show_index=False, width=500, sizing_mode='fixed'),
    'rowcontent': lambda: table(
        DF.head(4)[["project", "state"]],
        row_content=lambda r: pn.pane.Markdown(f"**{r.project}**", margin=0), expanded=[1], show_index=False,
    ),
    'actions': lambda: table(
        DF.head(4)[["project", "state"]],
        buttons={"open": ICON.format("open_in_new"), "delete": ICON.format("delete_outline")}, show_index=False,
    ),
    'sorters': lambda: table(
        DF.head(6)[["project", "capacity_mw", "share"]], sorters=[{"field": "capacity_mw", "dir": "desc"}],
        formatters={"share": {"type": "progress", "max": 1}}, show_index=False,
    ),
    'longtext': lambda: table(
        DF.head(3)[["project", "notes"]], widths={"notes": 300}, show_index=False, classes=['pmui-wrap'],
    ),
    'empty': lambda: table(DF.head(0)[["project", "state"]], show_index=False, height=160,
                           configuration={'placeholder': 'No rows'}),
    'loading': lambda: table(DF.head(3)[["project", "state"]], loading=True, show_index=False),
    'index': lambda: table(DF.head(4)[["project", "state"]]),
    'density': lambda: pn.Column(*(
        table(DF.head(3)[["project", "state"]], show_index=False, classes=[cls] if cls else [])
        for cls in ('pmui-compact', None, 'pmui-comfortable')
    ), sizing_mode='stretch_width'),
}

LIGHT = {'text': 'rgba(0, 0, 0, 0.87)', 'divider': 'rgba(0, 0, 0, 0.12)'}
DARK = {'text': 'rgb(255, 255, 255)', 'divider': 'rgba(255, 255, 255, 0.12)'}

# Resolves a CSS value inside the table's shadow root, so expected colours follow
# the active MUI palette instead of being hard-coded per theme.
RESOLVE = """(el, [prop, value]) => {
  const probe = document.createElement('div')
  probe.style.setProperty(prop, value)
  el.appendChild(probe)
  const out = getComputedStyle(probe).getPropertyValue(prop)
  probe.remove()
  return out
}"""


def css(locator, prop, pseudo=None):
    return locator.evaluate(
        '(el, [prop, pseudo]) => getComputedStyle(el, pseudo).getPropertyValue(prop)', [prop, pseudo]
    )


def resolve(locator, prop, value):
    return locator.evaluate(RESOLVE, [prop, value])


def serve(page, obj, dark=False, width=1200):
    page.set_viewport_size({'width': width, 'height': 900})
    serve_component(page, Page(main=[obj], dark_theme=dark))
    tab = page.locator('.pnx-tabulator').first
    expect(tab).to_be_visible()
    return tab


def assert_base(tab, colors, row_height=40):
    assert css(tab, 'border-top-width') == '1px'
    assert css(tab, 'border-top-color') == colors['divider']
    assert css(tab, 'border-top-left-radius') == '4px'
    assert css(tab, 'background-color') == 'rgba(0, 0, 0, 0)'
    assert css(tab, 'font-size') == '14px'
    assert css(tab, 'font-variant-numeric') == 'tabular-nums'
    title = tab.locator('.tabulator-col-title').first
    assert css(title, 'font-weight') == '500'
    assert css(title, 'text-transform') == 'none'
    assert css(title, 'font-size') == '14px'
    rows = tab.locator('.tabulator-row:not(.tabulator-group):not(.tabulator-selected)')
    if rows.count():
        row = rows.first
        assert css(row, 'color') == colors['text']
        assert css(row, 'border-bottom-color') == colors['divider']
        if rows.count() > 1:
            assert css(rows.nth(1), 'background-color') == css(rows.nth(0), 'background-color') == 'rgba(0, 0, 0, 0)'
        assert row.bounding_box()['height'] == row_height


def screenshot(page, name, dark):
    if SCREENSHOTS:
        os.makedirs(SCREENSHOTS, exist_ok=True)
        page.screenshot(path=os.path.join(SCREENSHOTS, f'{name}-{"dark" if dark else "light"}.png'), full_page=True)


@pytest.fixture(params=[False, True], ids=['light', 'dark'])
def dark(request):
    return request.param


def colors(dark):
    return DARK if dark else LIGHT


def test_tabulator_example_pagination(page, dark):
    tab = serve(page, EXAMPLES['pagination'](), dark)
    assert_base(tab, colors(dark))
    footer = tab.locator('.tabulator-footer')
    assert css(footer, 'background-color') == 'rgba(0, 0, 0, 0)'
    assert css(footer, 'border-top-color') == colors(dark)['divider']
    expect(tab.locator('.tabulator-pages')).to_be_hidden()
    nxt = tab.locator('.tabulator-page[data-page="next"]')
    assert css(nxt, 'border-top-left-radius') == '50%'
    assert nxt.bounding_box()['width'] == 40
    nxt.click()
    expect(tab.locator('.tabulator-row').first).to_contain_text('Highland')
    screenshot(page, 'pagination', dark)


# Bounding box of the pixels that differ from the top-left pixel of a PNG, in
# image pixels; decoded in the browser so the tests need no imaging library.
INK = """async ([b64]) => {
  const img = await createImageBitmap(await (await fetch('data:image/png;base64,' + b64)).blob())
  const canvas = new OffscreenCanvas(img.width, img.height)
  const ctx = canvas.getContext('2d')
  ctx.drawImage(img, 0, 0)
  const d = ctx.getImageData(0, 0, img.width, img.height).data
  let x0 = Infinity, y0 = Infinity, x1 = -1, y1 = -1
  for (let y = 0; y < img.height; y++) {
    for (let x = 0; x < img.width; x++) {
      const i = (y * img.width + x) * 4
      if (Math.abs(d[i] - d[0]) + Math.abs(d[i + 1] - d[1]) + Math.abs(d[i + 2] - d[2]) > 24) {
        x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y)
      }
    }
  }
  return {width: img.width, height: img.height, x0, x1, y0, y1}
}"""

PAGER = ['first', 'prev', 'next', 'last']


def ink_offset(page, locator, scale=2):
    """Offset of the ink's centre from the element's centre, in CSS pixels."""
    ink = page.evaluate(INK, [base64.b64encode(locator.screenshot()).decode()])
    assert ink['x1'] >= 0, 'no ink found'
    return (
        ((ink['x0'] + ink['x1'] + 1) / 2 - ink['width'] / 2) / scale,
        ((ink['y0'] + ink['y1'] + 1) / 2 - ink['height'] / 2) / scale,
    )


@pytest.fixture
def hidpi_page(new_context):
    return new_context(device_scale_factor=2, viewport={'width': 1200, 'height': 900}).new_page()


@pytest.mark.parametrize('pagination', ['local', 'remote'])
def test_tabulator_pager_glyphs_are_centred(hidpi_page, dark, pagination):
    page = hidpi_page
    widget = table(pagination=pagination, page_size=5, page_size_options=[5, 10], show_index=False)
    serve_component(page, Page(main=[widget], dark_theme=dark))
    tab = page.locator('.pnx-tabulator').first
    counter = tab.locator('.tabulator-page-counter')
    expect(counter).to_have_text('1–5 of 14')
    tab.locator('.tabulator-page[data-page="next"]').click()
    expect(counter).to_have_text('6–10 of 14')
    page.mouse.move(0, 0)

    footer = tab.locator('.tabulator-footer')
    box = footer.bounding_box()
    top = footer.evaluate('el => el.clientTop')
    middle = box['y'] + top + (box['height'] - top) / 2
    select = tab.locator('.tabulator-page-size').bounding_box()
    count = counter.bounding_box()
    assert select['x'] + select['width'] <= count['x']
    for name in PAGER:
        button = tab.locator(f'.tabulator-page[data-page="{name}"]')
        expect(button).to_be_enabled()
        bb = button.bounding_box()
        assert (bb['width'], bb['height']) == (40, 40)
        assert abs(bb['y'] + bb['height'] / 2 - middle) <= 0.5, name
        assert count['x'] + count['width'] <= bb['x']
        dx, dy = ink_offset(page, button)
        assert abs(dx) <= 0.5 and abs(dy) <= 0.5, (name, dx, dy)
    if SCREENSHOTS:
        os.makedirs(SCREENSHOTS, exist_ok=True)
        page.screenshot(
            path=os.path.join(SCREENSHOTS, f'pager-{pagination}-{"dark" if dark else "light"}.png'),
            clip={'x': box['x'] + box['width'] - 600, 'y': box['y'] - 4, 'width': 600, 'height': box['height'] + 8},
        )


@pytest.mark.parametrize('pagination', ['local', 'remote'])
def test_tabulator_pager_counter_without_page_size_options(page, pagination):
    tab = serve(page, table(pagination=pagination, page_size=5, show_index=False))
    expect(tab.locator('.tabulator-row')).to_have_count(5)
    counter = tab.locator('.tabulator-page-counter')
    if not counter.count():
        pytest.skip('This Panel renders the page counter only with page_size_options')
    expect(counter).to_have_text('1–5 of 14')
    tab.locator('.tabulator-page[data-page="last"]').click()
    expect(counter).to_have_text('11–14 of 14')
    expect(tab.locator('.tabulator-page-size')).to_have_count(0)


def test_tabulator_numbered_pages_are_centred(page):
    tab = serve(page, table(pagination='local', page_size=3, show_index=False, classes=['pmui-numbered-pages']))
    pages = tab.locator('.tabulator-pages .tabulator-page')
    expect(pages.first).to_have_text('1')
    active = tab.locator('.tabulator-pages .tabulator-page.active')
    bb = active.bounding_box()
    text = active.evaluate(
        'el => { const r = document.createRange(); r.selectNodeContents(el); const b = r.getBoundingClientRect(); '
        'return {x: b.x, y: b.y, width: b.width, height: b.height} }'
    )
    assert abs(text['y'] + text['height'] / 2 - (bb['y'] + bb['height'] / 2)) <= 0.5
    assert abs(text['x'] + text['width'] / 2 - (bb['x'] + bb['width'] / 2)) <= 0.5


def test_tabulator_example_filters(page, dark):
    tab = serve(page, EXAMPLES['filters'](), dark)
    assert_base(tab, colors(dark))
    field = tab.locator('.tabulator-header-filter input').first
    assert css(field, 'height') == '32px'
    assert css(field, 'border-top-left-radius') == '4px'
    assert css(field, 'background-color') == 'rgba(0, 0, 0, 0)'
    field.press_sequentially('Ridge')
    expect(tab.locator('.tabulator-row')).to_have_count(2)
    assert css(field, 'border-top-color') == resolve(tab, 'color', 'var(--pmui-primary)')
    screenshot(page, 'filters', dark)


def test_tabulator_example_selection(page, dark):
    tab = serve(page, EXAMPLES['selection'](), dark)
    assert_base(tab, colors(dark))
    selected = tab.locator('.tabulator-row.tabulator-selected')
    expect(selected).to_have_count(2)
    assert css(selected.first, 'background-color') == resolve(tab, 'background-color', 'var(--pmui-selected)')
    assert css(selected.first, 'color') == colors(dark)['text']
    box = tab.locator('.tabulator-row input[type="checkbox"]').first
    assert css(box, 'appearance') == 'none'
    assert box.bounding_box()['width'] == 18
    checked = selected.first.locator('input[type="checkbox"]')
    assert css(checked, 'background-color') == resolve(tab, 'background-color', 'var(--pmui-primary)')
    screenshot(page, 'selection', dark)


def test_tabulator_example_editors(page, dark):
    tab = serve(page, EXAMPLES['editors'](), dark)
    assert_base(tab, colors(dark))
    assert css(tab.locator('.tabulator-cell[tabulator-field="active"] svg path').first, 'fill') == \
        resolve(tab, 'color', 'var(--pmui-success)')
    cell = tab.locator('.tabulator-row').nth(1).locator('.tabulator-cell[tabulator-field="state"]')
    cell.click()
    wait_until(lambda: 'tabulator-editing' in (cell.get_attribute('class') or ''), page)
    assert css(cell, 'outline-width') == '2px'
    assert css(cell, 'outline-color') == resolve(tab, 'color', 'var(--pmui-primary)')
    popup = page.locator('.tabulator-popup-container')
    expect(popup).to_be_visible()
    assert css(popup, 'background-color') == resolve(tab, 'background-color', 'var(--pmui-paper)')
    item = popup.locator('.tabulator-edit-list-item').first
    assert item.bounding_box()['height'] >= 36
    screenshot(page, 'editors', dark)


def test_tabulator_example_grouping(page, dark):
    tab = serve(page, EXAMPLES['grouping'](), dark)
    assert_base(tab, colors(dark))
    group = tab.locator('.tabulator-row.tabulator-group').first
    assert css(group, 'background-color') == resolve(tab, 'background-color', 'var(--pmui-hover)')
    assert css(group, 'font-weight') == '500'
    arrow = group.locator('.tabulator-arrow')
    assert 'rotate' in arrow.evaluate('el => el.style.transform') or css(arrow, 'transform') != 'none'
    screenshot(page, 'grouping', dark)


def test_tabulator_example_frozen(page, dark):
    tab = serve(page, EXAMPLES['frozen'](), dark)
    assert_base(tab, colors(dark))
    frozen = tab.locator('.tabulator-row .tabulator-cell.tabulator-frozen[tabulator-field="project"]').first
    assert css(frozen, 'background-color') == resolve(tab, 'background-color', 'var(--pmui-paper)')
    assert css(frozen, 'box-shadow') != 'none'
    assert css(frozen, 'border-right-color') == colors(dark)['divider']
    screenshot(page, 'frozen', dark)


def test_tabulator_example_rowcontent(page, dark):
    tab = serve(page, EXAMPLES['rowcontent'](), dark)
    assert_base(tab, colors(dark))
    toggle = tab.locator('.tabulator-row').first.locator('.tabulator-cell.tabulator-frozen-left')
    assert css(toggle, 'font-size') == '0px'
    assert css(toggle, 'width', '::before') == '20px'
    content = tab.locator('.row-content')
    expect(content).to_have_count(1)
    assert css(content, 'border-top-style') == 'dashed'
    assert css(content, 'color') == resolve(tab, 'color', 'var(--pmui-text-secondary)')
    expanded = tab.locator('.tabulator-row').nth(1).locator('.tabulator-cell.tabulator-frozen-left')
    assert css(expanded, 'transform', '::before') != 'none'
    screenshot(page, 'rowcontent', dark)


def test_tabulator_example_actions(page, dark):
    tab = serve(page, EXAMPLES['actions'](), dark)
    assert_base(tab, colors(dark))
    button = tab.locator('.tabulator-row').first.locator('.tabulator-cell:not([tabulator-field]) > span').first
    expect(button).to_be_visible()
    box = button.bounding_box()
    assert (box['width'], box['height']) == (30, 30)
    assert css(button, 'border-top-left-radius') == '50%'
    screenshot(page, 'actions', dark)


def test_tabulator_example_sorters(page, dark):
    tab = serve(page, EXAMPLES['sorters'](), dark)
    assert_base(tab, colors(dark))
    sorted_col = tab.locator('.tabulator-col[tabulator-field="capacity_mw"]')
    # The arrow fades in.
    wait_until(lambda: css(sorted_col.locator('.tabulator-arrow'), 'opacity') == '1', page)
    other = tab.locator('.tabulator-col[tabulator-field="project"] .tabulator-arrow')
    assert css(other, 'opacity') == '0'
    bar = tab.locator('.tabulator-cell[tabulator-field="share"] [data-max]').first
    assert css(bar, 'background-color') == resolve(tab, 'background-color', 'var(--pmui-primary)')
    numeric = sorted_col.locator('.tabulator-col-title-holder')
    assert css(numeric, 'flex-direction') == 'row-reverse'
    screenshot(page, 'sorters', dark)


def test_tabulator_example_longtext(page, dark):
    tab = serve(page, EXAMPLES['longtext'](), dark)
    assert_base(tab, colors(dark), row_height=tab.locator('.tabulator-row').first.bounding_box()['height'])
    cell = tab.locator('.tabulator-cell[tabulator-field="notes"]').first
    assert css(cell, 'white-space') == 'normal'
    assert tab.locator('.tabulator-row').first.bounding_box()['height'] > 40
    screenshot(page, 'longtext', dark)


def test_tabulator_example_empty(page, dark):
    tab = serve(page, EXAMPLES['empty'](), dark)
    assert_base(tab, colors(dark))
    placeholder = tab.locator('.tabulator-placeholder-contents')
    expect(placeholder).to_have_text('No rows')
    assert css(placeholder, 'color') == resolve(tab, 'color', 'var(--pmui-text-secondary)')
    screenshot(page, 'empty', dark)


def test_tabulator_example_loading(page, dark):
    tab = serve(page, EXAMPLES['loading'](), dark)
    assert_base(tab, colors(dark))
    assert css(tab.locator('.tabulator-tableholder'), 'opacity') == '0.5'
    assert css(tab.locator('.tabulator-header'), 'height', '::after') == '4px'
    screenshot(page, 'loading', dark)


def test_tabulator_example_index(page, dark):
    tab = serve(page, EXAMPLES['index'](), dark)
    assert_base(tab, colors(dark))
    screenshot(page, 'index', dark)


def test_tabulator_example_density(page, dark):
    serve(page, EXAMPLES['density'](), dark)
    tabs = page.locator('.pnx-tabulator')
    expect(tabs).to_have_count(3)
    for i, height in enumerate((32, 40, 52)):
        assert_base(tabs.nth(i), colors(dark), row_height=height)
    screenshot(page, 'density', dark)


@pytest.mark.parametrize('cls', ['pmui-compact', None, 'pmui-comfortable'])
def test_tabulator_host_row_height_overrides_density(page, cls):
    tab = serve(page, table(
        DF.head(3)[["project", "state"]], show_index=False, classes=[cls] if cls else [],
        stylesheets=[':host { --pmui-row-height: 36px; }'],
    ))
    assert_base(tab, colors(False), row_height=36)


def test_tabulator_phone_pager(page):
    tab = serve(page, EXAMPLES['pagination'](), width=390)
    expect(tab.locator('.tabulator-page[data-page="first"]')).to_be_hidden()
    expect(tab.locator('.tabulator-page[data-page="next"]')).to_be_visible()
    cell = tab.locator('.tabulator-row .tabulator-cell').first
    assert css(cell, 'padding-left') == '8px'


def test_tabulator_hover_is_action_hover(page):
    tab = serve(page, EXAMPLES['index']())
    row = tab.locator('.tabulator-row').nth(2)
    row.hover()
    wait_until(lambda: css(row, 'background-color') == resolve(tab, 'background-color', 'var(--pmui-hover)'), page)
    assert css(row, 'color') == LIGHT['text']


def test_tabulator_click_selects_row_tinted(page):
    tab = serve(page, EXAMPLES['index']())
    row = tab.locator('.tabulator-row').first
    row.locator('.tabulator-cell').nth(1).click()
    wait_until(lambda: 'tabulator-selected' in (row.get_attribute('class') or ''), page)
    page.mouse.move(0, 0)
    wait_until(lambda: css(row, 'background-color') == resolve(tab, 'background-color', 'var(--pmui-selected)'), page)
    assert css(row, 'color') == LIGHT['text']


# The cases below check that the theme reaches the table however it is rendered.

DF_SMALL = pd.DataFrame({'project': ['a', 'b', 'c'], 'capacity_mw': [1.5, 2.5, 3.0]})


def assert_themed(page, colors=LIGHT):
    tab = page.locator('.pnx-tabulator').first
    expect(tab.locator('.tabulator-row').first).to_be_visible()
    assert_base(tab, colors)
    return tab


@pytest.mark.parametrize('container', [
    lambda t: t,
    lambda t: pn.Column(t),
    lambda t: Column(t),
    lambda t: pn.Row(Button(label='x'), t),
    lambda t: Tabs(('A', 'a'), ('B', t), active=1),
], ids=['bare', 'panel-column', 'pmui-column', 'panel-row', 'pmui-tabs'])
def test_tabulator_theme_applies_without_page(page, container):
    serve_component(page, container(pn.widgets.Tabulator(DF_SMALL)))
    assert_themed(page)


def test_tabulator_theme_applies_to_table_added_later(page):
    col = pn.Column('Start')
    serve_component(page, col)
    page.wait_for_timeout(300)
    col.append(pn.widgets.Tabulator(DF_SMALL))
    assert_themed(page)


def test_tabulator_content_sized_table_keeps_its_width(page):
    serve_component(page, pn.Row(pn.widgets.Tabulator(DF_SMALL)))
    tab = assert_themed(page)
    assert tab.bounding_box()['width'] > 100


def test_tabulator_theme_follows_dark_toggle(page):
    serve_component(page, Page(main=[pn.widgets.Tabulator(DF_SMALL)]))
    assert_themed(page, LIGHT)
    page.get_by_label('Toggle theme').click()
    tab = page.locator('.pnx-tabulator').first
    wait_until(lambda: css(tab, 'border-top-color') == DARK['divider'], page)
    assert_themed(page, DARK)


def test_tabulator_explicit_theme_is_not_restyled(page):
    serve_component(page, pn.Column(pn.widgets.Tabulator(DF_SMALL, theme='bootstrap')))
    tab = page.locator('.pnx-tabulator').first
    expect(tab.locator('.tabulator-row').first).to_be_visible()
    assert css(tab.locator('.tabulator-col-title').first, 'font-weight') == '700'


def test_tabulator_user_stylesheet_overrides_theme_tokens(page):
    serve_component(page, pn.Column(pn.widgets.Tabulator(
        DF_SMALL, stylesheets=[':host { --pmui-row-height: 36px; }']
    )))
    tab = page.locator('.pnx-tabulator').first
    expect(tab.locator('.tabulator-row').first).to_be_visible()
    assert tab.locator('.tabulator-row').first.bounding_box()['height'] == 36


def test_tabulator_theme_survives_stylesheets_change(page):
    table = pn.widgets.Tabulator(DF_SMALL)
    serve_component(page, pn.Column(table))
    assert_themed(page)
    table.stylesheets = [':host { outline: 1px solid red; }']
    tab = page.locator('.pnx-tabulator').first
    wait_until(lambda: tab.evaluate('el => getComputedStyle(el.getRootNode().host).outlineStyle') == 'solid', page)
    assert_themed(page)


@pytest.mark.xfail(
    Version(pn.__version__) < Version('1.12.0b0'),
    reason='Panel drops design stylesheets when Tabulator.theme changes after render until 1.12 (holoviz/panel#9232)',
    strict=True,
)
def test_tabulator_theme_survives_theme_change(page):
    table = pn.widgets.Tabulator(DF_SMALL)
    serve_component(page, pn.Column(table))
    assert_themed(page)
    table.theme = 'default'
    page.wait_for_timeout(500)
    assert_themed(page)


def test_tabulator_pager_buttons_keep_their_size_in_a_narrow_table(page):
    tab = serve(page, table(pagination='local', page_size=5, page_size_options=[5, 10], show_index=False, width=220, sizing_mode='fixed'))
    for name in ('prev', 'next'):
        bb = tab.locator(f'.tabulator-page[data-page="{name}"]').bounding_box()
        assert (bb['width'], bb['height']) == (40, 40), name
