import re

import pytest

pytest.importorskip("playwright")

from panel.tests.util import serve_component, wait_until
from playwright.sync_api import expect

from panel_material_ui.widgets import MenuButton

pytestmark = pytest.mark.ui


def test_menubutton_basic(page):
    items = ['Option 1', 'Option 2', 'Option 3']
    widget = MenuButton(items=items, label='Menu')
    serve_component(page, widget)

    # Check button exists
    button = page.locator('.MuiButtonBase-root')
    expect(button).to_have_text('Menu')

    # Click to open menu
    button.click()

    # Check menu items
    menu_items = page.locator('.MuiMenuItem-root')
    expect(menu_items).to_have_count(3)

def test_menubutton_selection(page):
    items = ['Option 1', 'Option 2', 'Option 3']
    widget = MenuButton(items=items, label='Menu')
    serve_component(page, widget)

    # Open menu and select item
    page.locator('.MuiButton-root').click()
    page.locator('.MuiMenuItem-root').nth(1).click()

    wait_until(lambda: widget.active == 1, page)
    assert widget.value == 'Option 2'

def test_menu_button_basic_functionality(page):
    widget = MenuButton(
        label='Menu Button',
        items=[
            {'label': 'Item 1'},
            {'label': 'Item 2'},
            {'label': 'Item 3'}
        ]
    )
    serve_component(page, widget)

    expect(page.locator('.MuiButton-root')).to_have_count(1)
    expect(page.locator('.MuiButton-root')).to_have_text('Menu Button')

def test_menu_button_open_close(page):
    widget = MenuButton(
        label='Menu Button',
        items=[
            {'label': 'Item 1'},
            {'label': 'Item 2'}
        ]
    )
    serve_component(page, widget)

    # Open menu
    page.locator('.MuiButton-root').click()
    expect(page.locator('.MuiMenu-root')).to_be_visible()
    expect(page.locator('.MuiMenuItem-root')).to_have_count(2)

    # Close menu by clicking outside
    page.mouse.click(0, 0)
    expect(page.locator('.MuiMenu-root')).not_to_be_visible()

def test_menu_button_item_selection(page):
    widget = MenuButton(
        label='Menu Button',
        items=[
            {'label': 'Item 1'},
            {'label': 'Item 2'}
        ]
    )
    serve_component(page, widget)

    # Open menu and select item
    page.locator('.MuiButton-root').click()
    page.locator('.MuiMenuItem-root').first.click()

    # Verify menu is closed and value is updated
    expect(page.locator('.MuiMenu-root')).not_to_be_visible()
    wait_until(lambda: widget.value == {'label': 'Item 1'}, page)

def test_menu_button_aligned_rows_and_hints(page):
    items = [
        {'label': 'Open', 'hint': 'Ctrl+O', 'href': '/open'},
        None,
        {'label': 'Delete', 'icon': 'delete', 'color': 'danger', 'hint': 'Del'},
        'Cancel',
    ]
    widget = MenuButton(label='Actions', items=items)
    serve_component(page, widget)
    page.get_by_role('button', name='Actions').click()
    rows = page.get_by_role('menuitem')
    expect(rows).to_have_count(3)
    expect(rows.first).to_have_attribute('href', '/open')
    expect(page.get_by_text('Ctrl+O')).to_be_visible()
    expect(page.get_by_text('Del', exact=True)).to_be_visible()
    expect(page.locator('.MuiMenu-paper')).to_have_css('transform', 'none')
    labels = [page.get_by_text(label, exact=True).bounding_box() for label in ('Open', 'Delete', 'Cancel')]
    assert labels[0]['x'] == labels[1]['x'] == labels[2]['x']
    hints = [page.get_by_text(hint, exact=True).bounding_box() for hint in ('Ctrl+O', 'Del')]
    assert hints[0]['x'] > labels[0]['x'] + labels[0]['width']
    assert hints[0]['x'] + hints[0]['width'] == pytest.approx(hints[1]['x'] + hints[1]['width'], abs=1)
    delete = rows.nth(1)
    error = 'rgb(211, 47, 47)'
    expect(delete).to_have_css('color', error)
    expect(delete.locator('.material-icons')).to_have_css('color', error)
    delete.click()
    wait_until(lambda: widget.value == items[2], page)
    widget.items = ['Cancel']
    page.get_by_role('button', name='Actions').click()
    expect(rows).to_have_text('Cancel')
    expect(rows.locator('.MuiListItemIcon-root')).to_have_count(0)


