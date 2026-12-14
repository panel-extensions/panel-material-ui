import pytest

from panel_material_ui.base import HoldHeightTransform
from panel_material_ui.layout import (
    Accordion,
    Backdrop,
    Card,
    Column,
    Container,
    Details,
    Dialog,
    FlexBox,
    FloatPanel,
    Grid,
    Paper,
    Popup,
    Row,
    Tabs,
)


@pytest.mark.parametrize("layout", [
    Accordion, Card, Column, Container, Details, FlexBox, Grid, Paper, Row, Tabs,
])
def test_layout_holds_height_on_children_change(layout):
    assert HoldHeightTransform in layout._esm_transforms
    assert "use_hold_height(props.view)" in layout._render_esm_base()


@pytest.mark.parametrize("layout", [Backdrop, Dialog, FloatPanel, Popup])
def test_floating_layout_does_not_hold_height(layout):
    assert HoldHeightTransform not in layout._esm_transforms
    assert "use_hold_height" not in layout._render_esm_base()
