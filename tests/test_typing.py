from importlib.resources import files
from typing import TYPE_CHECKING

import panel_material_ui

if TYPE_CHECKING:
    from panel_material_ui.layout import Card
    from panel_material_ui.widgets.base import MaterialWidget

    class CustomCard(Card):
        _rename = {"title": None}

    class CustomWidget(MaterialWidget):
        _rename = {"label": None}
        _source_transforms = {"value": "value.toString()"}
        _target_transforms = {"value": "Number(value)"}


def test_package_declares_inline_typing():
    assert files(panel_material_ui).joinpath("py.typed").is_file()
