import asyncio

import pytest

from panel_material_ui.layout import Dialog, Drawer, Popup
from panel_material_ui.widgets import Button, TextInput


@pytest.mark.parametrize('overlay', [Dialog, Drawer])
def test_modal_focus_and_label_sync(overlay, document, comm):
    widget = overlay(TextInput())
    model = widget.get_root(document, comm=comm)
    assert model.data.initial_focus == 'auto'
    assert model.data.label is None
    widget.param.update(initial_focus='paper', label='Details')
    assert model.data.initial_focus == 'paper'
    assert model.data.label == 'Details'


def test_dialog_primary_action(document, comm):
    save = Button(label='Save')
    dialog = Dialog(primary_action=save)
    model = dialog.get_root(document, comm=comm)
    assert model.data.primary_action.data.label == 'Save'
    dialog.primary_action = None
    assert model.data.primary_action is None
    with pytest.raises(ValueError, match='Button'):
        dialog.primary_action = TextInput()


def test_popup_is_modal_by_default(document, comm):
    popup = Popup('Content')
    model = popup.get_root(document, comm=comm)
    assert popup.modal is True
    assert model.data.modal is True
    assert model.data.label is None


def test_popup_non_modal_params_sync(document, comm):
    popup = Popup('Content', modal=False, label='Details')
    model = popup.get_root(document, comm=comm)
    assert model.data.modal is False
    assert model.data.label == 'Details'
    popup.label = 'More details'
    assert model.data.label == 'More details'


def test_drawer_on_transition_callback():
    drawer = Drawer('Content')
    events = []
    drawer.on_transition(events.append)
    drawer._handle_msg({'type': 'transition', 'open': True})
    drawer._handle_msg({'type': 'transition', 'open': False})
    assert events == [True, False]


def test_drawer_on_transition_ignores_other_messages():
    drawer = Drawer('Content')
    events = []
    drawer.on_transition(events.append)
    drawer._handle_msg({'type': 'other'})
    assert events == []


def test_drawer_remove_on_transition():
    drawer = Drawer('Content')
    events = []
    drawer.on_transition(events.append)
    drawer.remove_on_transition(events.append)
    drawer._handle_msg({'type': 'transition', 'open': True})
    assert events == []


async def test_drawer_on_transition_async_callback():
    drawer = Drawer('Content')
    events = []

    async def callback(open):
        events.append(open)

    drawer.on_transition(callback)
    drawer._handle_msg({'type': 'transition', 'open': True})
    await asyncio.sleep(0.05)
    assert events == [True]


@pytest.mark.parametrize('anchor', ['left', 'right', 'top', 'bottom'])
def test_drawer_inline_again_after_temporary_clears_zero_size(anchor):
    drawer = Drawer('Content', variant='persistent', inline=True, anchor=anchor)
    drawer.param.update(variant='temporary', inline=False)
    assert (drawer.width, drawer.height, drawer.sizing_mode) == (0, 0, 'fixed')
    drawer.param.update(variant='persistent', inline=True)
    assert drawer.width is None
    assert drawer.height is None
    assert drawer.sizing_mode == ('stretch_height' if anchor in ('left', 'right') else 'stretch_width')


def test_drawer_inline_keeps_explicit_size():
    drawer = Drawer('Content', variant='persistent', inline=True, width=200)
    drawer.anchor = 'right'
    assert drawer.width == 200


def test_drawer_inline_again_after_temporary_restores_explicit_size():
    drawer = Drawer('Content', variant='persistent', inline=True, width=200)
    drawer.param.update(variant='temporary', inline=False)
    drawer.anchor = 'right'
    assert drawer.width == 0
    drawer.param.update(variant='persistent', inline=True)
    assert drawer.width == 200
    assert drawer.height is None


def test_drawer_inline_keeps_explicit_zero_size():
    drawer = Drawer('Content', variant='persistent', inline=True, height=0)
    drawer.anchor = 'right'
    assert drawer.height == 0


@pytest.mark.parametrize('anchor', ['left', 'right', 'top', 'bottom'])
def test_drawer_inline_temporary_takes_no_space_and_restores_stretch(anchor):
    drawer = Drawer('Content', variant='temporary', inline=True, anchor=anchor)
    assert (drawer.width, drawer.height, drawer.sizing_mode) == (0, 0, 'fixed')
    drawer.variant = 'persistent'
    assert drawer.width is None
    assert drawer.height is None
    assert drawer.sizing_mode == ('stretch_height' if anchor in ('left', 'right') else 'stretch_width')
