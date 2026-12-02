import pytest

pytest.importorskip('playwright')

from bokeh.plotting import figure
from bokeh.themes import Theme
from panel.io.state import state
from panel.tests.util import serve_component, wait_until
from playwright.sync_api import expect

from panel_material_ui.template import Page

pytestmark = pytest.mark.ui


def plot_style(page):
    return page.evaluate("""() => {
      const model = [...Bokeh.documents[0].all_models].find(m => m.name === 'custom-plot')
      return model && [model.outline_line_color, model.outline_line_alpha, model.background_fill_color]
    }""")


def assert_custom_style(page):
    try:
        wait_until(lambda: plot_style(page) == ['#ff0066', 1, '#abcdef'], page)
    except TimeoutError:
        details = page.evaluate("""() => [...Bokeh.documents[0].all_models]
          .filter(m => m.type.endsWith('Figure'))
          .map(m => ({name: m.name, color: m.outline_line_color,
            alpha: m.outline_line_alpha, background: m.background_fill_color,
            dirty: ['outline_line_color', 'outline_line_alpha', 'background_fill_color']
              .map(p => m.properties[p].dirty)}))""")
        pytest.fail(f'Custom plot style was not preserved: {details}')


def default_background(page):
    return page.evaluate("""() => {
      const model = [...Bokeh.documents[0].all_models].find(m => m.name === 'default-plot')
      return model && model.background_fill_color
    }""")


def switch_theme(page):
    previous = default_background(page)
    page.get_by_label('Toggle theme').click()
    wait_until(lambda: default_background(page) != previous, page)


@pytest.mark.parametrize('backend', ['bokeh', 'holoviews'])
def test_page_preserves_explicit_plot_styles(page, backend):
    if backend == 'holoviews':
        hv = pytest.importorskip('holoviews')
        hv.extension('bokeh')

        def customize(plot, element):
            plot.state.name = 'custom-plot'
            plot.state.outline_line_color = '#ff0066'
            plot.state.outline_line_alpha = 1

        plot = hv.Curve([1, 2, 3]).opts(bgcolor='#abcdef', hooks=[customize])
    else:
        plot = figure(
            name='custom-plot', outline_line_color='#ff0066',
            outline_line_alpha=1, background_fill_color='#abcdef',
        )
        plot.line([0, 1], [0, 1])

    baseline = figure(name='default-plot')
    baseline.line([0, 1], [0, 1])
    serve_component(page, Page(main=[plot, baseline]))
    expect(page.locator('.bk-Figure')).to_have_count(2)
    assert_custom_style(page)

    for _ in range(2):
        switch_theme(page)
        assert_custom_style(page)


def test_plot_style_updated_after_render_survives_theme_switch(page):
    plot = figure(name='custom-plot')
    plot.line([0, 1], [0, 1])
    baseline = figure(name='default-plot')
    baseline.line([0, 1], [0, 1])
    serve_component(page, Page(main=[plot, baseline]))
    expect(page.locator('.bk-Figure')).to_have_count(2)

    def update_style():
        plot.outline_line_color = '#ff0066'
        plot.outline_line_alpha = 1
        plot.background_fill_color = '#abcdef'

    plot.document.add_next_tick_callback(update_style)
    assert_custom_style(page)

    switch_theme(page)
    assert_custom_style(page)


def test_partial_document_theme_keeps_theming_other_properties(page):
    def app():
        # Both values equal Bokeh's defaults, so they are only known from the theme.
        state.curdoc.theme = Theme(json={'attrs': {'Axis': {
            'axis_label_text_font': 'helvetica', 'axis_label_text_font_style': 'italic'
        }}})
        plot = figure(name='default-plot', x_axis_label='x')
        plot.line([0, 1], [0, 1])
        return Page(main=[plot])

    serve_component(page, app)
    expect(page.locator('.bk-Figure')).to_have_count(1)

    def axis_style():
        return page.evaluate("""() => {
          const plot = [...Bokeh.documents[0].all_models].find(m => m.name === 'default-plot')
          const axis = plot.below[0]
          return [axis.axis_label_text_font, axis.axis_label_text_font_style, axis.axis_label_text_color]
        }""")

    wait_until(lambda: axis_style()[2] != '#444444', page)
    font, style, color = axis_style()
    assert (font, style) == ('helvetica', 'italic')

    switch_theme(page)
    wait_until(lambda: axis_style()[2] != color, page)
    assert axis_style()[:2] == ['helvetica', 'italic']


def test_themed_plot_values_do_not_sync_to_shared_figure(page):
    plot = figure(name='default-plot')
    plot.line([0, 1], [0, 1])
    original = plot.background_fill_color
    serve_component(page, Page(main=[plot]))
    expect(page.locator('.bk-Figure')).to_have_count(1)

    switch_theme(page)
    page.wait_for_timeout(500)
    assert plot.background_fill_color == original

    page.reload()
    expect(page.locator('.bk-Figure')).to_have_count(1)
    # A figure frozen by synced theme values no longer follows the toggle.
    switch_theme(page)
    switch_theme(page)
