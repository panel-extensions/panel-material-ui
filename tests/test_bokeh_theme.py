import json
import pathlib
import shutil
import subprocess

import pytest

import panel_material_ui

NODE = shutil.which('node')
MODULE = pathlib.Path(panel_material_ui.__file__).parent / 'bokeh_theme.js'

pytestmark = pytest.mark.skipif(NODE is None, reason='node is required')


def run(script):
    setup = """
      function model(values, explicit = []) {
        return {
          ...values,
          properties: Object.fromEntries(Object.keys(values).map(name => [name, {dirty: explicit.includes(name), change: []}])),
          connect(signal, callback) { signal.push(callback) },
          setv(updates) {
            Object.assign(this, updates)
            for (const name of Object.keys(updates)) { this.properties[name].dirty = true }
            for (const name of Object.keys(updates)) { this.properties[name].change.forEach(cb => cb()) }
          },
        }
      }
    """
    result = subprocess.run(
        [NODE, '--no-warnings', '--input-type=module', '-e',
         f'import {{apply_plot_theme, custom_theme_props, model_classes}} from {json.dumps(MODULE.as_uri())};{setup}{script}'],
        capture_output=True, text=True, check=True,
    )
    return json.loads(result.stdout)


def test_explicit_styles_are_preserved_while_defaults_are_themed():
    assert run("""
      const p = model({color: 'red', alpha: 1, font: 'helvetica'}, ['color', 'alpha'])
      apply_plot_theme(p, {color: 'black', alpha: 0, font: 'Roboto'})
      console.log(JSON.stringify([p.color, p.alpha, p.font]))
    """) == ['red', 1, 'Roboto']


def test_defaults_follow_repeated_theme_changes():
    assert run("""
      const p = model({color: 'white'})
      for (const color of ['black', 'white', 'black']) { apply_plot_theme(p, {color}) }
      console.log(JSON.stringify(p.color))
    """) == 'black'


def test_external_change_is_preserved_across_later_theme_changes():
    assert run("""
      const p = model({color: 'white'})
      apply_plot_theme(p, {color: 'black'})
      p.setv({color: 'red'})
      apply_plot_theme(p, {color: 'white'})
      apply_plot_theme(p, {color: 'black'})
      console.log(JSON.stringify(p.color))
    """) == 'red'


def test_models_have_independent_styles():
    assert run("""
      const a = model({color: 'red'}, ['color'])
      const b = model({color: 'white'})
      apply_plot_theme(a, {color: 'black'})
      apply_plot_theme(b, {color: 'black'})
      console.log(JSON.stringify([a.color, b.color]))
    """) == ['red', 'black']


def test_explicit_null_and_zero_are_preserved():
    assert run("""
      const p = model({color: null, alpha: 0}, ['color', 'alpha'])
      apply_plot_theme(p, {color: 'black', alpha: 1})
      console.log(JSON.stringify([p.color, p.alpha]))
    """) == [None, 0]


def test_custom_color_preserves_alpha_omitted_by_serialization():
    assert run("""
      const p = model({outline_line_color: '#ff0066', outline_line_alpha: 1}, ['outline_line_color'])
      for (const alpha of [0, 0.25, 0]) {
        apply_plot_theme(p, {outline_line_color: 'black', outline_line_alpha: alpha})
      }
      console.log(JSON.stringify([p.outline_line_color, p.outline_line_alpha]))
    """) == ['#ff0066', 1]


def test_default_color_and_alpha_follow_theme_switches():
    assert run("""
      const p = model({outline_line_color: 'black', outline_line_alpha: 1})
      apply_plot_theme(p, {outline_line_color: 'white', outline_line_alpha: 0.25})
      apply_plot_theme(p, {outline_line_color: 'black', outline_line_alpha: 0})
      console.log(JSON.stringify([p.outline_line_color, p.outline_line_alpha]))
    """) == ['black', 0]


def test_unknown_properties_and_empty_updates_are_skipped():
    assert run("""
      const p = model({color: 'red'}, ['color'])
      let calls = 0
      const setv = p.setv
      p.setv = function(updates) { calls++; setv.call(this, updates) }
      const updates = apply_plot_theme(p, {color: 'black', missing: 1})
      console.log(JSON.stringify([updates, calls, 'missing' in p]))
    """) == [{}, 0, False]


def test_normalized_values_are_not_mistaken_for_external_changes():
    assert run("""
      const p = model({color: 'white'})
      const setv = p.setv
      p.setv = function(updates) {
        setv.call(this, Object.fromEntries(Object.entries(updates).map(([k, v]) => [k, v.toUpperCase()])))
      }
      for (const color of ['black', 'white']) { apply_plot_theme(p, {color}) }
      console.log(JSON.stringify(p.color))
    """) == 'WHITE'


def test_custom_theme_props_only_skip_named_properties():
    assert run("""
      const p = model({text_font: 'helvetica', text_color: 'black'})
      apply_plot_theme(p, {text_font: 'Roboto', text_color: 'white'}, new Set(['text_font']))
      console.log(JSON.stringify([p.text_font, p.text_color]))
    """) == ['helvetica', 'white']


def test_custom_theme_color_keeps_its_alpha():
    assert run("""
      const p = model({axis_line_color: 'red', axis_line_alpha: 1})
      apply_plot_theme(p, {axis_line_color: 'grey', axis_line_alpha: 0}, new Set(['axis_line_color']))
      console.log(JSON.stringify([p.axis_line_color, p.axis_line_alpha]))
    """) == ['red', 1]


def test_custom_theme_matches_base_classes():
    assert run("""
      class HasProps {}
      class Axis extends HasProps {}
      class ContinuousAxis extends Axis {}
      class LinearAxis extends ContinuousAxis {}
      const axis = new LinearAxis()
      const theme = {Axis: ['axis_label_text_font'], LinearAxis: ['major_label_text_font'], Title: ['text_font']}
      console.log(JSON.stringify([
        model_classes(axis), [...custom_theme_props(axis, theme)].sort(), custom_theme_props(axis, {}).size
      ]))
    """) == [
        ['LinearAxis', 'ContinuousAxis', 'Axis'],
        ['axis_label_text_font', 'major_label_text_font'],
        0,
    ]


def test_themed_alpha_is_restored_when_its_color_becomes_custom():
    assert run("""
      const p = model({line_color: 'black', line_alpha: 1})
      apply_plot_theme(p, {line_color: 'grey', line_alpha: 0})
      p.setv({line_color: 'red'})
      const restored = p.line_alpha
      apply_plot_theme(p, {line_color: 'white', line_alpha: 0.5})
      console.log(JSON.stringify([restored, p.line_color, p.line_alpha]))
    """) == [1, 'red', 1]


def test_theme_updates_do_not_sync():
    assert run("""
      const p = model({color: 'white'})
      let options = null
      const setv = p.setv
      p.setv = function(updates, opts) { options = opts; setv.call(this, updates) }
      apply_plot_theme(p, {color: 'black'})
      console.log(JSON.stringify(options))
    """) == {'sync': False}
