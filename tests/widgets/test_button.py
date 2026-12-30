import panel as pn
import pytest

from panel_material_ui.widgets import Button, FileDownload, FileInput, IconButton, MenuButton, MenuToggle, SplitButton, Toggle


@pytest.mark.filterwarnings('ignore:.*button_style.*:PendingDeprecationWarning')
@pytest.mark.parametrize('widget_type', [Button, Toggle, FileDownload, FileInput, IconButton, MenuButton, MenuToggle, SplitButton])
@pytest.mark.parametrize(('classic', 'material'), [('solid', 'contained'), ('outline', 'outlined')])
def test_classic_variant_compatibility(widget_type, classic, material):
    widget = widget_type(variant=classic)
    assert widget.variant == material
    widget = widget_type(button_style=classic)
    assert widget.variant == material
    widget.variant = classic
    assert widget.variant == material
    widget.param.update(variant=classic)
    assert widget.variant == material
    widget.button_style = classic
    assert widget.variant == material
    assert widget._process_param_change({'variant': widget.variant})['variant'] == material


@pytest.mark.filterwarnings('ignore:.*button_style.*:PendingDeprecationWarning')
def test_variant_wins_over_button_style():
    assert Button(variant='outline', button_style='solid').variant == 'outlined'


@pytest.mark.filterwarnings('ignore:.*button_style.*:PendingDeprecationWarning')
def test_material_variant_can_change_after_button_style():
    widget = Button(button_style='solid')
    widget.variant = 'outline'
    assert widget.variant == 'outlined'


def test_fab_variant_keeps_shape_semantics():
    from panel_material_ui.widgets import Fab

    assert Fab(variant='extended').variant == 'extended'
    with pytest.raises(ValueError):
        Fab(variant='solid')


def test_button(document, comm):
    button = Button(label='Test Button')
    assert button.label == 'Test Button'
    widget = button.get_root(document, comm=comm)
    assert isinstance(widget, pn.models.esm.ReactComponent)
    button._process_events({'clicks': 1})
    assert button.clicks == 1


def test_button_event():
    button = Button(label='Button')

    events = []
    def callback(event):
        events.append(event.new)

    button.param.watch(callback, 'value')
    assert button.value == False

    event = {"clicks": 1, "value": True}
    button._process_events(event)
    assert events == [True]
    assert button.value == False


def test_button_jscallback_clicks(document, comm):
    button = Button(label='Button')
    code = 'console.log("Clicked!")'
    button.jscallback(clicks=code)

    widget = button.get_root(document, comm=comm)
    assert len(widget.js_event_callbacks) == 1
    callbacks = widget.js_event_callbacks
    assert 'dom_event' in callbacks
    assert len(callbacks['dom_event']) == 1
    assert code in callbacks['dom_event'][0].code

def test_button_js_on_click(document, comm):
    code = 'console.log("Clicked!")'
    button = Button(label='Button', js_on_click=code)

    widget = button.get_root(document, comm=comm)
    assert len(widget.js_event_callbacks) == 1
    callbacks = widget.js_event_callbacks
    assert 'dom_event' in callbacks
    assert len(callbacks['dom_event']) == 1
    assert code in callbacks['dom_event'][0].code


def test_toggle(document, comm):
    toggle = Toggle(label='Test Toggle', value=True)
    assert toggle.value == True
    assert toggle.label == 'Test Toggle'

    widget = toggle.get_root(document, comm=comm)
    assert isinstance(widget, pn.models.esm.ReactComponent)

    toggle._process_events({'value': False})
    assert toggle.value == False
    toggle._process_events({'value': True})
    assert toggle.value == True


@pytest.mark.parametrize('widget_type', [Button, Toggle, FileDownload, FileInput, IconButton, MenuButton, MenuToggle, SplitButton])
def test_button_aria_params_sync(widget_type, document, comm):
    widget = widget_type(aria_label='Open settings', aria_expanded=False, aria={'controls': 'settings'})
    model = widget.get_root(document, comm=comm)
    assert model.data.aria_label == 'Open settings'
    assert model.data.aria_expanded is False
    assert model.data.aria == {'controls': 'settings'}
    widget.aria_expanded = True
    assert model.data.aria_expanded is True


@pytest.mark.parametrize('widget_type', [Button, IconButton])
def test_button_badge_params_sync(widget_type, document, comm):
    widget = widget_type(icon='mail', badge=3, badge_color='warning')
    model = widget.get_root(document, comm=comm)
    assert model.data.badge == 3
    assert model.data.badge_color == 'warning'
    assert model.data.badge_max == 99
    widget.badge = '!'
    assert model.data.badge == '!'


@pytest.mark.parametrize(('color', 'expected'), [('error', 'error'), ('danger', 'error'), ('#cc0000', '#cc0000')])
@pytest.mark.parametrize('widget_type', [MenuButton, SplitButton])
def test_menu_button_item_presentation(widget_type, color, expected, document, comm):
    item = {'label': 'Delete', 'color': color, 'hint': 'Del', 'id': 42}
    widget = widget_type(items=[item])
    model = widget.get_root(document, comm=comm)
    assert model.data.items == [{'label': 'Delete', 'color': expected, 'hint': 'Del'}]
    assert item['color'] == color
    widget.update_item(item, hint='Ctrl+D')
    assert model.data.items[0]['hint'] == 'Ctrl+D'
    widget._handle_msg({'type': 'click', 'item': 0})
    assert widget.value == dict(item, hint='Ctrl+D')


@pytest.mark.parametrize('widget_type', [Button, Toggle, MenuButton])
def test_button_compact_below(widget_type, document, comm):
    widget = widget_type(icon='save', label='Save')
    model = widget.get_root(document, comm=comm)
    assert model.data.compact_below is None
    widget.compact_below = 400
    assert model.data.compact_below == 400
    with pytest.raises(ValueError):
        widget.compact_below = -1


def test_button_badge_rejects_other_types():
    with pytest.raises(ValueError):
        Button(badge=[1])


@pytest.mark.skipif('_file_bytes' not in pn.widgets.FileDownload.param, reason='requires Panel with binary file downloads')
def test_file_download_sends_binary_data_in_pyodide(tmp_path, monkeypatch):
    path = tmp_path / 'a.bin'
    path.write_bytes(b'\x00\xff\x80')
    widget = FileDownload(file=path)
    monkeypatch.setattr(type(pn.state), '_is_pyodide', property(lambda _: True))

    widget._clicks += 1

    assert widget.data is None
    assert widget._file_bytes == (b'\x00\xff\x80', 'application/octet-stream')
