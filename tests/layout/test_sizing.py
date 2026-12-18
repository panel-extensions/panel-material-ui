import pytest

from bokeh.document import Document
from panel import config
from panel.io.state import set_curdoc
from panel.pane import Markdown

from panel_material_ui.layout import Column, Divider, Row
from panel_material_ui.widgets import Button

PROPS = ('sizing_mode', 'width', 'min_width', 'height', 'min_height')


def _render(layout):
    doc = Document()
    with set_curdoc(doc):
        model = layout.get_root(doc)
    return doc, model


def _sizing(model):
    return {prop: getattr(model, prop) for prop in PROPS}


def _fresh_sizing(layout_type, objects):
    _, model = _render(layout_type(*objects()))
    return _sizing(model)


@pytest.mark.parametrize('mode', [None, 'stretch_width', 'stretch_height', 'stretch_both'])
@pytest.mark.parametrize('layout, orientation, policies', [
    (Column, 'horizontal', ('max', 'auto')),
    (Row, 'vertical', ('auto', 'max')),
])
def test_divider_sizing_in_layout(mode, layout, orientation, policies):
    """The layout inherits global sizing, but the line stretches only along its own axis."""
    with config.set(sizing_mode=mode):
        divider = Divider(orientation=orientation)
        _, parent = _render(layout(Button(), divider, Button()))

    line = parent.data.objects[1]
    assert parent.sizing_mode == mode
    assert line.sizing_mode is None
    assert (line.width_policy, line.height_policy) == policies


@pytest.mark.parametrize('layout, orientation, mode', [
    (Column, 'horizontal', 'stretch_height'),
    (Row, 'vertical', 'stretch_width'),
])
def test_divider_label_does_not_size_its_parent(layout, orientation, mode):
    with config.set(sizing_mode=mode):
        divider = Divider('OR', orientation=orientation)
    doc, parent = _render(layout(divider))
    line = parent.data.objects[0]
    assert line.sizing_mode is None
    assert parent.sizing_mode is None

    with set_curdoc(doc):
        divider.objects = [Markdown('AND', sizing_mode='stretch_both')]
    assert line.sizing_mode is None


def test_divider_infers_fixed_sizing():
    with config.set(sizing_mode='stretch_both'):
        divider = Divider(width=100, height=20)
    assert divider.sizing_mode == 'fixed'
    assert _render(divider)[1].sizing_mode == 'fixed'


def test_divider_respects_explicit_sizing_mode():
    with config.set(sizing_mode='stretch_width'):
        divider = Divider(sizing_mode='stretch_both')
        doc, model = _render(divider)
    assert model.sizing_mode == 'stretch_both'
    assert (model.width_policy, model.height_policy) == ('auto', 'auto')

    with set_curdoc(doc):
        divider.sizing_mode = None
    assert (model.width_policy, model.height_policy) == ('max', 'auto')


def test_divider_stretches_only_along_its_orientation():
    divider = Divider()
    doc, model = _render(divider)
    assert (model.width_policy, model.height_policy) == ('max', 'auto')

    with set_curdoc(doc):
        divider.orientation = 'vertical'
        assert (model.width_policy, model.height_policy) == ('auto', 'max')
        divider.height = 80
        assert model.height_policy == 'auto'
        assert model.height == 80
        divider.param.update(height=None, height_policy='fit')
        assert model.height_policy == 'fit'
        divider.param.update(height_policy='auto', sizing_mode='fixed')
        assert model.height_policy == 'auto'


@pytest.mark.parametrize('layout_type', [Column, Row])
@pytest.mark.parametrize('child', [
    dict(sizing_mode='stretch_width'),
    dict(sizing_mode='stretch_height'),
    dict(sizing_mode='stretch_both'),
    dict(sizing_mode='stretch_width', min_width=500),
])
def test_layout_reinfers_sizing_on_append(layout_type, child):
    layout = layout_type(Markdown('fixed', width=200))
    doc, model = _render(layout)
    with set_curdoc(doc):
        layout.append(Markdown('new', **child))

    expected = _fresh_sizing(layout_type, lambda: [Markdown('fixed', width=200), Markdown('new', **child)])
    assert _sizing(model) == expected
    assert model.sizing_mode == expected['sizing_mode'] != None  # noqa: E711


@pytest.mark.parametrize('layout_type', [Column, Row])
def test_empty_layout_reinfers_sizing_when_filled(layout_type):
    layout = layout_type()
    doc, model = _render(layout)
    with set_curdoc(doc):
        layout.objects = [Markdown('a', sizing_mode='stretch_both')]

    assert _sizing(model) == _fresh_sizing(layout_type, lambda: [Markdown('a', sizing_mode='stretch_both')])
    assert model.sizing_mode == 'stretch_both'


@pytest.mark.parametrize('layout_type', [Column, Row])
def test_explicit_layout_sizing_mode_is_kept_on_update(layout_type):
    layout = layout_type(Markdown('fixed', width=200), sizing_mode='fixed', width=300)
    doc, model = _render(layout)
    with set_curdoc(doc):
        layout.append(Markdown('wide', sizing_mode='stretch_width'))

    expected = _fresh_sizing(
        lambda *objs: layout_type(*objs, sizing_mode='fixed', width=300),
        lambda: [Markdown('fixed', width=200), Markdown('wide', sizing_mode='stretch_width')]
    )
    assert _sizing(model) == expected