def test_menu_button_with_icons(page):
    widget = MenuButton(
        label='Menu Button',
        icon='menu',
        items=[
            {'label': 'Item 1', 'icon': 'home'},
            {'label': 'Item 2', 'icon': 'settings'}
        ]
    )
    serve_component(page, widget)

    # Verify button icon
    expect(page.locator('.MuiButton-root .material-icons')).to_have_text('menu')

    # Open menu and verify item icons
    page.locator('.MuiButton-root').click()
    icons = page.locator('.MuiMenuItem-root .material-icons').all()
    expect(icons[0]).to_have_text('home')
    expect(icons[1]).to_have_text('settings')

@pytest.mark.parametrize('color', ['primary', 'secondary', 'error', 'info', 'success', 'warning'])
def test_menu_button_colors(page, color):
    widget = MenuButton(
        label='Menu Button',
        color=color,
        items=[{'label': 'Item 1'}]
    )
    serve_component(page, widget)

    css_class = f'MuiButton-color{color.capitalize()}'
    expect(page.locator(f'.{css_class}')).to_have_count(1)

def test_menu_button_disabled_state(page):
    widget = MenuButton(
        label='Menu Button',
        disabled=True,
        items=[{'label': 'Item 1'}]
    )
    serve_component(page, widget)

    # Verify disabled state
    expect(page.locator('.MuiButton-root.Mui-disabled')).to_have_count(1)

def test_menu_button_click_callback(page):
    events = []
    def cb(event):
        events.append(event)

    widget = MenuButton(
        label='Menu Button',
        items=[{'label': 'Item 1'}],
        on_click=cb
    )
    serve_component(page, widget)

    # Open menu and click item
    page.locator('.MuiButton-root').click()
    page.locator('.MuiMenuItem-root').click()
    wait_until(lambda: len(events) == 1, page)

def test_menu_button_with_dividers(page):
    widget = MenuButton(
        label='Menu Button',
        items=[
            {'label': 'Item 1'},
            {'label': '---'},  # Divider
            {'label': 'Item 2'}
        ]
    )
    serve_component(page, widget)

    # Open menu and verify divider
    page.locator('.MuiButton-root').click()
    expect(page.locator('.MuiDivider-root')).to_have_count(1)
    expect(page.locator('.MuiMenuItem-root')).to_have_count(2)

def test_menu_button_custom_icon(page):
    # Test with a custom SVG icon
    svg_icon = '<svg viewBox="0 0 24 24"><path d="M3 18h18v-2H3v2zm0-5h18v-2H3v2zm0-7v2h18V6H3z"/></svg>'
    widget = MenuButton(
        label='Menu Button',
        icon=svg_icon,
        items=[{'label': 'Item 1'}]
    )
    serve_component(page, widget)

    # Verify custom icon is displayed
    expect(page.locator('.MuiButton-icon span')).to_have_css('mask-image', 'url("data:image/svg+xml;base64,PHN2ZyB2aWV3Qm94PSIwIDAgMjQgMjQiPjxwYXRoIGQ9Ik0zIDE4aDE4di0ySDN2MnptMC01aDE4di0ySDN2MnptMC03djJoMThWNkgzeiIvPjwvc3ZnPg==")')

