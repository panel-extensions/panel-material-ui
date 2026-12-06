# Style Tabulator Tables

Panel's [`Tabulator`](https://panel.holoviz.org/reference/widgets/Tabulator.html) widget picks up a Material UI look automatically when panel-material-ui is imported. The table follows the Material UI data grid: an outlined surface without zebra stripes, `body2` text with medium-weight sentence-case headers, dividers between rows, `action.hover` on hover, a primary tint on selected rows and pager buttons like `TablePagination`. Every colour, font and radius comes from the active theme's CSS variables, so the table follows dark mode, a custom palette and theme changes at runtime.

```{pyodide}
import pandas as pd
import panel as pn
import panel_material_ui as pmui

pn.extension('tabulator')

df = pd.DataFrame({
    'project': ['Roscoe', 'Horse Hollow', 'Capricorn Ridge', 'Fowler Ridge'],
    'state': ['TX', 'TX', 'TX', 'IN'],
    'capacity_mw': [781.5, 735.5, 662.5, 600.0],
})

pmui.Column(
    pmui.ThemeToggle(),
    pn.widgets.Tabulator(
        df, show_index=False, selectable='checkbox', selection=[1],
        header_align={'capacity_mw': 'right'}, sizing_mode='stretch_width',
    ),
)
```

## How the theme is applied

`MaterialDesign` sets two things on every `Tabulator`:

- `theme='default'`: Tabulator's plain stylesheet, the smallest base to restyle.
- the `css/tabulator.css` stylesheet shipped with panel-material-ui, loaded after Panel's design stylesheets and before your own `stylesheets`.

It applies however the table is rendered: in a `Page`, in a Panel or Material layout, on its own, in a notebook, or added to a layout after the page has loaded. Pages without any Material component define no theme variables; the table then falls back to the light Material defaults.

## Opt out or pick another Tabulator theme

Pass any `theme` other than `'default'` and panel-material-ui leaves the table alone:

```python
pn.widgets.Tabulator(df, theme='bootstrap5')
```

Tables with another theme are not adapted to panel-material-ui's dark mode toggle or palette.

`theme='simple'` is Panel's default value, so it cannot be told apart from not passing a theme and still gets the Material look.

## Density, borders and wrapping

The look is adjusted with `theme_classes`:

| Class | Effect |
|---|---|
| `pmui-compact` | 32 px rows and a 36 px header |
| (none) | 40 px rows and a 44 px header |
| `pmui-comfortable` | 52 px rows and a 56 px header |
| `pmui-borderless` | no outline or rounded corners, e.g. inside a `Card` or `Paper` |
| `pmui-wrap` | long cell text wraps instead of being cut off |
| `pmui-numbered-pages` | numbered page buttons between previous and next |

```python
pn.widgets.Tabulator(df, theme_classes=['pmui-compact', 'pmui-borderless'])
```

Tabulator measures row heights when it renders, so set the density when you create the table rather than switching it later.

## Override single values

The stylesheet reads a few `--pmui-*` CSS variables you can set from your own stylesheet, which loads after the theme:

```python
pn.widgets.Tabulator(df, stylesheets=[':host { --pmui-row-height: 36px; --pmui-cell-px: 8px; }'])
```

`--pmui-row-height`, `--pmui-header-height`, `--pmui-cell-px` (horizontal cell padding) and `--pmui-filter-height` (header filter inputs) control the sizes, and take precedence over the density classes. The colours come from the theme, so change them with a [custom palette](customize_palette) rather than per table.

## Things to know

- Header filters, list editors and the selection checkboxes are Tabulator's own inputs styled to look like Material UI's outlined inputs, menus and checkboxes, not Material UI components.
- Numeric columns read best with `header_align` set to `'right'` for those columns, so the header lines up with the numbers.
- Clicking a row selects it, as in Panel; use `selectable=False` or `selectable='checkbox'` for a table that only selects through checkboxes.
- Below 600 px of viewport width cells get 8 px of horizontal padding, and a pager narrower than 600 px hides "first" and "last".
- Changing `theme` on a table that is already displayed drops the Material stylesheets until the page is reloaded, a Panel limitation.
