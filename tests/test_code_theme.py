import copy
import warnings

import pytest

from panel_material_ui import theme as mui_theme
from panel_material_ui.chat import ChatFeed
from panel_material_ui.layout import Column
from panel_material_ui.template import Page
from panel_material_ui.theme import resolve_code_theme
from panel_material_ui.widgets import Button

code = pytest.importorskip('panel.theme.code')
if not hasattr(code, 'code_theme_palettes'):
    pytest.skip('Panel does not provide code_theme_palettes', allow_module_level=True)
pytest.importorskip('pygments')

from panel.theme.code import code_theme_palettes  # noqa: E402

SOLARIZED = code_theme_palettes('solarized')
MONOKAI = code_theme_palettes('monokai')[0]


def test_top_level_preset_splits_into_modes():
    config = resolve_code_theme({'code': 'solarized', 'palette': {'primary': {'main': '#ff0000'}}})
    assert config == {
        'light': {'palette': {'primary': {'main': '#ff0000'}}, 'code': SOLARIZED[0]},
        'dark': {'palette': {'primary': {'main': '#ff0000'}}, 'code': SOLARIZED[1]},
    }


def test_top_level_tuple():
    config = resolve_code_theme({'code': ('friendly', 'monokai')})
    assert config['light']['code'] == code_theme_palettes('friendly')[0]
    assert config['dark']['code'] == MONOKAI


def test_mode_halves_pick_their_half_of_a_preset():
    config = resolve_code_theme({'light': {'code': 'solarized'}, 'dark': {'code': 'solarized'}})
    assert config == {'light': {'code': SOLARIZED[0]}, 'dark': {'code': SOLARIZED[1]}}


def test_mode_halves_with_pygments_style():
    config = resolve_code_theme({'light': {'code': 'github'}, 'dark': {'code': 'monokai'}})
    assert config['light']['code'] == code_theme_palettes('github')[0]
    assert config['dark']['code'] == MONOKAI


def test_mode_half_overrides_top_level_code():
    config = resolve_code_theme({
        'code': 'solarized', 'light': {'code': 'monokai'}, 'dark': {'palette': {'mode': 'dark'}}
    })
    assert config['light'] == {'code': MONOKAI}
    assert config['dark'] == {'palette': {'mode': 'dark'}, 'code': SOLARIZED[1]}
    assert 'code' not in config


@pytest.mark.parametrize(('mode', 'other', 'index'), [('light', 'dark', 0), ('dark', 'light', 1)])
def test_single_mode_code_theme(mode, other, index):
    config = {mode: {'code': 'solarized'}}
    assert resolve_code_theme(config) == {mode: {'code': SOLARIZED[index]}, other: {}}


def test_single_mode_overrides_shared_settings():
    config = {
        'code': 'solarized',
        'palette': {'primary': {'main': '#0000ff'}, 'secondary': {'main': '#00ff00'}},
        'light': {'code': 'monokai', 'palette': {'primary': {'main': '#ff0000'}}},
    }
    original = copy.deepcopy(config)
    assert resolve_code_theme(config) == {
        'light': {
            'code': MONOKAI,
            'palette': {'primary': {'main': '#ff0000'}, 'secondary': {'main': '#00ff00'}},
        },
        'dark': {'code': SOLARIZED[1], 'palette': original['palette']},
    }
    assert config == original


def test_default_is_panel_palette():
    light, dark = code_theme_palettes('default')
    config = resolve_code_theme({'code': 'default'})
    assert config == {'light': {'code': light}, 'dark': {'code': dark}}
    assert config['dark']['code']['block-bg'] == 'var(--code-bg-color)'


@pytest.mark.parametrize('config', [None, {}, {'palette': {'primary': {'main': '#ff0000'}}}, {'dark': {'spacing': 4}}])
def test_config_without_code_is_unchanged(config):
    assert resolve_code_theme(config) is config


def test_code_none_is_dropped():
    assert resolve_code_theme({'code': None, 'spacing': 4}) == {'spacing': 4}


def test_user_config_is_not_mutated():
    config = {'code': 'solarized', 'light': {'palette': {}}, 'dark': {'code': 'monokai'}}
    original = copy.deepcopy(config)
    button = Button(theme_config=config)
    button._process_param_change({'theme_config': button.theme_config})
    resolve_code_theme(config)
    assert config == original
    assert button.theme_config == original


def test_model_receives_resolved_config(document, comm):
    button = Button(theme_config={'code': 'solarized'})
    model = button.get_root(document, comm=comm)
    assert model.data.theme_config == {'light': {'code': SOLARIZED[0]}, 'dark': {'code': SOLARIZED[1]}}
    assert button.theme_config == {'code': 'solarized'}

    button.theme_config = {'dark': {'code': 'monokai'}, 'light': {}}
    assert model.data.theme_config == {'light': {}, 'dark': {'code': MONOKAI}}


@pytest.mark.parametrize('cls', [Button, Column, Page, ChatFeed])
@pytest.mark.parametrize('config', [
    {'code': 'nope'},
    {'code': ('monokai',)},
    {'light': {'code': 'nope'}, 'dark': {}},
])
def test_invalid_code_theme_raises_when_set(cls, config):
    with pytest.raises(ValueError, match='code theme'):
        cls(theme_config=config)


def test_invalid_code_theme_raises_on_update():
    button = Button(theme_config={'code': 'github'})
    with pytest.raises(ValueError, match="Unknown code theme 'nope'"):
        button.theme_config = {'code': 'nope'}
    assert button.theme_config == {'code': 'github'}


def test_without_panel_helper_code_is_ignored_with_one_warning(monkeypatch):
    monkeypatch.setattr(mui_theme, 'code_theme_palettes', None)
    monkeypatch.setattr(mui_theme, '_code_theme_warned', False)
    config = {'code': 'solarized', 'light': {'code': 'github', 'spacing': 4}, 'dark': {}}
    with pytest.warns(UserWarning, match="'code' theme in theme_config requires"):
        resolved = resolve_code_theme(config)
    assert resolved == {'light': {'spacing': 4}, 'dark': {}}
    assert config['code'] == 'solarized' and config['light']['code'] == 'github'

    with warnings.catch_warnings():
        warnings.simplefilter('error')
        assert resolve_code_theme({'code': 'nope'}) == {}
        Button(theme_config={'code': 'nope'})