def test_menu_button_menu_position(page):
    widget = MenuButton(
        label='Menu Button',
        items=[{'label': 'Item 1'}]
    )
    serve_component(page, widget)

    # Open menu
    page.locator('.MuiButton-root').click()
    menu = page.locator('.MuiMenu-paper')

    # Verify menu is positioned correctly
    expect(menu).to_be_visible()
    menu_box = menu.bounding_box()
    button_box = page.locator('.MuiButton-root').bounding_box()

    # Menu should be below the button
    assert menu_box['y'] > button_box['y']
    # Menu should be aligned with the right side of the button
    assert abs(menu_box['x'] + menu_box['width'] - (button_box['x'] + button_box['width'])) < 1

def test_menu_button_with_links(page):
    widget = MenuButton(
        label='Menu Button',
        items=[
            {'label': 'Internal Link', 'href': '/internal'},
            {'label': 'External Link', 'href': 'https://example.com', 'target': '_blank'},
            {'label': 'Regular Item'}
        ]
    )
    serve_component(page, widget)

    # Open menu
    page.locator('.MuiButton-root').click()
    menu_items = page.locator('.MuiMenuItem-root')

    # Check internal link
    expect(menu_items.nth(0)).to_have_attribute('href', '/internal')

    # Check external link
    expect(menu_items.nth(1)).to_have_attribute('href', 'https://example.com')
    expect(menu_items.nth(1)).to_have_attribute('target', '_blank')

    # Check regular item
    assert menu_items.nth(2).get_attribute('href') is None
    assert menu_items.nth(2).get_attribute('target') is None

def test_menu_button_link_click_behavior(page):
    widget = MenuButton(
        label='Menu Button',
        items=[
            {'label': 'Internal Link', 'href': '/internal'},
            {'label': 'External Link', 'href': 'https://example.com', 'target': '_blank'}
        ]
    )
    serve_component(page, widget)

    # Open menu
    page.locator('.MuiButton-root').click()

    # Click internal link and verify menu closes
    page.locator('.MuiMenuItem-root').first.click()
    expect(page.locator('.MuiMenu-root')).not_to_be_visible()

    # Reopen menu
    page.locator('.MuiButton-root').click()

    # Click external link and verify menu closes
    page.locator('.MuiMenuItem-root').nth(1).click()
    expect(page.locator('.MuiMenu-root')).not_to_be_visible()

def test_menu_button_mixed_items(page):
    widget = MenuButton(
        label='Menu Button',
        items=[
            {'label': 'Regular Item'},
            {'label': '---'},  # Divider
            {'label': 'Internal Link', 'href': '/internal'},
            {'label': 'External Link', 'href': 'https://example.com', 'target': '_blank'},
            {'label': 'Item with Icon', 'icon': 'home'},
            {'label': '---'},  # Divider
            {'label': 'Last Item'}
        ]
    )
    serve_component(page, widget)

    # Open menu
    page.locator('.MuiButton-root').click()

    # Verify all elements are present
    expect(page.locator('.MuiMenuItem-root')).to_have_count(5)  # 5 menu items
    expect(page.locator('.MuiDivider-root')).to_have_count(2)   # 2 dividers

    # Verify link attributes
    menu_items = page.locator('.MuiMenuItem-root')
    expect(menu_items.nth(1)).to_have_attribute('href', '/internal')
    expect(menu_items.nth(2)).to_have_attribute('href', 'https://example.com')
    expect(menu_items.nth(2)).to_have_attribute('target', '_blank')

    # Verify non-link items
    assert menu_items.nth(0).get_attribute('href') is None
    assert menu_items.nth(3).get_attribute('href') is None
    assert menu_items.nth(4).get_attribute('href') is None

def test_menu_button_focus(page):
    widget = MenuButton(items=['Option 1', 'Option 2'], label='Menu')
    serve_component(page, widget)
    button = page.locator('.MuiButton-root')
    expect(button).to_have_count(1)
    widget.focus()
    expect(button).to_be_focused()

