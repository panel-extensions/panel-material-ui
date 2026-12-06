import pytest

pd = pytest.importorskip('pandas')

import panel as pn
from bokeh.models import ImportedStyleSheet, InlineStyleSheet
from panel.widgets import Tabulator

from panel_material_ui.layout import Column, MaterialWrapper
from panel_material_ui.template import Page
from panel_material_ui.theme import MaterialDesign

DF = pd.DataFrame({'project': ['a', 'b'], 'mw': [1.5, 2.5]})


def stylesheets(table, root):
    model = table._models[root.ref['id']][0]
    return [
        sts.url if isinstance(sts, ImportedStyleSheet) else
        sts.css if isinstance(sts, InlineStyleSheet) else str(sts)
        for sts in model.stylesheets
    ]


def has_pmui_css(sheets):
    return any('tabulator.css' in s or "panel-material-ui theme for Panel's Tabulator" in s for s in sheets)


def theme_css(sheets):
    return [s.rsplit('/', 1)[-1] for s in sheets if 'datatabulator' in s]


@pytest.mark.parametrize('container', [
    lambda t: t,
    lambda t: pn.Column(t),
    lambda t: Column(t),
    lambda t: Page(main=[t]),
], ids=['bare', 'panel-column', 'pmui-column', 'page'])
def test_tabulator_gets_pmui_theme(document, comm, container):
    table = Tabulator(DF)
    root = container(table).get_root(document, comm=comm)
    sheets = stylesheets(table, root)
    assert has_pmui_css(sheets)
    assert theme_css(sheets) == ['tabulator.min.css']


def test_tabulator_in_a_notebook_is_wrapped_and_themed(document, comm):
    table = Tabulator(DF)
    assert isinstance(table._design._wrapper(table), MaterialWrapper)
    root = table.get_root(document, comm=comm)
    assert root is not table._models[root.ref['id']][0]
    assert has_pmui_css(stylesheets(table, root))


def test_tabulator_pmui_css_loads_after_material_css(document, comm):
    table = Tabulator(DF)
    root = table.get_root(document, comm=comm)
    sheets = stylesheets(table, root)
    material = next(i for i, s in enumerate(sheets) if s.endswith('theme/material.css'))
    pmui = next(i for i, s in enumerate(sheets) if has_pmui_css([s]))
    assert material < pmui


def test_tabulator_explicit_theme_is_kept_without_pmui_css(document, comm):
    table = Tabulator(DF, theme='bootstrap')
    root = table.get_root(document, comm=comm)
    sheets = stylesheets(table, root)
    assert table.theme == 'bootstrap'
    assert theme_css(sheets) == ['tabulator_bootstrap3.min.css']
    assert not has_pmui_css(sheets)


def test_tabulator_explicit_default_theme_keeps_pmui_css(document, comm):
    table = Tabulator(DF, theme='default')
    root = table.get_root(document, comm=comm)
    assert has_pmui_css(stylesheets(table, root))


def test_tabulator_user_stylesheets_load_after_pmui_css(document, comm):
    table = Tabulator(DF, stylesheets=[':host { --pmui-row-height: 36px; }'])
    root = table.get_root(document, comm=comm)
    sheets = stylesheets(table, root)
    pmui = next(i for i, s in enumerate(sheets) if has_pmui_css([s]))
    user = sheets.index(':host { --pmui-row-height: 36px; }')
    assert pmui < user


def test_tabulator_modifier_resolves_for_design_instance():
    modifiers, _ = MaterialDesign._get_modifiers(Tabulator(DF), MaterialDesign().theme)
    assert modifiers['theme'] == 'default'
    assert has_pmui_css([str(s) for s in modifiers['stylesheets']])


def test_tabulator_does_not_inherit_material_tabulator_rules(document, comm):
    table = Tabulator(DF)
    root = table.get_root(document, comm=comm)
    sheets = stylesheets(table, root)
    tabulator_sheets = [s for s in sheets if 'tabulator' in s.rsplit('/', 1)[-1] and 'datatabulator' not in s]
    assert len(tabulator_sheets) == 1 and has_pmui_css(tabulator_sheets)
