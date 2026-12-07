import pytest
from panel.layout import Spacer

from panel_material_ui.layout import FlexBox


def test_flexbox_row_default_sizing_mode():
    assert FlexBox().sizing_mode == 'stretch_width'


@pytest.mark.parametrize('flex_direction', ['column', 'column-reverse'])
def test_flexbox_column_does_not_stretch_by_default(flex_direction):
    assert FlexBox(flex_direction=flex_direction).sizing_mode is None


def test_flexbox_column_infers_sizing_mode_from_children():
    layout = FlexBox(Spacer(sizing_mode='stretch_width', height=50), flex_direction='column')
    model = layout.get_root()
    assert model.sizing_mode == 'stretch_width'


def test_flexbox_explicit_sizing_mode():
    assert FlexBox(sizing_mode='fixed', width=300).sizing_mode == 'fixed'