def test_menu_button_update_item(page):
    """Test updating a menu button item and verifying it renders in the frontend"""
    items = [
        {'label': 'Open'},
        {'label': 'Save'},
        {'label': 'Exit'}
    ]
    widget = MenuButton(items=items, label='File')
    serve_component(page, widget)

    # Open menu to see items
    page.locator('.MuiButton-root').click()
    menu_items = page.locator('.MuiMenuItem-root')
    expect(menu_items.nth(1)).to_have_text('Save')

    # Update the item
    item_to_update = items[1]
    widget.update_item(item_to_update, label='Save As', icon='save')
    assert widget.items[1]['label'] == 'Save As'

    # The open menu re-renders with the updated item, clicking the
    # button again would close it
    expect(menu_items.nth(1)).to_have_text('saveSave As')
    expect(menu_items.nth(1).locator('.material-icons')).to_have_text('save')
    expect(menu_items.nth(0)).to_have_text('Open')  # Other items unchanged


def test_menu_button_update_item_with_color(page):
    """Test updating a menu button item with color"""
    items = [
        {'label': 'Option 1'},
        {'label': 'Option 2'}
    ]
    widget = MenuButton(items=items, label='Menu')
    serve_component(page, widget)

    # Open menu
    page.locator('.MuiButton-root').click()
    expect(page.locator('.MuiMenuItem-root')).to_have_count(2)

    # Update item to add color and icon
    item_to_update = items[0]
    widget.update_item(item_to_update, color='primary', icon='star')
    assert 'color' in widget.items[0] and widget.items[0]['color'] == 'primary'

    expect(page.locator('.MuiMenuItem-root').nth(0).locator('.material-icons')).to_have_text('star')


def test_menubutton_aria_follows_menu(page):
    widget = MenuButton(items=['Option 1', 'Option 2'], label='Menu')
    serve_component(page, widget)

    button = page.locator('.MuiButton-root')
    expect(button).to_have_attribute('aria-haspopup', 'menu')
    expect(button).to_have_attribute('aria-expanded', 'false')
    expect(button).not_to_have_attribute('aria-controls', re.compile('.*'))

    button.click()
    expect(button).to_have_attribute('aria-expanded', 'true')
    menu_id = button.get_attribute('aria-controls')
    expect(page.locator('[role=menu]')).to_have_attribute('id', menu_id)

    page.keyboard.press('Escape')
    expect(button).to_have_attribute('aria-expanded', 'false')


def test_menubutton_aria_params(page):
    widget = MenuButton(items=['Option 1'], label='', icon='more_vert', aria_label='More actions')
    serve_component(page, widget)

    expect(page.get_by_role('button', name='More actions')).to_have_count(1)


def test_menu_button_icon_takes_the_row_color_from_css(page):
    danger = '.MuiMenu-list .MuiMenuItem-root:last-of-type { color: rgb(211, 47, 47); }'
    widget = MenuButton(label='Actions', items=[
        {'label': 'Rename', 'icon': 'edit'},
        {'label': 'Move'},
        {'label': 'Delete', 'icon': 'delete'},
    ], stylesheets=[danger])
    serve_component(page, widget)
    page.get_by_role('button', name='Actions').click()

    rows = page.get_by_role('menuitem')
    expect(rows).to_have_count(3)
    expect(rows.nth(2)).to_have_css('color', 'rgb(211, 47, 47)')
    expect(rows.nth(2).locator('.material-icons')).to_have_css('color', 'rgb(211, 47, 47)')
    text = rows.nth(0).evaluate('el => getComputedStyle(el).color')
    expect(rows.nth(0).locator('.material-icons')).to_have_css('color', text)
    expect(page.locator('.MuiMenu-paper')).to_have_css('transform', 'none')
    labels = [rows.nth(i).locator('.MuiListItemText-root').bounding_box()['x'] for i in range(3)]
    assert labels[0] == labels[1] == labels[2]
