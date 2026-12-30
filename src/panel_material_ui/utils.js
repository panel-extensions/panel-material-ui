import * as React from "react"
import Badge from "@mui/material/Badge"
import Box from "@mui/material/Box"
import CssBaseline from "@mui/material/CssBaseline"
import Icon from "@mui/material/Icon"
import Tooltip from "@mui/material/Tooltip"
import {blue, grey} from "@mui/material/colors"
import {createTheme} from "@mui/material/styles"
import {deepmerge} from "@mui/utils"
import {withEmotionCache} from "@emotion/react"
import {elevated_surface, primary_text_color} from "./theme_colors"
import {commit_plot_theme, custom_theme_props, model_classes, plot_theme_updates} from "./bokeh_theme"

// Menus, popovers and dialogs sit at elevation 8 or above; the primary text
// tint must stay readable on them, not only on the page background.
const TEXT_SURFACE_ELEVATION = 8

export const int_regex = /^[-+]?\d*$/
// Accepts partial input like "-", "." or "1." while typing, and exponent
// notation like "1e-7" (which String() produces for small and large numbers)
// once the mantissa has a digit.
export const float_regex = /^[-+]?(?:\d*(?:\.\d*)?|(?:\d+\.?\d*|\.\d+)[eE][-+]?\d+)$/

export class SessionStore {
  constructor() {
    this.shared_var = null
    this._callbacks = []
    // Whether the value was switched after load, e.g. by the user
    this.switched = false
  }

  set_value(value) {
    const old = this.shared_var
    this.shared_var = value
    if (value !== old) {
      for (const cb of this._callbacks) {
        cb(value)
      }
    }
  }

  get_value() {
    return this.shared_var
  }

  subscribe(callback) {
    this._callbacks.push(callback)
    return () => this._callbacks.splice(this._callbacks.indexOf(callback), 1)
  }

  unsubscribe(callback) {
    this._callbacks.splice(this._callbacks.indexOf(callback), 1)
  }
}

export const dark_mode = new SessionStore()

// Notebook frontends advertise their theme on the document body, VSCode
// in its output webview and JupyterLab in the main document, while nteract
// output frames and pydata-sphinx-theme set data-theme on the root element.
function host_dark_mode() {
  const vscode = document.body?.dataset.vscodeThemeKind
  if (vscode != null) {
    return vscode === "vscode-dark" || vscode === "vscode-high-contrast"
  }
  const jupyterlab = document.body?.dataset.jpThemeLight
  if (jupyterlab != null) {
    return jupyterlab === "false"
  }
  const root_theme = document.documentElement.dataset.theme
  if (root_theme === "dark" || root_theme === "light") {
    return root_theme === "dark"
  }
  return null
}

const host_theme = new SessionStore()
let host_observer = null

function watch_host_theme(callback) {
  if (host_observer == null && document.body != null) {
    host_theme.set_value(host_dark_mode())
    host_observer = new MutationObserver(() => host_theme.set_value(host_dark_mode()))
    host_observer.observe(document.body, {
      attributes: true,
      attributeFilter: ["data-vscode-theme-kind", "data-jp-theme-light"],
    })
    host_observer.observe(document.documentElement, {
      attributes: true,
      attributeFilter: ["data-theme"],
    })
  }
  return host_theme.subscribe(callback)
}

const CODE_BG_COLOR = "#263238"
const CODE_TEXT_COLOR = "#82aaff"

// Panel's own code palette refers to --code-bg-color and --code-text-color
// for its block background and text, which must not refer to themselves.
const code_color = (color, fallback) => (color == null || color.startsWith("var(")) ? fallback : color

// The code palette of the theme_config, resolved per color mode in Python,
// sets the --code-* variables that Panel's highlighted code reads. Code
// themes set on a Markdown pane pick their dark half from --code-color-scheme.
function render_code_css(theme) {
  const code = theme.code ?? {}
  return [
    `--code-bg-color: ${code_color(code["block-bg"], CODE_BG_COLOR)};`,
    `--code-text-color: ${code_color(code.text, CODE_TEXT_COLOR)};`,
    `--code-color-scheme: ${theme.palette.mode === "dark" ? "dark" : "normal"};`,
    ...Object.entries(code).map(([name, color]) => `--code-${name}: ${color};`),
  ].join("\n      ")
}

export function render_theme_css(theme) {
  const dark = theme.palette.mode === "dark"
  return `
    :root, :host {
      --panel-primary-color: ${theme.palette.primary.main};
      --pmui-dark-link-color: ${dark && theme.palette.primary.text ? theme.palette.primary.text : "initial"};
      --panel-on-primary-color: ${theme.palette.primary.contrastText};
      --panel-secondary-color: ${theme.palette.default.dark};
      --panel-on-secondary-color: ${theme.palette.text.secondary};
      --panel-background-color: ${theme.palette.background.default};
      --panel-on-background-color: ${theme.palette.text.primary};
      --panel-surface-color: ${theme.palette.background.paper};
      --panel-on-surface-color: ${theme.palette.text.primary};
      ${render_code_css(theme)}
      --success-bg-color: ${theme.palette.success.main};
      --success-text-color: ${theme.palette.success.contrastText};
      --danger-bg-color: ${theme.palette.error.main};
      --danger-text-color: ${theme.palette.error.contrastText};
      --info-bg-color: ${theme.palette.info.main};
      --info-text-color: ${theme.palette.info.contrastText};
      --primary-bg-color: #0d6efd;
      --secondary-bg-color: #6c757d;
      --warning-bg-color: #ffc107;
      --light-bg-color: #f8f9fa;
      --dark-bg-color: #212529;
      --primary-text-color: #0a58ca;
      --secondary-text-color: #6c757d;
      --warning-text-color: #997404;
      --light-text-color: #6c757d;
      --dark-text-color: #495057;
      --primary-bg-subtle: ${dark ? "#031633" : "#cfe2ff"};
      --secondary-bg-subtle: ${dark ? "#212529" : "#f8f9fa"};
      --success-bg-subtle: ${dark ? "#051b11" : "#d1e7dd"};
      --info-bg-subtle: ${dark ? "#032830" : "#cff4fc"};
      --warning-bg-subtle: ${dark ? "#332701" : "#fff3cd"};
      --danger-bg-subtle: ${dark ? "#2c0b0e" : "#f8d7da"};
      --light-bg-subtle: ${dark ? "#343a40" : "#fcfcfd"};
      --dark-bg-subtle: ${dark ? "#1a1d20" : "#ced4da"};
      --primary-border-subtle: ${dark ? "#084298" : "#9ec5fe"};
      --secondary-border-subtle: ${dark ? "#495057" : "#e9ecef"};
      --success-border-subtle: ${dark ? "#0f5132" : "#a3cfbb"};
      --info-border-subtle: ${dark ? "#055160" : "#9eeaf9"};
      --warning-border-subtle: ${dark ? "#664d03" : "#ffe69c"};
      --danger-border-subtle: ${dark ? "#842029" : "#f1aeb5"};
      --light-border-subtle: ${dark ? "#495057" : "#e9ecef"};
      --dark-border-subtle: ${dark ? "#343a40" : "#adb5bd"};
      --bokeh-font-size: ${theme.typography.htmlFontSize}px;
      --bokeh-base-font: ${theme.typography.fontFamily};
      --divider-color: ${theme.palette.divider};
      --border-color: rgba(${theme.palette.common.onBackgroundChannel} / 0.23);
      --panel-icon-filter: ${dark ? "invert(1)" : "none"};
    }
  `
}

function find_on_parent(view, prop) {
  let current = view
  const elevations = []
  while (current != null) {
    if (current.model?.data?.[prop] != null) {
      return current.model.data[prop]
    }
    current = current.parent
  }
  return null
}

const _hexToRgbCache = new Map()

function hexToRgb(hex, asString = false) {
  const key = `${hex}|${asString}`
  if (_hexToRgbCache.has(key)) { return _hexToRgbCache.get(key) }

  let normalized = hex.replace(/^#/, "")
  if (normalized.length === 3) {
    normalized = normalized.split("").map(c => c + c).join("")
  }

  const bigint = parseInt(normalized, 16)
  const rgb = {
    r: (bigint >> 16) & 255,
    g: (bigint >> 8) & 255,
    b: bigint & 255
  }

  const result = asString ? `rgb(${rgb.r}, ${rgb.g}, ${rgb.b})` : rgb
  _hexToRgbCache.set(key, result)
  return result
}

function compositeColors(fg, bg, alpha) {
  return {
    r: Math.round((1 - alpha) * bg.r + alpha * fg.r),
    g: Math.round((1 - alpha) * bg.g + alpha * fg.g),
    b: Math.round((1 - alpha) * bg.b + alpha * fg.b),
  };
}

function rgbToHsl(r, g, b) {
  const max = Math.max(r, g, b), min = Math.min(r, g, b);
  let h, s;
  const l = (max + min) / 2;

  if (max === min) {
    h = s = 0; // achromatic
  } else {
    const d = max - min;
    s = l > 0.5 ? d / (2 - max - min) : d / (max + min);
    switch (max) {
      case r: h = (g - b) / d + (g < b ? 6 : 0); break;
      case g: h = (b - r) / d + 2; break;
      case b: h = (r - g) / d + 4; break;
    }
    h /= 6;
  }

  return [h, s, l];
}

function hslToRgb(h, s, l) {
  if (s === 0) { return [l, l, l]; } // achromatic

  const hue2rgb = (p, q, t) => {
    if (t < 0) { t += 1; }
    if (t > 1) { t -= 1; }
    if (t < 1 / 6) { return p + (q - p) * 6 * t; }
    if (t < 1 / 2) { return q; }
    if (t < 2 / 3) { return p + (q - p) * (2 / 3 - t) * 6; }
    return p;
  };

  const q = l < 0.5 ? l * (1 + s) : l + s - l * s;
  const p = 2 * l - q;

  return [
    hue2rgb(p, q, h + 1 / 3),
    hue2rgb(p, q, h),
    hue2rgb(p, q, h - 1 / 3),
  ];
}

function generatePalette(color, nColors = 3) {
  // Remove the leading "#" if present
  const hex = color.replace(/^#/, "");

  // Convert hex to normalized RGB
  const r = parseInt(hex.slice(0, 2), 16) / 255;
  const g = parseInt(hex.slice(2, 4), 16) / 255;
  const b = parseInt(hex.slice(4, 6), 16) / 255;

  // Convert RGB to HSL
  const [hBase, s, l] = rgbToHsl(r, g, b);

  // Generate evenly spaced hues
  const hues = Array.from({length: nColors}, (_, i) => (hBase + i / nColors) % 1);

  // Convert back to hex colors
  return hues.map(h => {
    const [rOut, gOut, bOut] = hslToRgb(h, s, l);
    return (
      `#${
        [rOut, gOut, bOut]
          .map(v => Math.round(v * 255).toString(16).padStart(2, "0"))
          .join("")}`
    );
  });
}

function luminance(hexColor) {
  hexColor = hexColor.replace(/^#/, "")
  const r = parseInt(hexColor.substring(0, 2), 16)
  const g = parseInt(hexColor.substring(2, 4), 16)
  const b = parseInt(hexColor.substring(4, 6), 16)
  return 0.2126 * r + 0.7152 * g + 0.0722 * b
}

const overlayOpacities = [
  0,
  0.051,
  0.069,
  0.082,
  0.092,
  0.101,
  0.108,
  0.114,
  0.119,
  0.124,
  0.128,
  0.132,
  0.135,
  0.139,
  0.142,
  0.145,
  0.147,
  0.150,
  0.152,
  0.155,
  0.157,
  0.159,
  0.161,
  0.163,
  0.165,
];

function getOverlayOpacity(elevation) {
  if (elevation < 1) { return 0; }
  if (elevation >= 24) { return overlayOpacities[24]; }
  return overlayOpacities[Math.floor(elevation)];
}

function getMuiElevatedColor(backgroundHex, elevation, isDarkMode = false) {
  const bg = hexToRgb(backgroundHex);
  const opacity = getOverlayOpacity(elevation);
  const fg = isDarkMode ? {r: 255, g: 255, b: 255} : {r: 0, g: 0, b: 0};
  const result = compositeColors(fg, bg, opacity);
  return `rgb(${result.r}, ${result.g}, ${result.b})`;
}

function elevation_color(elevation, theme, dark, force = false) {
  return (elevation && (dark || force)) ? getMuiElevatedColor(theme.palette.background.paper, elevation, dark) : theme.palette.background.paper
}

function apply_plotly_theme(model, theme, dark, font_family) {
  const view = Bokeh.index.find_one_by_id(model.id)
  const elevation = view ? find_on_parent(view, "elevation") : 0
  let paper_color = elevation_color(elevation, theme, dark)
  paper_color = paper_color.startsWith("#") ? hexToRgb(paper_color, true) : paper_color
  const paper_bgcolor = paper_color
  const plot_bgcolor = paper_color
  const font_color_primary = theme.palette.text.primary
  const font_color_secondary = theme.palette.text.secondary
  const grid_color = theme.palette.divider
  const axis_line_color = theme.palette.divider
  const zero_line_color = theme.palette.divider
  if (model.layout.colorway == null && !model.tags.includes("auto-palette")) {
    model.tags.push("auto-palette")
  }
  const colorway = model.tags.includes("auto-palette") ? generatePalette(theme.palette.primary.main, 10) : model.layout.colorway

  const layout = {
    colorway,
    font: {
      color: font_color_primary,
      family: font_family,
      size: 12,
    },
    paper_bgcolor,
    plot_bgcolor,
    margin: {l: 64, r: 64, t: 64, b: 64},
    title: {
      font: {size: 16, color: font_color_primary},
      x: 0.5,
      xanchor: "center",
      pad: {t: 20},
    },
    xaxis: {
      gridcolor: grid_color,
      linecolor: axis_line_color,
      zerolinecolor: zero_line_color,
      tickcolor: axis_line_color,
      tickfont: {color: font_color_secondary, size: 11},
      title: {
        font: {size: 14, color: font_color_primary},
        standoff: 20,
      },
      showline: true,
      linewidth: 1,
      gridwidth: 1,
      zerolinewidth: 1,
    },
    yaxis: {
      gridcolor: grid_color,
      linecolor: axis_line_color,
      zerolinecolor: zero_line_color,
      tickcolor: axis_line_color,
      tickfont: {color: font_color_secondary, size: 11},
      title: {
        font: {size: 14, color: font_color_primary},
        standoff: 20,
      },
      showline: true,
      linewidth: 1,
      gridwidth: 1,
      zerolinewidth: 1,
    },
    coloraxis: {
      colorbar: {
        outlinewidth: 0,
        ticks: "",
        tickcolor: axis_line_color,
        tickfont: {color: font_color_secondary},
        title: {font: {color: font_color_primary}},
      }
    },

    legend: {
      bgcolor: "rgba(255, 255, 255, 0)",
      bordercolor: "rgba(0, 0, 0, 0)",
      font: {color: font_color_primary},
      orientation: "v",
      x: 1.02,
      xanchor: "left",
    },

    hoverlabel: {
      bgcolor: paper_bgcolor,
      bordercolor: grid_color,
      font: {color: font_color_primary},
    },
    annotationdefaults: {
      arrowcolor: font_color_primary,
      arrowhead: 0,
      arrowwidth: 1,
      font: {color: font_color_primary},
    },
    geo: {
      bgcolor: paper_bgcolor,
      lakecolor: paper_bgcolor,
      landcolor: paper_bgcolor,
    },

    polar: {
      bgcolor: paper_bgcolor,
      angularaxis: {
        gridcolor: grid_color,
        linecolor: axis_line_color,
      },
      radialaxis: {
        gridcolor: grid_color,
        linecolor: axis_line_color,
      },
    },
    ternary: {
      bgcolor: paper_bgcolor,
      aaxis: {
        gridcolor: grid_color,
        linecolor: axis_line_color,
      },
      baxis: {
        gridcolor: grid_color,
        linecolor: axis_line_color,
      },
      caxis: {
        gridcolor: grid_color,
        linecolor: axis_line_color,
      },
    },
  }

  const data = {
    bar: [
      {
        marker: {
          line: {color: paper_bgcolor, width: 0.5},
          opacity: 0.8,
        },
        textfont: {color: font_color_primary},
      }
    ],
    scatter: [
      {
        marker: {
          size: 8,
          line: {color: paper_bgcolor, width: 0.5},
          opacity: 0.8,
        },
        textfont: {color: font_color_primary},
      }
    ],
    scatter3d: [
      {
        marker: {
          size: 4,
          line: {color: paper_bgcolor, width: 0.5},
          opacity: 0.8,
        }
      }
    ],
    histogram: [
      {
        marker: {
          line: {color: paper_bgcolor, width: 0.5},
          opacity: 0.7,
        }
      }
    ],
    box: [
      {
        boxpoints: "outliers",
        fillcolor: "rgba(255,255,255,0)",
        line: {color: font_color_primary},
        marker: {opacity: 0.8, size: 3},
      }
    ],
    violin: [
      {
        fillcolor: "rgba(255,255,255,0)",
        line: {color: font_color_primary},
        marker: {opacity: 0.8, size: 3},
      }
    ],
    heatmap: [
      {
        colorbar: {
          outlinewidth: 0,
          ticks: "",
          tickcolor: axis_line_color,
          tickfont: {color: font_color_secondary},
          title: {font: {color: font_color_primary}},
        },
        colorscale: [
          [0, colorway ? colorway[1] : "#f44336"],     // Red
          [0.25, dark ? "#424242" : "#ffffff"],        // White/Gray
          [0.5, dark ? "#616161" : "#e0e0e0"],         // Light Gray
          [0.75, colorway ? colorway[0] : "#1976d2"],  // Primary blue
          [1, colorway ? colorway[2] : "#0d47a1"]      // Dark blue
        ],
      }
    ],
    contour: [
      {
        colorbar: {
          outlinewidth: 0,
          ticks: "",
          tickcolor: axis_line_color,
          tickfont: {color: font_color_secondary},
          title: {font: {color: font_color_primary}},
        },
        colorscale: [
          [0, colorway ? colorway[1] : "#f44336"],    // Red
          [0.33, colorway ? colorway[2] : "#4caf50"], // Green
          [0.67, colorway ? colorway[4] : "#ff9800"], // Orange
          [1, colorway ? colorway[1] : "#f44336"]     // Red
        ],
        line: {color: axis_line_color, width: 0.5},
      }
    ],
    surface: [
      {
        colorbar: {
          outlinewidth: 0,
          ticks: "",
          tickcolor: axis_line_color,
          tickfont: {color: font_color_secondary},
          title: {font: {color: font_color_primary}},
        },
        colorscale: [
          [0, colorway ? colorway[0] : "#1976d2"],           // Primary blue
          [0.25, colorway ? colorway[3] : "#2196f3"], // Light blue
          [0.5, colorway ? colorway[2] : "#4caf50"],  // Green
          [0.75, colorway ? colorway[4] : "#ff9800"], // Orange
          [1, colorway ? colorway[1] : "#f44336"]     // Red
        ],
      }
    ],
    candlestick: [
      {
        increasing: {
          line: {color: "#4caf50"},
          fillcolor: "#4caf50",
        },
        decreasing: {
          line: {color: "#f44336"},
          fillcolor: "#f44336",
        },
      }
    ],
    ohlc: [
      {
        increasing: {line: {color: "#4caf50"}},
        decreasing: {line: {color: "#f44336"}},
      }
    ],
    waterfall: [
      {
        decreasing: {marker: {color: colorway && colorway.length > 1 ? colorway[1] : "#f44336"}},
        increasing: {marker: {color: colorway ? colorway[0] : "#1976d2"}},
        totals: {marker: {color: "#9e9e9e"}},
        textfont: {color: font_color_primary},
        textposition: "outside",
        connector: {line: {color: axis_line_color, width: 1}},
      }
    ],
    funnel: [
      {
        textfont: {color: font_color_primary},
        textposition: "inside",
        connector: {line: {color: axis_line_color, width: 1}},
      }
    ],
    pie: [
      {
        textfont: {color: font_color_primary},
        textposition: "auto",
        marker: {line: {color: paper_bgcolor, width: 2}},
      }
    ],
    sunburst: [
      {
        textfont: {color: font_color_primary},
        marker: {line: {color: paper_bgcolor, width: 2}},
      }
    ],
    treemap: [
      {
        textfont: {color: font_color_primary},
        marker: {line: {color: paper_bgcolor, width: 2}},
      }
    ],
    icicle: [
      {
        textfont: {color: font_color_primary},
        marker: {line: {color: paper_bgcolor, width: 2}},
      }
    ],
    sankey: [
      {
        node: {
          color: colorway ? colorway[0] : "#1976d2",
          line: {color: axis_line_color, width: 0.5},
        },
        link: {color: "rgba(128, 128, 128, 0.4)"},
      }
    ],
    parcoords: [
      {
        line: {
          colorscale: [
            [0, colorway ? colorway[0] : "#1976d2"],
            [0.5, colorway ? colorway[2] : "#4caf50"],
            [1, colorway ? colorway[1] : "#f44336"]
          ],
          showscale: true
        },
        labelangle: 0,
        labelfont: {color: font_color_primary},
        tickfont: {color: font_color_secondary},
      }
    ],
    parcats: [
      {
        labelfont: {color: font_color_primary},
        tickfont: {color: font_color_secondary},
        line: {
          colorscale: [
            [0, colorway ? colorway[0] : "#1976d2"],
            [0.5, colorway ? colorway[2] : "#4caf50"],
            [1, colorway ? colorway[1] : "#f44336"]
          ]
        },
      }
    ],
    table: [
      {
        header: {
          fill: {color: grid_color},
          font: {color: font_color_primary, size: 12},
          line: {color: axis_line_color, width: 1},
        },
        cells: {
          fill: {color: paper_bgcolor},
          font: {color: font_color_primary, size: 11},
          line: {color: axis_line_color, width: 1},
        },
      }
    ],
    mesh3d: [
      {
        colorbar: {
          outlinewidth: 0,
          ticks: "",
          tickcolor: axis_line_color,
          tickfont: {color: font_color_secondary},
          title: {font: {color: font_color_primary}},
        },
        colorscale: [
          [0, colorway ? colorway[0] : "#1976d2"],
          [0.33, colorway ? colorway[2] : "#4caf50"],
          [0.67, colorway ? colorway[4] : "#ff9800"],
          [1, colorway ? colorway[1] : "#f44336"]
        ],
      }
    ],
    isosurface: [
      {
        colorbar: {
          outlinewidth: 0,
          ticks: "",
          tickcolor: axis_line_color,
          tickfont: {color: font_color_secondary},
          title: {font: {color: font_color_primary}},
        },
        colorscale: [
          [0, colorway ? colorway[0] : "#1976d2"],
          [0.33, colorway ? colorway[2] : "#4caf50"],
          [0.67, colorway ? colorway[4] : "#ff9800"],
          [1, colorway ? colorway[1] : "#f44336"]
        ],
      }
    ],

    volume: [
      {
        colorbar: {
          outlinewidth: 0,
          ticks: "",
          tickcolor: axis_line_color,
          tickfont: {color: font_color_secondary},
          title: {font: {color: font_color_primary}},
        },
        colorscale: [
          [0, colorway ? colorway[0] : "#1976d2"],
          [0.33, colorway ? colorway[2] : "#4caf50"],
          [0.67, colorway ? colorway[4] : "#ff9800"],
          [1, colorway ? colorway[1] : "#f44336"]
        ],
      }
    ],
  }

  model.setv({
    layout: deepmerge(model.layout, layout),
    data: model.data.map((d) => data[d.type] ? deepmerge(d, data[d.type]) : d),
  })
}

function themed_stylesheets(model, key, stylesheet) {
  const marker = `/* ${key} */`
  const next = `${marker}\n${stylesheet}`
  return [...model.stylesheets.filter(s => !(typeof s === "string" && s.includes(marker))), next]
}

function alpha(theme, channel, value) {
  const normalizedChannel = channel.trim().split(/\s+/).join(", ")
  return `rgba(${normalizedChannel}, ${value})`
}

const _original_figure_styles = new WeakMap()

function original_figure_style(model) {
  if (!_original_figure_styles.has(model)) {
    _original_figure_styles.set(model, {
      outline: model.outline_line_color != null,
      transparent: model.background_fill_alpha === 0 || model.background_fill_color == null,
    })
  }
  return _original_figure_styles.get(model)
}

function apply_bokeh_theme(model, theme, dark, font_family, custom_theme={}, standalone=false) {
  const model_props = {}
  let plot_model = true
  let canvas_layer = null
  const model_type = model.type.endsWith("ReactiveESM") ? model.class_name : model.type
  const minimal = theme.chart_style !== "classic"
  // Without an app surface around it a minimal plot has nothing anchoring it,
  // so standalone plots default to the standard style.
  const grounded = theme.chart_style === "standard" || (standalone && theme.chart_style == null)

  const text = theme.palette.text.primary
  const muted = theme.palette.text.secondary
  const grid = alpha(theme, theme.palette.common.onBackgroundChannel, dark ? 0.12 : 0.10)
  const axis = alpha(theme, theme.palette.common.onBackgroundChannel, grounded ? (dark ? 0.55 : 0.5) : (dark ? 0.28 : 0.22))
  const surface = theme.palette.background.paper

  if (model_type.endsWith("Axis")) {
    model_props.axis_line_color = axis
    model_props.major_tick_line_color = axis
    model_props.minor_tick_line_color = axis

    if (grounded) {
      model_props.axis_line_alpha = 1
      model_props.major_tick_line_alpha = 1
      model_props.minor_tick_line_alpha = 0
    } else if (minimal) {
      model_props.axis_line_alpha = 0
      model_props.major_tick_line_alpha = 0
      model_props.minor_tick_line_alpha = 0
    } else {
      model_props.axis_line_alpha = 1
      model_props.major_tick_line_alpha = 1
      model_props.minor_tick_line_alpha = 1
    }

    model_props.major_label_text_color = muted
    model_props.major_label_text_font = font_family
    model_props.major_label_text_font_size = "0.925em"
    model_props.major_label_text_font_style = "normal"

    model_props.axis_label_text_color = text
    model_props.axis_label_text_font = font_family
    model_props.axis_label_text_font_size = "1em"
    model_props.axis_label_text_font_style = "normal"
    model_props.axis_label_standoff = 12
  } else if (model_type == "Rect") {
    model_props.dilate = dark
  } else if (model_type.endsWith("Legend")) {
    model_props.background_fill_color = surface

    if (grounded) {
      model_props.border_line_color = axis
      model_props.border_line_alpha = 0.6
      model_props.background_fill_alpha = 0.9
    } else if (minimal) {
      model_props.border_line_alpha = 0
      model_props.background_fill_alpha = 0
    } else {
      model_props.border_line_alpha = 1
      model_props.background_fill_alpha = 1
    }

    model_props.label_text_color = text
    model_props.label_text_font = font_family
    model_props.label_text_font_size = "0.95em"
    model_props.label_text_font_style = "normal"

    model_props.title_text_color = muted
    model_props.title_text_font = font_family
    model_props.title_text_font_size = "0.95em"
    model_props.title_text_font_style = "normal"

    model_props.spacing = 8
    model_props.label_standoff = 8
    model_props.glyph_width = 14
    model_props.glyph_height = 14
  } else if (model_type.endsWith("ColorBar")) {
    model_props.background_fill_color = surface

    if (minimal) {
      model_props.background_fill_alpha = 0
      model_props.major_tick_line_alpha = 0
      model_props.minor_tick_line_alpha = 0
      model_props.bar_line_alpha = 0
    } else {
      model_props.background_fill_alpha = 1
      model_props.major_tick_line_alpha = 1
      model_props.minor_tick_line_alpha = 1
      model_props.bar_line_alpha = 1
    }

    model_props.title_text_color = text
    model_props.title_text_font = font_family
    model_props.title_text_font_size = "0.95em"
    model_props.title_text_font_style = "normal"

    model_props.major_label_text_color = muted
    model_props.major_label_text_font = font_family
    model_props.major_label_text_font_size = "0.9em"
    model_props.major_label_text_font_style = "normal"
  } else if (model_type.endsWith("Title")) {
    model_props.text_color = text
    model_props.text_font = font_family
    model_props.text_font_size = grounded ? "1.15em" : "1.05em"
    model_props.text_font_style = grounded ? "bold" : "normal"
  } else if (model_type.endsWith("Grid")) {
    if (model.grid_line_color != null) {
      model_props.grid_line_color = grid
      model_props.grid_line_alpha = 1
    }
  } else if (model_classes(model).includes("Plot")) {
    const view = Bokeh.index.find_one_by_id(model.id)
    const elevation = view ? find_on_parent(view, "elevation") : 0
    const original = original_figure_style(model)
    model_props.background_fill_color = theme.palette.background.paper
    model_props.border_fill_color = elevation_color(elevation, theme, dark)
    if (original.transparent) {
      // Figures that opted into a transparent background, e.g. the Panel
      // indicators, should not become boxes on the themed surface.
      model_props.border_fill_alpha = 0
    }
    if (!original.outline) {
      model_props.outline_line_color = null
    } else {
      model_props.outline_line_color = text
      model_props.outline_line_alpha = grounded ? 0.3 : minimal ? (dark ? 0.25 : 0) : 1
    }
    const layer = view?.canvas_view.primary
    if (layer?.canvas instanceof HTMLCanvasElement) {
      canvas_layer = layer
    }
    if (view) {
      apply_bokeh_theme(view.canvas_view.model, theme, dark, font_family, custom_theme, standalone)
    }
  } else {
    plot_model = false
  }
  if (plot_model) {
    const updates = plot_theme_updates(model, model_props, custom_theme_props(model, custom_theme))
    if (canvas_layer != null && "border_fill_color" in updates && model.border_fill_color !== updates.border_fill_color) {
      // BokehJS clears the canvas after its half-pixel translate, so the outermost
      // pixel row and column keep the previous border fill after a theme change.
      canvas_layer.undo_transform(ctx => ctx.clearRect(0, 0, canvas_layer.canvas.width, canvas_layer.canvas.height))
    }
    commit_plot_theme(model, updates)
    return
  }
  if (model_type.endsWith("Toolbar")) {
    const stylesheet = `.bk-right.bk-active, .bk-above.bk-active {
      --highlight-color: ${theme.palette.primary.main} !important;
    }`
    model_props.stylesheets = themed_stylesheets(model, "pmui-toolbar", stylesheet)
  } else if (model_type.endsWith("Tooltip")) {
    model.stylesheets = themed_stylesheets(model, "pmui-tooltip", `
      .bk-tooltip-row-label {
        color: ${theme.palette.primary.main} !important;
      }`
    )
  } else if (model_type.endsWith("Terminal")) {
    const view = Bokeh.index.find_one_by_id(model.id)
    const elevation = view ? find_on_parent(view, "elevation") : 0
    // Stays dark in the light theme too: the ANSI palette of terminal output
    // assumes a dark background, so e.g. yellow and white text would vanish.
    const background = dark ? elevation_color(elevation, theme, dark) : theme.palette.grey[900]
    const term_theme = {
      background,
      foreground: theme.palette.common.white,
      cursor: theme.palette.common.white,
      cursorAccent: background,
      selection: "rgba(255, 255, 255, 0.3)",
      selectionBackground: "rgba(255, 255, 255, 0.3)",
    }
    // Options are only read when the terminal is created, so update the live
    // terminal directly and store the theme silently for later re-renders.
    model.setv({options: {...model.options, theme: term_theme}}, {silent: true})
    if (view?.term) {
      if (view.term.setOption) {
        view.term.setOption("theme", term_theme)
      } else {
        view.term.options.theme = term_theme
      }
    }
  } else if (model_type.endsWith("ECharts") && (model.data?.series ?? []).length && model.data.series.every(s => s.type === "gauge")) {
    model_props.theme = dark ? "dark" : "default"
  } else if (model_type.endsWith("AcePlot")) {
    const view = Bokeh.index.find_one_by_id(model.id)
    // The 'panel' Ace theme follows the --code-* variables and the color scheme by itself.
    if (model.theme !== "panel") {
      model_props.theme = dark ? "github_dark" : "github_light_default"
    }
    model.stylesheets = themed_stylesheets(model, "pmui-ace", `
      :host {
        --border-color: rgba(${theme.palette.common.onBackgroundChannel} / 0.23);
      }
    `)
  } else if (model_type.endsWith(".JSON") && ["light", "dark"].includes(model.theme)) {
    model_props.theme = dark ? "dark" : "light"
  } else if (model_type.endsWith(".Perspective") && ["pro", "pro-dark"].includes(model.theme)) {
    // Only Perspective's own light/dark pair is swapped, other themes are a deliberate choice.
    model_props.theme = dark ? "pro-dark" : "pro"
  } else if (model_type.endsWith("VizzuChart")) {
    const view = Bokeh.index.find_one_by_id(model.id)
    const elevation = view ? find_on_parent(view, "elevation") : 0
    const background = elevation_color(elevation, theme, dark, true)
    model_props.style = deepmerge(model.style ?? {}, {
      backgroundColor: background,
      plot: {
        backgroundColor: background,
        areaColor: background,
        xAxis: {
          color: muted,
          label: {color: muted},
          interlacing: {color: surface}
        },
        yAxis: {
          color: muted,
          label: {color: muted},
          interlacing: {color: background}
        },
        marker: {
          label: {color: text}
        },
      },
      title: {color: text},
      legend: {label: {color: text}},
    })
  } else if (model_type.endsWith("ReactFlow")) {
    model.data.color_mode = dark ? "dark" : "light"
  } else if (model_type.endsWith("VegaPlot")) {
    model_props.theme = dark ? "dark" : null
  } else if (model_type.endsWith("PlotlyPlot")) {
    apply_plotly_theme(model, theme, dark, font_family)
  } else if (model_type.endsWith("Split")) {
    const view = Bokeh.index.find_one_by_id(model.id)
    const elevation = find_on_parent(view, "elevation")
    model.stylesheets = themed_stylesheets(model, "pmui-split", `
      :host {
        --border-color: rgba(${theme.palette.common.onBackgroundChannel} / 0.23);
        --panel-background-color: ${elevation_color(elevation, theme, dark)};
      }
    `)
  } else if (model_type.endsWith("HoverTool")) {
    const view = Bokeh.index.find_one_by_id(model.id)
    if (view) {
      view.ttmodels.forEach(ttmodel => {
        apply_bokeh_theme(ttmodel, theme, dark, font_family, custom_theme, standalone)
      })
    }
  }
  if (Object.keys(model_props).length > 0) {
    model.setv(model_props)
  }
}

const headingStyle = (fontSize, lineHeight) => ({
  fontWeight: 700,
  fontSize,
  lineHeight
})

const TOP_LAYER = typeof HTMLElement !== "undefined" && Object.hasOwn(HTMLElement.prototype, "popover")

// Popper v2 locates the containing block by walking DOM ancestors for transforms
// and does not know the top layer escapes them; the layer's own transform makes it
// stop here, so positions resolve against the viewport.
const LAYER_CSS = `
[data-pmui-layer] {
  position: fixed;
  inset: 0;
  width: auto;
  height: auto;
  margin: 0;
  padding: 0;
  border: 0;
  overflow: visible;
  background: transparent;
  color: inherit;
  pointer-events: none;
  transform: translateZ(0);
}
[data-pmui-layer] > * {
  pointer-events: auto;
}
`

const layer_containers = new WeakMap()

function install_layer_styles(parent) {
  const root = parent.getRootNode()
  const target = root instanceof ShadowRoot ? root : document.head
  // Checked on every mount since Bokeh may re-render the shadow root contents.
  if (target.querySelector(":scope > style[data-pmui-layer-styles]") == null) {
    const style = document.createElement("style")
    style.dataset.pmuiLayerStyles = ""
    style.textContent = LAYER_CSS
    target.prepend(style)
  }
}

/**
 * Returns a MUI `container` that mounts each portal into its own top-layer
 * popover inside `parent`. Overlays stay in the shadow DOM, so styles and theme
 * variables still apply, but render above every stacking context and escape
 * ancestor clipping. Layers are created on portal mount, so overlays stack in
 * the order they were opened.
 *
 * The function is cached per parent because MUI's Portal re-resolves its
 * container whenever the prop identity changes.
 */
export function overlay_container(parent) {
  if (!TOP_LAYER || parent == null) {
    return parent
  }
  let container = layer_containers.get(parent)
  if (container === undefined) {
    container = () => {
      install_layer_styles(parent)
      const layer = document.createElement("div")
      layer.setAttribute("popover", "manual")
      layer.dataset.pmuiLayer = ""
      parent.appendChild(layer)
      layer.showPopover()
      const observer = new MutationObserver(() => {
        if (layer.childElementCount === 0) {
          observer.disconnect()
          layer.remove()
        }
      })
      observer.observe(layer, {childList: true})
      // MUI's useModal also resolves the container for scroll locking without
      // mounting anything into it, so drop layers that never receive content.
      requestAnimationFrame(() => {
        if (layer.childElementCount === 0) {
          observer.disconnect()
          layer.remove()
        }
      })
      return layer
    }
    layer_containers.set(parent, container)
  }
  return container
}

// createTheme is the costliest part of mounting a component, and every
// component with the same theme config builds an identical theme, except for
// the overlay container of its popups, which is patched into a shallow copy.
// The patched copies are cached per container too, so switching back and
// forth between themes hands each component the same theme objects.
const THEMES = new Map()
const CONTAINER_THEMES = new WeakMap()
const CONTAINER_COMPONENTS = ["MuiPopover", "MuiPopper", "MuiModal"]

function cached_theme(props, theme_config, dark_theme) {
  const key = JSON.stringify([theme_config, dark_theme])
  const container = overlay_container(props.view.container)
  let themes = container == null ? null : CONTAINER_THEMES.get(container)
  if (themes?.has(key)) {
    return themes.get(key)
  }
  let base = THEMES.get(key)
  if (base === undefined) {
    // The code palette is not a MUI option, it is kept out of createTheme
    // so that MUI does not generate a --mui-code-* variable per token.
    const {code, ...mui_config} = theme_config ?? {}
    try {
      base = createTheme(render_theme_config({view: {container: null}}, mui_config, dark_theme))
    } catch (error) {
      // An invalid theme_config, e.g. a palette color MUI cannot parse,
      // falls back to the default theme instead of unmounting the component.
      console.error("panel-material-ui: invalid theme_config, using the default theme", error)
      base = createTheme(render_theme_config({view: {container: null}}, null, dark_theme))
    }
    if (code != null) {
      base.code = code
    }
    THEMES.set(key, base)
  }
  const components = {...base.components}
  for (const name of CONTAINER_COMPONENTS) {
    const component = components[name] ?? {}
    components[name] = {...component, defaultProps: {...component.defaultProps, container}}
  }
  const theme = {...base, components}
  if (container != null) {
    if (themes == null) {
      themes = new Map()
      CONTAINER_THEMES.set(container, themes)
    }
    themes.set(key, theme)
  }
  return theme
}

// In dark mode, primary coloured text (text and outlined buttons, links,
// typography, selected tabs and toggles, outlined chips, icon buttons, focused
// input labels and outlines) uses
// palette.primary.text, a tint of the primary that stays readable on the dark
// background, while fills keep primary.main.
const PRIMARY_TEXT = "var(--mui-palette-primary-text)"
const PRIMARY_TEXT_MUTED = `color-mix(in srgb, ${PRIMARY_TEXT} 70%, transparent)`

const dark_only = (dark_theme, items) => dark_theme ? items : []

// Adds palette.primary.text unless the theme config sets it. It equals
// primary.main in light mode; in dark mode see primary_text_color.
function with_primary_text(config, dark_theme) {
  const palette = config.palette
  const primary = palette.primary ?? {}
  if (primary.text != null) {
    return config
  }
  const main = primary.main ?? primary[500]
  const defaults = dark_theme ? {main: blue[200], light: blue[50], dark: blue[400]} : {main: blue[700], light: blue[400], dark: blue[800]}
  const resolved = main ?? defaults.main
  const background = palette.background ?? {}
  const paper = background.paper ?? "#121212"
  const text = dark_theme ? primary_text_color(
    resolved, [background.default ?? "#121212", paper, elevated_surface(paper, TEXT_SURFACE_ELEVATION)]
  ) : resolved
  return {...config, palette: {...palette, primary: {...(main == null ? defaults : {}), ...primary, text}}}
}

export function render_theme_config(props, theme_config, dark_theme) {
  const config = theme_config == null ? base_theme_config(props, dark_theme) : deepmerge(base_theme_config(props, dark_theme), theme_config)
  return with_primary_text(config, dark_theme)
}

function base_theme_config(props, dark_theme) {
  const container = overlay_container(props.view.container)
  const config = {
    cssVariables: {
      rootSelector: ":host",
      colorSchemeSelector: "class",
    },
    palette: {
      mode: dark_theme ? "dark" : "light",
      default: {
        main: dark_theme ? grey[500] : "#000000",
        light: grey[dark_theme ? 200 : 100],
        dark: grey[dark_theme ? 800 : 600],
        contrastText: "#ffffff",
      },
      dark: {
        main: grey[dark_theme ? 800 : 600],
        light: grey[dark_theme ? 700 : 400],
        dark: grey[dark_theme ? 900 : 800],
        contrastText: "#ffffff",
      },
      light: {
        main: grey[200],
        light: grey[100],
        dark: grey[300],
        contrastText: "#000000",
      },
    },
    typography: {
      h1: headingStyle("2.125rem", 1.2),
      h2: headingStyle("1.75rem", 1.3),
      h3: headingStyle("1.5rem", 1.4),
      h4: headingStyle("1.25rem", 1.4),
      h5: headingStyle("1.125rem", 1.5),
      h6: headingStyle("1rem", 1.5),
    },
    components: {
      MuiFormControl: {
        styleOverrides: {root: OUTLINED_LABEL_SPACE},
      },
      MuiPickersTextField: {
        styleOverrides: {root: OUTLINED_LABEL_SPACE},
      },
      MuiPopover: {
        defaultProps: {
          container,
        },
      },
      MuiPopper: {
        defaultProps: {
          container,
        },
      },
      MuiModal: {
        defaultProps: {
          container,
        },
      },
      MuiIconButton: {
        styleOverrides: {
          root: {
            variants: [
              {
                props: {color: "default"},
                style: {
                  // default.dark is a background shade in dark mode, so icons need default.main there
                  color: `var(--mui-palette-default-${dark_theme ? "main" : "dark"})`,
                },
              },
              ...dark_only(dark_theme, [{
                props: {color: "primary"},
                style: {color: PRIMARY_TEXT},
              }]),
            ],
          },
        },
      },
      MuiSwitch: {
        styleOverrides: {
          switchBase: {
            "&.MuiSwitch-colorDefault.Mui-checked": {
              color: "var(--mui-palette-default-contrastText)",
            },
            "&.MuiSwitch-colorDefault.Mui-checked + .MuiSwitch-track": {
              backgroundColor: "var(--mui-palette-default-main)",
              opacity: 0.7,
            },
          },
        },
      },
      MuiSlider: {
        styleOverrides: {
          root: {
            "& .MuiSlider-thumbColorDefault": {
              backgroundColor: "var(--mui-palette-default-contrastText)",
            },
            variants: [
              {
                props: {color: "default"},
                style: {
                  color: "var(--mui-palette-default-dark)",
                },
              },
            ],
          },
        },
      },
      MuiToggleButton: {
        styleOverrides: {
          root: {
            "&.MuiToggleButton-default.Mui-selected": {
              backgroundColor: "var(--mui-palette-default-light)",
              color: "var(--mui-palette-default-dark)",
            },
            variants: dark_only(dark_theme, [{
              props: {color: "primary"},
              style: {"&.Mui-selected": {color: PRIMARY_TEXT}},
            }]),
          },
        },
      },
      MuiFab: {
        styleOverrides: {
          root: {
            "&.MuiFab-default": {
              color: "var(--mui-palette-default-main)",
              backgroundColor: "var(--mui-palette-default-contrastText)",
            },
          }
        },
      },
      MuiTab: {
        styleOverrides: {
          root: {
            "&.MuiTab-textColorDefault": {
              color: "var(--mui-palette-default-main)"
            },
            ...(dark_theme && {
              "&.MuiTab-textColorPrimary.Mui-selected": {color: PRIMARY_TEXT},
            }),
          }
        }
      },
      MuiTabs: {
        styleOverrides: {
          indicator: {
            variants: dark_only(dark_theme, [{
              props: {indicatorColor: "primary"},
              style: {backgroundColor: PRIMARY_TEXT},
            }]),
          },
        },
      },
      MuiTypography: {
        styleOverrides: {
          root: {
            variants: dark_only(dark_theme, [{
              props: {color: "primary"},
              style: {color: PRIMARY_TEXT},
            }]),
          },
        },
      },
      MuiFormLabel: {
        styleOverrides: {
          root: {
            variants: dark_only(dark_theme, [{
              props: {color: "primary"},
              style: {"&.Mui-focused": {color: PRIMARY_TEXT}},
            }]),
          },
        },
      },
      MuiFormHelperText: {
        styleOverrides: {
          root: {whiteSpace: "pre-line"},
        },
      },
      MuiTooltip: {
        styleOverrides: {
          tooltip: {whiteSpace: "pre-line"},
        },
      },
      MuiOutlinedInput: {
        styleOverrides: {
          root: {
            variants: dark_only(dark_theme, [{
              props: {color: "primary"},
              style: {"&.Mui-focused:not(.Mui-error) .MuiOutlinedInput-notchedOutline": {borderColor: PRIMARY_TEXT}},
            }]),
          },
        },
      },
      MuiLink: {
        styleOverrides: {
          root: {
            variants: dark_only(dark_theme, [{
              props: {color: "primary"},
              // Link applies its color through sx, which only a more specific selector beats.
              style: {
                "&&": {color: PRIMARY_TEXT},
                "--Link-underlineColor": `color-mix(in srgb, ${PRIMARY_TEXT} 40%, transparent)`,
              },
            }]),
          },
        },
      },
      MuiChip: {
        styleOverrides: {
          root: {
            variants: dark_only(dark_theme, [{
              props: {variant: "outlined", color: "primary"},
              style: {
                color: PRIMARY_TEXT,
                "& .MuiChip-deleteIcon": {color: PRIMARY_TEXT_MUTED},
                "& .MuiChip-deleteIcon:hover": {color: PRIMARY_TEXT},
              },
            }]),
          },
        },
      },
      MuiButton: {
        styleOverrides: {
          root: {
            variants: [
              {
                props: {variant: "contained", color: "default"},
                style: {
                  backgroundColor: `var(--mui-palette-default-${dark_theme ? "dark": "contrastText"})`,
                  color: `var(--mui-palette-default-${dark_theme ? "contrastText" : "main"})`,
                  "&:hover": {
                    backgroundColor: "var(--mui-palette-default-light)",
                    color: "var(--mui-palette-default-dark)",
                  },
                },
              },
              {
                props: {variant: "outlined", color: "default"},
                style: {
                  borderColor: "var(--mui-palette-default-main)",
                  color: "var(--mui-palette-default-main)",
                  // default.light is a near-white grey in dark mode, so outlined and text buttons hover with the action tint there
                  "&:hover": dark_theme ? {
                    backgroundColor: "var(--mui-palette-action-hover)",
                  } : {
                    backgroundColor: "var(--mui-palette-default-light)",
                    color: "var(--mui-palette-default-dark)"
                  },
                },
              },
              {
                props: {variant: "text", color: "default"},
                style: {
                  color: "var(--mui-palette-default-main)",
                  "&:hover": dark_theme ? {
                    backgroundColor: "var(--mui-palette-action-hover)",
                  } : {
                    backgroundColor: "var(--mui-palette-default-light)",
                    color: "var(--mui-palette-default-dark)",
                  },
                },
              },
              ...dark_only(dark_theme, [
                {
                  props: {variant: "text", color: "primary"},
                  style: {"--variant-textColor": PRIMARY_TEXT},
                },
                {
                  props: {variant: "outlined", color: "primary"},
                  style: {"--variant-outlinedColor": PRIMARY_TEXT},
                },
              ]),
            ],
            textTransform: "none",
          },
        },
      },
      MuiMultiSectionDigitalClock: {
        styleOverrides: {
          root: {
            minWidth: "165px"
          }
        }
      }
    }
  }
  return config
}

const render_page_css = (theme) => {
  const style_objs = theme.generateStyleSheets()
  return style_objs.map((obj) => {
    return Object.entries(obj).map(([selector, vars]) => {
      const varLines = Object.entries(vars)
        .map(([key, val]) => `  ${key}: ${val};`)
        .join("\n");
      return `:root, ${selector} {\n${varLines}\n}`;
    }).join("\n\n");
  }).join("\n\n");
}

export const apply_global_css = (model, view, theme) => {
  const template_style_el = document.querySelector("#template-styles")
  const managed = React.useRef(false)

  React.useEffect(() => {
    let global_style_el = document.querySelector("#global-styles-panel-mui")
    if (global_style_el) {
      return
    }
    for (const root of view.model.document.roots()) {
      if (root === view.model) {
        global_style_el = document.createElement("style")
        global_style_el.id = "global-styles-panel-mui"
        global_style_el.textContent = render_theme_css(theme)
        if (template_style_el) {
          document.head.insertBefore(global_style_el, template_style_el)
        } else {
          document.head.appendChild(global_style_el)
        }
        const page_style_el = document.createElement("style")
        page_style_el.id = "page-style"
        page_style_el.textContent = render_page_css(theme)
        if (template_style_el) {
          document.head.insertBefore(page_style_el, template_style_el)
        } else {
          document.head.appendChild(page_style_el)
        }
        managed.current = true
        break
      }
    }
  }, [])

  React.useEffect(() => {
    if (managed.current) {
      const global_style_el = document.querySelector("#global-styles-panel-mui")
      if (global_style_el) {
        global_style_el.textContent = render_theme_css(theme)
      }
      const page_style_el = document.querySelector("#page-style")
      if (page_style_el) {
        page_style_el.textContent = render_page_css(theme)
      }
    }
  }, [theme])
}

// With scoped=true the styles go into the view's shadow root, so a component
// that does not own the document (e.g. a Page in a notebook output) cannot
// restyle the rest of the page.
export const setup_global_styles = (view, theme, custom_theme={}, scoped=false, standalone=false) => {
  const doc = view.model.document
  const target = scoped ? view.shadow_el : document.head
  const anchor_el = scoped ? view.container : document.querySelector("#template-styles")
  const insert = (el) => {
    if (anchor_el && anchor_el.parentNode === target) {
      target.insertBefore(el, anchor_el)
    } else {
      target.appendChild(el)
    }
  }
  let global_style_el = target.querySelector("#global-styles-panel-mui")
  const theme_ref = React.useRef(theme)
  const custom_theme_ref = React.useRef(custom_theme)
  custom_theme_ref.current = custom_theme
  if (!global_style_el) {
    global_style_el = document.createElement("style")
    global_style_el.id = "global-styles-panel-mui"
    insert(global_style_el)
  }
  let page_style_el = target.querySelector("#page-style")
  if (!page_style_el) {
    page_style_el = document.createElement("style")
    page_style_el.id = "page-style"
    insert(page_style_el)
  }

  React.useEffect(() => {
    const cb = (e) => {
      if (e.kind !== "ModelChanged") {
        return
      }
      const value = e.value
      const models = []
      if (Array.isArray(value)) {
        value.forEach(v => {
          if (v && v.document === doc) {
            models.push(v)
          }
        })
      } else if (value && value.document === doc) {
        models.push(value)
      }
      if (models.length === 0) {
        return
      }
      const theme = theme_ref.current
      const dark = theme.palette.mode === "dark"
      const font_family = Array.isArray(theme.typography.fontFamily) ? (
        theme.typography.fontFamily.join(", ")
      ) : (
        theme.typography.fontFamily
      )
      const custom_theme = custom_theme_ref.current
      models.forEach(model => {
        model.references().forEach((ref) => {
          apply_bokeh_theme(ref, theme, dark, font_family, custom_theme, standalone)
        })
        apply_bokeh_theme(model, theme, dark, font_family, custom_theme, standalone)
      })
    }
    doc.on_change(cb)
    return () => doc.remove_on_change(cb)
  }, [])

  React.useEffect(() => {
    theme_ref.current = theme
    const dark = theme.palette.mode === "dark"
    const font_family = Array.isArray(theme.typography.fontFamily) ? (
      theme.typography.fontFamily.join(", ")
    ) : (
      theme.typography.fontFamily
    )
    doc.all_models.forEach(model => apply_bokeh_theme(model, theme, dark, font_family, custom_theme, standalone))
    global_style_el.textContent = render_theme_css(theme)
    page_style_el.textContent = render_page_css(theme)
  }, [theme, scoped])
}

export const install_theme_hooks = (props) => {
  const [dark_theme, setDarkTheme] = props.model.useState("dark_theme")
  use_outlined_label_space(props.view)

  // ALERT: Unclear why this is needed, the dark_theme state variable
  // on it's own does not seem stable
  const dark_ref = React.useRef(dark_theme)
  React.useEffect(() => {
    dark_ref.current = dark_theme
  }, [dark_theme])

  // Apply .mui-dark or .mui-light to the container
  const themeClass = `mui-${dark_theme ? "dark" : "light"}`
  const inverseClass = `mui-${dark_theme ? "light" : "dark"}`
  props.view.container.className = `${props.view.container.className.replace(inverseClass, "").replace(themeClass, "").trim()} ${themeClass}`.trim()

  const merge_theme_configs = (view, dark) => {
    const color_scheme = dark ? "dark" : "light"
    let current = view
    let prev = null
    const theme_configs = []
    const views = []
    while (current != null) {
      const is_header = current.model.class_name === "Page" && prev && current.model.data.header.includes(prev.model)
      if (current.model?.data?.theme_config !== undefined) {
        const config = current.model.data.theme_config
        views.push(current)
        if (is_header) {
          const primary_color = config?.palette?.primary?.main ?? config?.[color_scheme]?.palette?.primary?.main
          let skip = current.model.data.header_color === "paper"
          const header_color = primary_color ?? "#0072b5"
          const header_bg = luminance(header_color) < 164 ? "#ffffff" : "#000000"
          if (current.model.data.sx && current.model.data.sx[".MuiAppBar-root"] != null) {
            const header_sx = current.model.data.sx[".MuiAppBar-root"]
            skip = header_sx.bgcolor === "primary.contrastText" && header_sx.color == "primary.main"
          }
          if (!skip) {
            theme_configs.push({
              palette: {
                default: {main: header_bg},
                primary: {main: header_bg, contrastText: header_color, text: header_bg},
                background: {
                  default: header_color,
                  paper: header_color
                },
                text: {primary: header_bg}
              }
            })
          }
        }
        if (config !== null) {
          theme_configs.push((config.dark && config.light) ? config[color_scheme] : config)
        }
      }
      prev = current
      current = current.parent
    }
    const merged = theme_configs.reverse().reduce((acc, config) => deepmerge(acc, config), {})
    return [merged, views]
  }

  // The theme config is merged during render, so a dark mode switch builds
  // the theme once, and the theme only changes when the merged config does.
  const [config_version, setConfigVersion] = React.useState(0)
  const theme_config = React.useMemo(
    () => merge_theme_configs(props.view, dark_theme)[0], [dark_theme, config_version]
  )
  const theme_key = React.useMemo(
    () => JSON.stringify([theme_config, dark_theme]), [theme_config, dark_theme]
  )
  const theme = React.useMemo(
    () => cached_theme(props, theme_config, dark_theme), [theme_key]
  )

  React.useEffect(() => {
    const [_, views] = merge_theme_configs(props.view, dark_ref.current)
    const cb = () => setConfigVersion(v => v + 1)
    // A Page's header_color decides whether its header inverts the palette.
    const watched = (view) => view.model.class_name === "Page" ? ["theme_config", "header_color"] : ["theme_config"]
    for (const view of views) {
      view.model_proxy.on(watched(view), cb)
    }
    return () => {
      for (const view of views) {
        view.model_proxy.off(watched(view), cb)
      }
    }
  }, [])

  // The theme is shared by the whole page. A component publishes its
  // dark_theme to dark_mode when it was set explicitly, as long as the page
  // theme was not switched yet, and whenever it changes other than by
  // following dark_mode. Followers switch locally without syncing, Python
  // brings their state in line in a single batch. Owners of the session
  // theme (Page) sync their own switch to Python.
  const [explicit] = props.model.useState("_dark_theme_explicit")
  const owner = Boolean(props.view.model.esm_constants?.session_theme_owner)
  const followed_ref = React.useRef(null)
  const follow_dark_mode = (dark) => {
    followed_ref.current = dark
    if (owner) {
      setDarkTheme(dark)
    } else {
      props.view.model.data.setv({dark_theme: dark}, {sync: false})
    }
  }
  const mounted_ref = React.useRef(false)
  React.useEffect(() => {
    if (!mounted_ref.current) {
      mounted_ref.current = true
      const value = dark_mode.get_value()
      if ((explicit && !dark_mode.switched) || value == null) {
        dark_mode.set_value(dark_theme)
      } else if (value !== dark_theme) {
        followed_ref.current = value
        setDarkTheme(value)
      }
    } else if (dark_theme !== followed_ref.current) {
      dark_mode.switched = true
      dark_mode.set_value(dark_theme)
    }
  }, [dark_theme])

  React.useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    if (params.get("theme") === "dark") {
      setDarkTheme(true)
    }

    const cb = (val) => follow_dark_mode(val)
    if (document.documentElement.dataset.themeManaged === "true") {
      dark_mode.subscribe(cb)
      return () => dark_mode.unsubscribe(cb)
    }
    const style_el = document.createElement("style")
    style_el.id = "styles-panel-mui"
    props.view.shadow_el.insertBefore(style_el, props.view.container)
    style_el.textContent = render_theme_css(theme)

    // Without a theme-managed document (e.g. a Page in a notebook or docs page)
    // there is no global dark_mode to follow, so track the enclosing Page.
    let page = props.view.parent
    while (page != null && page.model.class_name !== "Page") {
      page = page.parent
    }
    if (page == null) {
      return
    }
    const sync = () => follow_dark_mode(page.model.data.dark_theme)
    sync()
    page.model_proxy.on("dark_theme", sync)
    return () => page.model_proxy.off("dark_theme", sync)
  }, [])

  React.useEffect(() => {
    const cb = (dark) => dark != null && setDarkTheme(dark)
    const unwatch = watch_host_theme(cb)
    cb(host_theme.get_value())
    return unwatch
  }, [])

  React.useEffect(() => {
    const style_el = props.view.shadow_el.querySelector("#styles-panel-mui")
    if (style_el) {
      style_el.textContent = render_theme_css(theme)
    }
  }, [theme])

  // A theme-managed document only renders the theme variables globally, so
  // a component that sets its own code theme scopes it to its children.
  React.useEffect(() => {
    let style_el = props.view.shadow_el.querySelector("#styles-panel-mui-code")
    const config = props.view.model.data.theme_config
    const own_code = config != null && [config, config.light, config.dark].some((c) => c?.code != null)
    if (document.documentElement.dataset.themeManaged !== "true" || !own_code) {
      style_el?.remove()
      return
    }
    if (style_el == null) {
      style_el = document.createElement("style")
      style_el.id = "styles-panel-mui-code"
      props.view.shadow_el.insertBefore(style_el, props.view.container)
    }
    style_el.textContent = `:host {\n      ${render_code_css(theme)}\n    }`
  }, [theme])
  return theme
}

const BaselineCache = React.createContext(null)

/**
 * Renders MUI's CssBaseline once per style root. Its global rules go wherever
 * the emotion cache inserts styles, so a component whose nearest ancestor with
 * a baseline uses the same cache, e.g. one rendered into its parent's React
 * tree without a shadow root of its own, skips it. Thousands of copies of the
 * baseline's `*`, `html` and `body` rules in one root make style
 * recalculation very slow.
 */
export const StyleRootBaseline = withEmotionCache(({children}, cache) => {
  const ancestor_cache = React.useContext(BaselineCache)
  return (
    <BaselineCache.Provider value={cache}>
      {ancestor_cache === cache ? null : <CssBaseline/>}
      {children}
    </BaselineCache.Provider>
  )
})

// Panel only wraps components in an error boundary in dev mode, so without
// one a component that throws while rendering unmounts its React root for
// good, together with any children rendered into it. The boundary keeps the
// root alive and retries once the model changes, e.g. when Python replaces
// the offending value.
export class ComponentErrorBoundary extends React.Component {
  constructor(props) {
    super(props)
    this.state = {error: null}
    this._reset = () => {
      if (this.state.error != null) {
        this.setState({error: null})
      }
    }
  }

  static getDerivedStateFromError(error) {
    return {error}
  }

  componentDidMount() {
    this.props.view?.model?.data?.change.connect(this._reset)
  }

  componentWillUnmount() {
    this.props.view?.model?.data?.change.disconnect(this._reset)
  }

  componentDidCatch(error) {
    const name = this.props.view?.model?.class_name ?? "component"
    console.error(`panel-material-ui: ${name} failed to render`, error)
  }

  render() {
    if (this.state.error != null && this.props.view?.model?.dev) {
      // In dev mode Panel's own boundary shows the formatted error.
      throw this.state.error
    }
    return this.state.error == null ? this.props.children : null
  }
}

export function isNumber(obj) {
  return toString.call(obj) === "[object Number]"
}

const HOLD_HEIGHT_TIMEOUT = 2000
const CONTENT_HEIGHT_MODES = new Set([null, undefined, "fixed", "stretch_width"])

function content_sized(model) {
  return model.height == null && model.height_policy !== "max" && CONTENT_HEIGHT_MODES.has(model.sizing_mode)
}

// Child models the layout intends to mount, excluding children it omits such
// as inactive tabs, collapsed bodies or closed overlays. Returns null for
// views whose mounting contract is unknown so callers check only mounted
// or tracked descendants.
function intended_child_models(view) {
  const data = view.model?.data
  const children = view.model?.children
  if (data == null || !Array.isArray(children)) {
    return null
  }
  if (
    children.includes("_slots") ||
    (children.includes("small") && children.includes("large")) ||
    (children.includes("attached") && !children.includes("objects"))
  ) {
    return null
  }
  const models = new Set()
  const add = (value) => {
    if (value != null) {
      models.add(value)
    }
  }
  for (const name of children) {
    if (name === "attached") {
      continue
    }
    const value = data[name]
    if (value == null) {
      continue
    }
    if (name === "objects" && Array.isArray(value)) {
      if ("active" in data && "_names" in data) {
        if (Array.isArray(data.active)) {
          for (let i = 0; i < value.length; i++) {
            if (data.active.includes(i)) {
              add(value[i])
            }
          }
        } else if (value.length > 0) {
          const active = data.active
          const index = Number.isInteger(active) && active >= 0 && active < value.length ? active : 0
          add(value[index])
        }
        continue
      }
      if ("collapsed" in data && data.collapsed) {
        continue
      }
      if ("open" in data && !data.open && (!("variant" in data) || data.variant === "temporary")) {
        continue
      }
      if (
        "status" in data &&
        typeof data.status === "string" &&
        (data.status === "closed" || data.status === "minimized" || data.status.startsWith("smallified"))
      ) {
        continue
      }
    }
    if (name === "_headers" && Array.isArray(value) && "_names" in data) {
      const names = data._names
      for (let i = 0; i < value.length; i++) {
        if (!names?.[i]) {
          add(value[i])
        }
      }
      continue
    }
    if (name === "toolbar" && data.active === false) {
      continue
    }
    if (name === "header" && data.hide_header) {
      continue
    }
    if ((name === "actions" || name === "primary_action") && "open" in data && !data.open) {
      continue
    }
    if (Array.isArray(value)) {
      for (const item of value) {
        add(item)
      }
    } else {
      add(value)
    }
  }
  return models
}

// Whether a child view and all intended nested descendants have mounted,
// finished rendering and stopped drawing (e.g. Tabulator's `is_drawing`).
function view_ready(parent, view) {
  if (view == null || view.is_destroyed || !view.el?.isConnected) {
    return false
  }
  const shadow = view.model?.use_shadow_dom || view.react_root === undefined
  if (shadow && parent?._child_rendered != null && parent._child_rendered.get(view) !== true) {
    return false
  }
  if (!view.has_finished() || view.is_drawing === true) {
    return false
  }
  return children_ready(view)
}

function children_ready(view) {
  const intended = intended_child_models(view)
  if (intended != null) {
    for (const model of intended) {
      const child_view = view.get_child_view?.(model)
      if (!view_ready(view, child_view)) {
        return false
      }
    }
    return true
  }
  for (const child_view of view.child_views ?? []) {
    if (child_view.is_destroyed) {
      continue
    }
    if (child_view.el?.isConnected || view._child_rendered?.has(child_view)) {
      if (!view_ready(view, child_view)) {
        return false
      }
    }
  }
  return true
}

// The layout's own elements that are scrolled, skipping the children's.
function scrolled_elements(el, child_els) {
  const found = []
  const walk = (node) => {
    if (node.scrollTop > 0) {
      found.push(node)
    }
    for (const child of node.children) {
      if (!child_els.has(child)) {
        walk(child)
      }
    }
  }
  walk(el)
  if (el.shadowRoot != null) {
    walk(el.shadowRoot)
  }
  return found
}

/**
 * Keeps a layout at its current height and scroll position while new
 * children render.
 *
 * Panel builds the views of new children asynchronously and the old
 * children are unmounted in the same commit that mounts the new ones, so
 * a layout whose height follows its content can collapse for a few frames
 * before the new children have rendered, making the page below jump, and a
 * scrolled layout is clamped to the shorter content and loses its scroll
 * offset. When a children property changes (the change signal fires before
 * the old views are touched) the host's current CSS height is pinned as
 * min-height and the scrollable extent of the scrolled elements is kept
 * with a spacer. Both are released once the new child views the layout
 * mounts have finished rendering and their height has settled, or after a
 * timeout.
 */
export function use_hold_height(view) {
  React.useEffect(() => {
    const data = view.model.data
    const names = (view.model.children || []).filter((name) => data.properties[name] != null)
    if (!names.length || typeof view.on_child_render !== "function") {
      return
    }
    let held = null

    // Keeps the scrollable extent of an element at what it was, so the
    // browser does not clamp its offset while the old children are gone.
    // Whatever then scrolls it, e.g. an explicit scroll position, applies
    // to the full range.
    const hold_extent = (node) => {
      const spacer = document.createElement("div")
      spacer.style.cssText = `position:absolute;left:0;top:${node.scrollHeight - 1}px;width:1px;height:1px;visibility:hidden;pointer-events:none`
      const previous = node.style.position
      if (getComputedStyle(node).position === "static") {
        node.style.position = "relative"
      }
      // A shadow host only renders what is in its shadow root.
      (node.shadowRoot ?? node).appendChild(spacer)
      return {node, spacer, previous, position: node.style.position}
    }

    const release = () => {
      if (held == null) {
        return
      }
      clearTimeout(held.timer)
      cancelAnimationFrame(held.frame)
      if (held.pin != null && held.el.style.minHeight === held.pin.value) {
        held.el.style.minHeight = held.pin.previous
      }
      for (const {node, spacer, previous, position} of held.extents) {
        spacer.remove()
        if (node.style.position === position) {
          node.style.position = previous
        }
      }
      held = null
    }

    const pin = () => {
      if (held != null) {
        // A further change while holding keeps the original height.
        clearTimeout(held.timer)
        cancelAnimationFrame(held.frame)
        held.frame = 0
        held.frames = 0
        held.timer = setTimeout(release, HOLD_HEIGHT_TIMEOUT)
        return
      }
      const el = view.el
      if (el == null || !el.isConnected) {
        return
      }
      let pinned = null
      if (content_sized(view.model)) {
        // The used CSS height, unlike the bounding box, is not scaled by
        // transforms and is in the box model min-height applies to.
        const height = parseFloat(getComputedStyle(el).height)
        if (height > 0) {
          pinned = {previous: el.style.minHeight, value: null}
          el.style.minHeight = `${height}px`
          pinned.value = el.style.minHeight
        }
      }
      const child_els = new Set([...(view.child_views ?? [])].map((v) => v.el))
      // A view that anchors its own scroll offset to the children it keeps,
      // like the Feed, opts out of the held extent, which would distort it.
      const scrolled = view.manages_scroll_anchor ? [] : scrolled_elements(el, child_els)
      if (pinned == null && !scrolled.length) {
        return
      }
      const extents = scrolled.map(hold_extent)
      held = {
        el,
        pin: pinned,
        extents,
        timer: setTimeout(release, HOLD_HEIGHT_TIMEOUT),
        frame: 0,
        frames: 0,
      }
    }

    // Called once per children property in each update pass; release once the
    // intended visible child views (and their nested views) have mounted,
    // finished rendering and been painted.
    const settle = () => {
      if (held == null) {
        return
      }
      cancelAnimationFrame(held.frame)
      held.frames = 0
      const check = () => {
        if (held == null) {
          return
        }
        if (view.is_destroyed || !held.el.isConnected) {
          release()
          return
        }
        held.frames = children_ready(view) ? held.frames + 1 : 0
        if (held.frames >= 2) {
          release()
        } else {
          held.frame = requestAnimationFrame(check)
        }
      }
      held.frame = requestAnimationFrame(check)
    }

    const signals = names.map((name) => data.properties[name].change)
    for (const signal of signals) {
      signal.connect(pin)
    }
    for (const name of names) {
      view.on_child_render(name, settle)
    }
    return () => {
      for (const signal of signals) {
        signal.disconnect(pin)
      }
      for (const name of names) {
        view.remove_on_child_render(name, settle)
      }
      release()
    }
  }, [])
}

const FOCUSABLE = [
  "a[href]", "button", "input", "select", "textarea", "summary", "[contenteditable]:not([contenteditable=false])", "[tabindex]",
].map((selector) => `${selector}:not([tabindex="-1"]):not([disabled])`).join(",")

export function deepActiveElement() {
  let active = document.activeElement
  while (active?.shadowRoot?.activeElement) {
    active = active.shadowRoot.activeElement
  }
  return active
}

// Panel components render inside their own shadow roots, so a plain
// querySelectorAll on the paper would miss their inputs and buttons.
export function* deepFocusable(root) {
  for (const el of root.querySelectorAll("*")) {
    if (el.matches(FOCUSABLE) && el.getClientRects().length && getComputedStyle(el).visibility === "visible") {
      yield el
    }
    if (el.shadowRoot) { yield* deepFocusable(el.shadowRoot) }
  }
}

export function deepContains(container, node) {
  while (node) {
    if (node === container) { return true }
    node = node.parentNode || node.host
  }
  return false
}

export function isTextField(el) {
  return el instanceof HTMLInputElement && !el.readOnly &&
    ["text", "search", "email", "password", "tel", "url", "number"].includes(el.type)
}

function initialTarget(el, target, paper) {
  if (target === "auto") {
    return isTextField(el) || el.matches("textarea:not([readonly]):not(.ace_text-input)")
  }
  for (let node = el; node && node !== paper; node = node.parentNode || node.host) {
    if (node.classList?.contains(target)) { return true }
  }
  return false
}

// MUI sees the opener's shadow host as relatedTarget. Capture the actual
// control before the focus trap moves focus, and restore it on close.
export function useModalFocus(open, initialFocus) {
  const paperRef = React.useRef(null)
  React.useLayoutEffect(() => {
    if (!open) { return }
    const opener = deepActiveElement()
    let frame, retry
    let delay = 16
    const stop = () => {
      cancelAnimationFrame(frame)
      clearTimeout(retry)
      window.removeEventListener("keydown", stop, true)
      window.removeEventListener("pointerdown", stop, true)
    }
    const focus = () => {
      const paper = paperRef.current
      const active = deepActiveElement()
      if (paper && active !== opener && active !== document.body && active !== paper && !active?.contains(paper)) {
        stop()
        return
      }
      if (paper) {
        for (const el of deepFocusable(paper)) {
          if (initialTarget(el, initialFocus, paper)) {
            stop()
            el.focus()
            return
          }
        }
      }
      // Panel mounts child views asynchronously. Back off for about two seconds.
      if (delay <= 1024) {
        retry = setTimeout(focus, delay)
        delay *= 2
      } else {
        stop()
      }
    }
    if (initialFocus !== "paper") {
      // A click on text or padding can leave focus on the paper.
      window.addEventListener("keydown", stop, true)
      window.addEventListener("pointerdown", stop, true)
      frame = requestAnimationFrame(focus)
    }
    return () => {
      stop()
      const paper = paperRef.current
      const active = deepActiveElement()
      if (opener?.isConnected && (active == null || active === document.body || deepContains(paper, active) || active.contains(paper))) {
        opener.focus({preventScroll: true})
      }
    }
  }, [open])
  return paperRef
}

// Panel renders a child model listed more than once a single time, so the
// rendered children may not line up with the list of child models.
export function child_model(models, child, index) {
  const model = models[index]
  if (model == null || child?.props?.id == null || model.id === child.props.id) {
    return model
  }
  return models.find((m) => m.id === child.props.id)
}

const flex_directions = new WeakMap()

export function apply_flex(view, direction) {
  if (view == null) {
    return
  }
  // Child sizing can change without a parent layout update. Bokeh disconnects
  // the listener when the child view is removed.
  if (!flex_directions.has(view)) {
    const {width, height, width_policy, height_policy, sizing_mode, align} = view.model.properties
    view.on_change([width, height, width_policy, height_policy, sizing_mode, align].filter(Boolean), () => {
      apply_flex(view, flex_directions.get(view))
    })
  }
  flex_directions.set(view, direction)
  const sizing = view.box_sizing()
  const flex = (() => {
    const policy = direction == "row" ? sizing.width_policy : sizing.height_policy
    const size = direction == "row" ? sizing.width : sizing.height
    const basis = size != null ? (isNumber(size) ? `${size}px` : size) : "auto"
    switch (policy) {
      case "auto":
      case "fixed": return `0 0 ${basis}`
      case "fit": return "1 1 auto"
      case "min": return "0 1 auto"
      case "max": return "1 0 0px"
    }
  })()

  const align_self = (() => {
    const policy = direction == "row" ? sizing.height_policy : sizing.width_policy
    switch (policy) {
      case "auto":
      case "fixed":
      case "fit":
      case "min": return direction == "row" ? sizing.valign : sizing.halign
      case "max": return "stretch"
    }
  })()

  view.parent_style.replace(":host", {flex, align_self})

  // undo `width/height: 100%` and let `align-self: stretch` do the work
  if (direction == "row") {
    if (sizing.height_policy == "max") {
      view.parent_style.append(":host", {height: "auto"})
    }
  } else {
    if (sizing.width_policy == "max") {
      view.parent_style.append(":host", {width: "auto"})
    }
  }
}

export function distance_from_latest(el) {
  return el.scrollHeight - el.scrollTop - el.clientHeight
}

export function update_scroll_button(el, scroll_button_threshold, setShowScrollButton) {
  if (scroll_button_threshold <= 0) {
    setShowScrollButton(false)
    return
  }
  setShowScrollButton(distance_from_latest(el) >= scroll_button_threshold)
}

export function scroll_to_latest(el, syncingScrollRef, setScrollPosition, updateScrollButton, scrollLimit = null) {
  if (!el) {
    return false
  }
  if (scrollLimit !== null && distance_from_latest(el) > scrollLimit) {
    return false
  }
  syncingScrollRef.current = true
  el.scrollTo({top: el.scrollHeight, behavior: "instant"})
  setScrollPosition(Math.round(el.scrollTop))
  syncingScrollRef.current = false
  updateScrollButton(el)
  return true
}

export function scroll_to_child(el, child, setScrollPosition) {
  if (!el || !child) {
    return
  }
  const relativeTop = child.offsetTop - el.offsetTop + el.scrollTop
  setScrollPosition(Math.round(relativeTop))
}

export function child_at_latest(el, child) {
  if (!el || !child) {
    return false
  }
  const bottom = child.offsetTop - el.offsetTop + child.offsetHeight
  return bottom <= el.scrollTop + el.clientHeight + 1 && distance_from_latest(el) <= 1
}

export function use_latest_scroll_settlement({
  boxRef,
  pendingScrollLatestRef,
  topAnchorRef = null,
  scrollToLatest,
  latestChildAtBottom,
  onDefaultSettled = null,
  layoutUpdatedRef = null,
}) {
  const scrollFrameRef = React.useRef(null)
  const scrollStableFramesRef = React.useRef(0)
  const scrollHeightRef = React.useRef(null)
  const scrollSettledCallbackRef = React.useRef(null)
  const scrollToLatestRef = React.useRef(scrollToLatest)
  const latestChildAtBottomRef = React.useRef(latestChildAtBottom)
  const onDefaultSettledRef = React.useRef(onDefaultSettled)
  scrollToLatestRef.current = scrollToLatest
  latestChildAtBottomRef.current = latestChildAtBottom
  onDefaultSettledRef.current = onDefaultSettled

  const stopScrollLatestSettlement = React.useCallback(() => {
    if (scrollFrameRef.current !== null) {
      cancelAnimationFrame(scrollFrameRef.current)
      scrollFrameRef.current = null
    }
    scrollStableFramesRef.current = 0
    scrollHeightRef.current = null
  }, [])

  const finishScrollLatestSettlement = React.useCallback(() => {
    pendingScrollLatestRef.current = false
    scrollStableFramesRef.current = 0
    scrollHeightRef.current = null
    const callback = scrollSettledCallbackRef.current
    scrollSettledCallbackRef.current = null
    if (callback) {
      callback()
    } else if (onDefaultSettledRef.current) {
      onDefaultSettledRef.current()
    }
  }, [])

  const startScrollLatestSettlement = React.useCallback((onSettled = null, requireLayoutUpdate = false) => {
    pendingScrollLatestRef.current = true
    if (topAnchorRef) {
      topAnchorRef.current = null
    }
    scrollSettledCallbackRef.current = onSettled
    stopScrollLatestSettlement()

    const tick = (remainingFrames) => {
      scrollFrameRef.current = null
      const el = boxRef.current
      if (!el) {
        finishScrollLatestSettlement()
        return
      }

      scrollToLatestRef.current()
      const heightStable = (
        scrollHeightRef.current !== null &&
        Math.abs(el.scrollHeight - scrollHeightRef.current) <= 1
      )
      const layoutReady = !requireLayoutUpdate || layoutUpdatedRef?.current
      scrollHeightRef.current = el.scrollHeight
      if (latestChildAtBottomRef.current(el) && heightStable && layoutReady) {
        scrollStableFramesRef.current += 1
      } else {
        scrollStableFramesRef.current = 0
      }

      if (scrollStableFramesRef.current >= 30 || remainingFrames <= -600 || (remainingFrames <= 0 && !requireLayoutUpdate)) {
        finishScrollLatestSettlement()
        return
      }

      scrollFrameRef.current = requestAnimationFrame(() => tick(remainingFrames - 1))
    }

    scrollFrameRef.current = requestAnimationFrame(() => tick(240))
  }, [])

  return {startScrollLatestSettlement, stopScrollLatestSettlement, scrollSettledCallbackRef}
}

// Size parsing function matching FileDropper
function parseSizeString(sizeStr) {
  if (!sizeStr) { return null }
  const match = sizeStr.match(/^(\d+(?:\.\d+)?)\s*(KB|MB|GB)$/i);
  if (!match) { return null }

  const value = parseFloat(match[1])
  const unit = match[2].toUpperCase()

  switch (unit) {
    case "KB": return value * 1024
    case "MB": return value * 1024 * 1024
    case "GB": return value * 1024 * 1024 * 1024
    default: return null
  }
}

// File size validation function
function validateFileSize(file, maxFileSize, maxTotalFileSize, existingFiles = []) {
  const errors = [];

  if (maxFileSize) {
    const maxFileSizeBytes = typeof maxFileSize === "string" ? parseSizeString(maxFileSize) : maxFileSize
    if (maxFileSizeBytes && file.size > maxFileSizeBytes) {
      errors.push(`File "${file.name}" (${formatBytes(file.size)}) exceeds maximum file size of ${formatBytes(maxFileSizeBytes)}`);
    }
  }

  if (maxTotalFileSize) {
    const maxTotalSizeBytes = typeof maxTotalFileSize === "string" ? parseSizeString(maxTotalFileSize) : maxTotalFileSize
    if (maxTotalSizeBytes) {
      const otherSize = existingFiles.reduce((sum, f) => (f === file ? sum : sum + f.size), 0)
      const totalSize = otherSize + file.size
      if (totalSize > maxTotalSizeBytes) {
        errors.push(`Adding "${file.name}" would exceed maximum total size of ${formatBytes(maxTotalSizeBytes)}`)
      }
    }
  }

  return errors;
}

// Format bytes for display
export function formatBytes(bytes) {
  if (bytes === 0) { return "0 B" }
  const k = 1024
  const sizes = ["B", "KB", "MB", "GB"]
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return `${parseFloat((bytes / k**i).toFixed(2))} ${sizes[i]}`
}

// Chunked upload function using FileDropper's protocol
export async function uploadFileChunked(file, model, chunkSize = 10 * 1024 * 1024, setProgress = null, combined_chunks = null, index = null, chunk_offset = 0, signal = null) {
  // Empty files are still sent as a single empty chunk
  const total_chunks = Math.max(1, Math.ceil(file.size / chunkSize))

  for (let chunkIndex = 0; chunkIndex < total_chunks; chunkIndex++) {
    const start = chunkIndex * chunkSize;
    const end = Math.min(start + chunkSize, file.size)
    const chunk = file.slice(start, end)

    // Read chunk as ArrayBuffer
    const arrayBuffer = await new Promise((resolve, reject) => {
      const reader = new FileReader()
      reader.onload = () => resolve(reader.result)
      reader.onerror = reject
      reader.readAsArrayBuffer(chunk)
    });

    // Uploads can be revoked while the FileReader is busy.
    signal?.throwIfAborted()
    model.send_msg({
      type: "status",
      status: "upload_event",
      chunk: chunkIndex + 1, // 1-indexed
      data: arrayBuffer,
      name: file.name,
      index,
      total_chunks,
      mime_type: file.type
    })
    if (setProgress) {
      setProgress(((chunk_offset + chunkIndex + 1) / (combined_chunks ?? total_chunks)) * 100)
    }
  }
}

export function waitForRef(ref, interval = 100, timeout = 60000, signal = null) {
  return new Promise((resolve, reject) => {
    const start = Date.now();
    const id = setInterval(() => {
      if (signal?.aborted) {
        clearInterval(id)
        reject(signal.reason)
      } else if (ref.current !== null && ref.current !== undefined) {
        clearInterval(id)
        const value = ref.current
        ref.current = null
        resolve(value)
      } else if (Date.now() - start > timeout) {
        ref.current = null
        clearInterval(id)
        reject(new Error("Timeout waiting for upload."));
      }
    }, interval);
  });
}

// New chunked file processing function
export async function processFilesChunked(files, model, maxFileSize, maxTotalFileSize, chunkSize = 10 * 1024 * 1024, setProgress = null, final_ref = null, signal = null) {
  try {
    const fileArray = Array.from(files);

    // Validate file sizes on frontend
    let combined_chunks = 0
    for (const file of fileArray) {
      const sizeErrors = validateFileSize(file, model.max_file_size, model.max_total_file_size, fileArray);
      if (sizeErrors.length > 0) {
        throw new Error(sizeErrors.join("; "))
      }
      combined_chunks += Math.max(1, Math.ceil(file.size / chunkSize))
    }

    if (final_ref) {
      final_ref.current = null
    }
    model.send_msg({status: "initializing", type: "status"})

    // Upload all files using chunked protocol
    let chunk_offset = 0
    for (const [index, file] of fileArray.entries()) {
      await uploadFileChunked(file, model, chunkSize, setProgress, combined_chunks, index, chunk_offset, signal)
      chunk_offset += Math.max(1, Math.ceil(file.size / chunkSize))
    }

    model.send_msg({status: "finished", type: "status"})
    if (setProgress) {
      setProgress(null)
    }
    if (final_ref) {
      const reply = await waitForRef(final_ref, undefined, undefined, signal)
      if (reply?.status === "error") {
        // The server rejected the upload and already discarded it
        const error = new Error(reply.error)
        error.rejected = true
        throw error
      }
    }
    return fileArray.length
  } catch (error) {
    if (!error.rejected && !signal?.aborted) {
      model.send_msg({status: "error", error: error.message, type: "status"})
    }
    throw error
  }
}

export function isFileAccepted(file, accept) {
  if (!accept || accept.length === 0) {
    return true
  }
  const acceptedTypes = accept.split(",").map(type => type.trim())
  const fileName = file.name
  const fileType = file.type

  return acceptedTypes.some(acceptedType => {
    // Handle file extensions (e.g., ".jpg", ".png")
    if (acceptedType.startsWith(".")) {
      return fileName.toLowerCase().endsWith(acceptedType.toLowerCase())
    }

    // Handle MIME types (e.g., "image/*", "image/jpeg")
    if (acceptedType.includes("/")) {
      if (acceptedType.endsWith("/*")) {
        // Handle wildcard MIME types (e.g., "image/*")
        const baseType = acceptedType.slice(0, -2)
        return fileType.startsWith(baseType)
      } else {
        // Handle exact MIME types (e.g., "image/jpeg")
        return fileType === acceptedType
      }
    }
    return false
  })
}

// While the user is typing, value_input updates coming back from the server
// may answer an earlier keystroke, so they are only applied once typing has
// paused for this many milliseconds, or the input loses focus.
export const TYPING_IDLE_MS = 300

/**
 * Local draft for a text input bound to value_input/value. Server updates of
 * value_input are deferred while the user is typing or composing with an IME,
 * so stale echoes cannot overwrite newer keystrokes or break a composition.
 *
 * @returns {{draft: string, inputProps: Object}} the text to render and the
 * event handlers to spread onto the MUI TextField.
 */
export function useDraftInput(model, {multiline = false} = {}) {
  const [value_input, setValueInput] = model.useState("value_input")
  const [, setValue] = model.useState("value")
  const [draft, setDraft] = React.useState(value_input ?? "")
  const draftRef = React.useRef(draft)
  const focusedRef = React.useRef(false)
  const composingRef = React.useRef(false)
  const lastEditRef = React.useRef(0)
  const syncTimerRef = React.useRef(null)
  const dirtyRef = React.useRef(false)
  const commitIdRef = React.useRef(0)

  const updateDraft = (text) => {
    draftRef.current = text
    setDraft(text)
  }

  const syncFromModel = () => {
    clearTimeout(syncTimerRef.current)
    const remote = model.value_input ?? ""
    if (remote === draftRef.current) {
      return
    }
    // A watcher can answer a commit after the user has edited or submitted again.
    const reply = model.data._commit_id
    if (reply && (reply < commitIdRef.current || (reply === commitIdRef.current && dirtyRef.current))) {
      model.data.setv({value_input: draftRef.current}, {sync: false})
      return
    }
    if (!focusedRef.current) {
      dirtyRef.current = false
      updateDraft(remote)
    } else if (!composingRef.current) {
      const idle = Date.now() - lastEditRef.current
      if (idle >= TYPING_IDLE_MS) {
        dirtyRef.current = false
        updateDraft(remote)
      } else {
        syncTimerRef.current = setTimeout(syncFromModel, TYPING_IDLE_MS - idle)
      }
    }
    // While composing, compositionend re-runs the sync
  }

  React.useEffect(syncFromModel, [value_input])
  React.useEffect(() => () => clearTimeout(syncTimerRef.current), [])

  const commit = (value) => {
    dirtyRef.current = false
    // Notify jslink locally. Only the event commits to Python, even if the
    // server's last value property already equals the text being committed.
    if (typeof model.data?.setv === "function") {
      model.data.setv({value}, {sync: false})
    } else {
      setValue(value)
    }
    return {value, id: ++commitIdRef.current}
  }

  const isFieldTarget = (target) => target?.tagName === "INPUT" || target?.tagName === "TEXTAREA"

  const inputProps = {
    onBlur: (event) => {
      if (!isFieldTarget(event.target)) {
        return
      }
      focusedRef.current = false
      if (dirtyRef.current) {
        model.send_event("commit", new CustomEvent("commit", {detail: commit(draftRef.current)}))
      }
      syncFromModel()
    },
    onChange: (event) => {
      if (!isFieldTarget(event.target)) {
        return
      }
      lastEditRef.current = Date.now()
      dirtyRef.current = true
      updateDraft(event.target.value)
      setValueInput(event.target.value)
    },
    onCompositionEnd: () => {
      composingRef.current = false
      lastEditRef.current = Date.now()
      syncFromModel()
    },
    onCompositionStart: () => { composingRef.current = true },
    onFocus: (event) => {
      if (!isFieldTarget(event.target)) {
        return
      }
      focusedRef.current = true
    },
    onKeyDown: (event) => {
      if (!isFieldTarget(event.target)) {
        return
      }
      if (event.key !== "Enter" || (multiline && !event.shiftKey)) {
        return
      }
      // An Enter the IME consumes (confirming a candidate) arrives as keyCode 229,
      // in Safari even after compositionend. Phone keyboards keep the word being
      // typed open as a composition, so an Enter with its own keyCode during one
      // is a real Enter, as in MUI's Autocomplete.
      if (event.keyCode === 229) {
        return
      }
      if (multiline) {
        event.preventDefault()
      }
      const committed = typeof event.target?.value === "string" ? event.target.value : draftRef.current
      if (committed !== draftRef.current) {
        updateDraft(committed)
        setValueInput(committed)
      }
      const detail = commit(committed)
      model.send_event("enter", {
        type: event.type,
        altKey: event.altKey,
        charCode: event.charCode,
        ctrlKey: event.ctrlKey,
        key: event.key,
        keyCode: event.keyCode,
        locale: event.locale,
        location: event.location,
        metaKey: event.metaKey,
        repeat: event.repeat,
        shiftKey: event.shiftKey,
        which: event.which,
        target: event.target,
        currentTarget: event.currentTarget,
        detail,
      })
    },
  }
  return {draft, inputProps}
}

/**
 * Parses an icon name with optional variant suffix and returns the baseClassName and clean icon name.
 *
 * @param {string} iconName - Icon name with optional suffix (e.g., "lightbulb_outlined", "lightbulb_rounded", "lightbulb")
 * @returns {{baseClassName: string, iconName: string}} - Object with baseClassName and the clean icon name
 *
 * @example
 * parseIconName("lightbulb_outlined") // {baseClassName: "material-icons-outlined", iconName: "lightbulb"}
 * parseIconName("lightbulb_rounded") // {baseClassName: "material-icons-rounded", iconName: "lightbulb"}
 * parseIconName("lightbulb") // {baseClassName: "material-icons", iconName: "lightbulb"}
 */
export function parseIconName(iconName, dflt = "") {
  if (!iconName || typeof iconName !== "string") {
    return {baseClassName: "material-icons", iconName: iconName || ""}
  }

  // Material Icons variants: outlined, rounded, sharp
  const variantMap = {
    _outlined: "material-icons-outlined",
    _rounded: "material-icons-round",
    _sharp: "material-icons-sharp"
  }

  // Check for variant suffix
  for (const [suffix, baseClassName] of Object.entries(variantMap)) {
    if (iconName.endsWith(suffix)) {
      return {
        baseClassName,
        iconName: iconName.slice(0, -suffix.length)
      }
    }
  }

  // Default to filled icons
  return {
    baseClassName: `material-icons${dflt}`,
    iconName
  }
}

/**
 * Normalizes an icon variant to the suffix expected by parseIconName/render_icon.
 *
 * Accepts both the user facing spelling (e.g. "outlined") and the internal
 * suffix spelling (e.g. "-outlined").
 *
 * @param {string} variant - Variant name or suffix
 * @returns {string} - Variant suffix, e.g. "-outlined" or "" for filled icons
 */
function normalize_icon_variant(variant) {
  if (variant == null || typeof variant !== "string") {
    return ""
  }
  const normalized = variant.trim().toLowerCase().replace(/^[-_]/, "")
  switch (normalized) {
    case "":
    case "filled":
      return ""
    case "outlined":
    case "outline":
      return "-outlined"
    case "rounded":
    case "round":
      return "-round"
    case "sharp":
      return "-sharp"
    default:
      return ""
  }
}

export function render_icon(icon, color, size, icon_size, variant, sx) {
  const standard_size = ["small", "medium", "large"].includes(size)
  const font_size = standard_size ? icon_size : size
  const standard_icon_size = ["small", "medium", "large"].includes(icon_size)
  const icon_font_size = (standard_icon_size ? icon_size : standard_size ? size : undefined)

  return icon.trim().startsWith("<") ? (
    <span style={{
      maskImage: `url("data:image/svg+xml;base64,${btoa(icon)}")`,
      backgroundColor: color || "currentColor",
      maskRepeat: "no-repeat",
      maskSize: "contain",
      width: font_size || "1em",
      height: font_size || "1em",
      display: "inline-block"
    }}
    />
  ) : (() => {
    const iconData = parseIconName(icon, normalize_icon_variant(variant))
    return <Icon baseClassName={iconData.baseClassName} color={color || undefined} fontSize={icon_font_size} sx={sx} style={standard_icon_size ? {} : {fontSize: icon_size}}>{iconData.iconName}</Icon>
  })()
}

// Matches :material/<icon>: tokens with an optional @key=value,key=value suffix.
// Icon names are restricted to the characters Material Icons actually uses so
// that malformed tokens are left untouched.
const ICON_TOKEN_PATTERN = /:material\/([a-zA-Z0-9_]+)(?:@([^:]*))?:/g

const ICON_TOKEN_OPTIONS = ["color", "size", "icon_size", "variant"]

const STANDARD_SIZES = ["small", "medium", "large"]

function parse_icon_options(option_string) {
  const options = {}
  if (!option_string) {
    return options
  }
  for (const pair of option_string.split(",")) {
    const [key, ...rest] = pair.split("=")
    if (!key) {
      continue
    }
    const name = key.trim()
    if (!ICON_TOKEN_OPTIONS.includes(name)) {
      continue
    }
    const value = rest.join("=").trim()
    options[name] = name === "variant" ? normalize_icon_variant(value) : value
  }
  return options
}

/**
 * Splits text containing :material/<icon>: tokens into typed segments.
 *
 * Returns an array of segments, each either {type: "text", text} or
 * {type: "icon", icon, options}. Plain text without any token yields a single
 * text segment, so callers can always iterate over the result. Malformed
 * tokens are preserved as text.
 *
 * @param {string} text - The text to parse
 * @param {object} defaults - Default icon options merged into each token
 * @returns {Array<object>} - Array of text and icon segments
 *
 * @example
 * parse_icon_text("Zoom :material/search:")
 * // [{type: "text", text: "Zoom "}, {type: "icon", icon: "search", options: {}}]
 */
export function parse_icon_text(text, defaults = {}) {
  if (text == null || typeof text !== "string" || text === "") {
    return []
  }
  const pattern = new RegExp(ICON_TOKEN_PATTERN.source, "g")
  const segments = []
  let match = null
  let lastIndex = 0
  while ((match = pattern.exec(text)) !== null) {
    if (match.index > lastIndex) {
      segments.push({type: "text", text: text.slice(lastIndex, match.index)})
    }
    segments.push({
      type: "icon",
      icon: match[1],
      options: {...defaults, ...parse_icon_options(match[2])}
    })
    lastIndex = pattern.lastIndex
  }
  if (lastIndex < text.length) {
    segments.push({type: "text", text: text.slice(lastIndex)})
  }
  return segments
}

export function render_icon_segment(segment, iconProps = {}) {
  const merged = {...iconProps, ...segment.options}
  let {size, icon_size} = merged
  if (icon_size == null && size != null && !STANDARD_SIZES.includes(size)) {
    icon_size = size
    size = undefined
  }
  if (icon_size == null && size == null) {
    icon_size = "1em"
  }
  return render_icon(segment.icon, merged.color, size, icon_size, merged.variant, merged.sx)
}

/**
 * Renders text containing :material/<icon>: tokens as a React tree.
 *
 * Plain strings (and non-string values) are returned unchanged so that MUI
 * props which only accept strings keep working.
 *
 * @param {string} text - The text to render
 * @param {object} iconProps - Default icon options (color, size, icon_size, variant, sx)
 * @returns {*} - The original value or a React node
 */
export function render_icon_text(text, iconProps = {}) {
  if (text == null || typeof text !== "string") {
    return text
  }

  const segments = parse_icon_text(text)
  if (!segments.some((segment) => segment.type === "icon")) {
    return text
  }

  return (
    <span style={{display: "inline-flex", alignItems: "center", gap: "0.25em"}}>
      {segments.map((segment, idx) => {
        if (segment.type === "text") {
          return <span key={`icon-text-${idx}`}>{segment.text}</span>
        }
        return (
          <span key={`icon-text-${idx}`} style={{display: "inline-flex", alignItems: "center"}}>
            {render_icon_segment(segment, iconProps)}
          </span>
        )
      })}
    </span>
  )
}

/**
 * Renders text that may contain both HTML and :material/<icon>: tokens.
 *
 * Used by components which have always rendered their titles as HTML. The HTML
 * segments are inserted as HTML, the tokens are rendered as React icon nodes,
 * so user input is never concatenated into a mixed HTML/React string.
 *
 * @param {string} text - The text to render
 * @param {object} iconProps - Default icon options
 * @returns {*} - The original value or an array of React nodes
 */
export function render_html_icon_text(text, iconProps = {}) {
  if (text == null || typeof text !== "string") {
    return text
  }
  const segments = parse_icon_text(text)
  if (segments.length === 0) {
    return null
  }
  return segments.map((segment, idx) => {
    if (segment.type === "text") {
      return <span key={`icon-html-${idx}`} dangerouslySetInnerHTML={{__html: segment.text}} />
    }
    return (
      <span key={`icon-html-${idx}`} style={{display: "inline-flex", alignItems: "center"}}>
        {render_icon_segment(segment, iconProps)}
      </span>
    )
  })
}

/**
 * Converts text containing :material/<icon>: tokens into readable plain text.
 *
 * Intended for aria-label, native title, alt and other string-only consumers
 * which cannot render React nodes. Tokens are stripped; if the text consists
 * only of tokens the humanized icon names are used so the value is never empty.
 *
 * @param {string} text - The text to convert
 * @returns {*} - The original value or the token-stripped text
 */
export function render_icon_text_as_string(text) {
  if (text == null || typeof text !== "string") {
    return text
  }
  const segments = parse_icon_text(text)
  if (!segments.some((segment) => segment.type === "icon")) {
    return text
  }
  const stripped = segments
    .filter((segment) => segment.type === "text")
    .map((segment) => segment.text)
    .join("")
    .replace(/\s+/g, " ")
    .trim()
  if (stripped) {
    return stripped
  }
  return segments
    .filter((segment) => segment.type === "icon")
    .map((segment) => parseIconName(segment.icon).iconName.replace(/_/g, " "))
    .join(" ")
}

export function render_button_label(label, compactLabel) {
  const content = render_icon_text(label)
  return compactLabel ? <span className="pmui-button-label">{content}</span> : content
}

export function CompactButton({component: Component, below, description, delay, ...props}) {
  const {model, el} = props
  const [label] = model.useState("label")
  const [icon] = model.useState("icon")
  const [endIcon] = model.useState("end_icon")
  const name = (icon || endIcon) && label ? render_icon_text_as_string(label) : undefined
  const query = `@container (width < ${below}px)`
  const sx = name ? {
    [query]: {
      "& .MuiButton-root, & .MuiToggleButton-root, & .MuiFab-root": {minWidth: 0},
      "& .MuiButton-root .MuiButton-icon": {m: 0},
      "& .MuiFab-root .MuiIcon-root": {px: 0},
      // Keep the text's line height so the toolbar doesn't jump at the breakpoint.
      "& .pmui-button-label": {width: 0, overflow: "hidden", visibility: "hidden", whiteSpace: "nowrap"},
    },
  } : undefined
  // A disabled button has no pointer events. Anchor the tooltip to its wrapper.
  return (
    <Tooltip
      arrow
      disableInteractive
      enterDelay={delay}
      enterNextDelay={delay}
      placement="right"
      title={render_icon_text(description || name || "")}
      slotProps={{popper: {
        container: el,
        sx: description ? undefined : {display: "none", [query]: {display: "block"}},
      }}}
    >
      <Box component="span" sx={{display: "grid", width: "100%", height: "100%", ...sx}}>
        <Component {...props} compactLabel={name} />
      </Box>
    </Tooltip>
  )
}

export function useInputLabel(model, variant) {
  const [alwaysNotched] = model.useState("always_notched")
  return alwaysNotched && variant === "outlined" ? {shrink: true} : undefined
}

export const MUI_SIZE = (size) => size

// Switch's own root `padding` is independent of its switchBase/thumb, which
// are pinned flush with the root's outer edge regardless of that padding
// (only the track fills the root's content box, i.e. root size minus 2x this
// padding). MUI's native switchBase padding is 9px at every non-"small" size,
// so setting the root's own padding to that same 9px makes the track exactly
// as tall as the thumb (0 overhang, matching the small variant's proportions)
// and exactly twice the thumb's width (so the native translateX(20) checked
// transform lands the thumb flush with the track's right edge). Anything
// else (the previous 6px) leaves the track taller/wider than the thumb needs,
// which reads as an inflated, disproportionate track.
const SWITCH_MEDIUM_PADDING = "9px"

// MUI's `.MuiSwitch-track` has a hardcoded `borderRadius: 14 / 2` (7px) in
// its base styles, sized for MUI's own native (non-dense) track height of
// 14px. Our root/switchBase padding above changes the track's *rendered*
// height (e.g. ~20px at medium), so that fixed 7px radius is no longer at
// least half the track's height and the pill ends look flattened/squarish
// instead of fully rounded. A percentage-based radius doesn't reliably fix
// this for a flexbox-fragile pill shape, so use an oversized fixed value
// that's guaranteed to exceed half the height at every size we use, which
// still resolves to a true stadium/pill regardless of exact padding/height
// tweaks made later. This only needs to be set where our padding override
// changes the rendered track height away from MUI's native default (i.e.
// not at "small", which keeps MUI's own native small-track proportions and
// already renders a correct pill with the native 7px radius).
const SWITCH_TRACK_SX = {"& .MuiSwitch-track": {borderRadius: "999px"}}

// An outlined label floats across the top border, 9px above the input box at
// every size, which puts it outside the widget's layout box and into whatever
// sits above it. Reserve whatever part of that space the component's own top
// margin does not already leave free.
const OUTLINED_LABEL_HEIGHT = 9
const OUTLINED_LABEL_SPACE_VAR = "--pmui-outlined-label-space"
const OUTLINED_LABEL_SPACE = {
  "&:has(> .MuiInputLabel-outlined)": {marginTop: `var(${OUTLINED_LABEL_SPACE_VAR}, ${OUTLINED_LABEL_HEIGHT}px)`},
}

function margin_top(margin) {
  if (margin == null) {
    return 0
  }
  return typeof margin === "number" ? margin : margin[0]
}

// Every themed component sets the variable on its host, so a nested component
// never inherits the reserve decided by its parent's margin.
function use_outlined_label_space(view) {
  React.useLayoutEffect(() => {
    const update = () => {
      const space = Math.max(0, OUTLINED_LABEL_HEIGHT - margin_top(view.model.margin))
      view.el.style.setProperty(OUTLINED_LABEL_SPACE_VAR, `${space}px`)
    }
    update()
    const signal = view.model.property("margin").change
    signal.connect(update)
    return () => { signal.disconnect(update) }
  }, [view])
}

export const DENSE_CONTROL_SX = {
  small: {
    "& .MuiInputBase-input": {py: "6px"},
    "& .MuiInputLabel-root": {fontSize: "0.875rem"},
    "&.MuiCheckbox-root, &.MuiRadio-root": {p: "4px"},
    "& .MuiCheckbox-root, & .MuiRadio-root": {p: "4px"},
    "&.MuiSwitch-root, & .MuiSwitch-root": {p: "4px"},
    "& .MuiFormControlLabel-root": {ml: "-4px", mr: "8px", lineHeight: 1.25},
    "& .MuiFormControlLabel-label": {lineHeight: 1.25},
  },
  medium: {
    "&.MuiCheckbox-root, &.MuiRadio-root": {p: "6px"},
    "& .MuiCheckbox-root, & .MuiRadio-root": {p: "6px"},
    "&.MuiSwitch-root, & .MuiSwitch-root": {p: SWITCH_MEDIUM_PADDING},
    ...SWITCH_TRACK_SX,
  },
  large: {
    // MUI's OutlinedInput/InputBase has no native size="large" variant at
    // all (only 'small' gets a styled variant; 'large' silently falls back
    // to the same, un-varied "medium" 16.5px padding while still stamping
    // an inert `MuiInputBase-sizeLarge` class with zero backing CSS). A flat
    // `py` smaller than that native 16.5px (e.g. the previous 10px) makes
    // "large" render *shorter* than "medium", which is backwards. Use a
    // `py` clearly above 16.5px so `small (6px) < medium (16.5px native) <
    // large` holds for every single-line input that pulls in this rule
    // (Select, TextInput-family, date/time pickers). 22px keeps the control
    // comfortably, visibly taller than medium (roughly +11px/+20% overall
    // height) without ballooning it.
    "& .MuiInputBase-input": {py: "22px"},
    // @mui/x-date-pickers' sectioned field UI (TimePicker/DatePicker/
    // DateTimePicker) does not render a plain `<input class="MuiInputBase-
    // input">` at all -- its editable content lives in a
    // `.MuiPickersInputBase-sectionsContainer` with its own, separate
    // native padding (`16.5px 0` medium / `8.5px 0` small, again with no
    // "large" variant), so the rule above never reaches it. Harmless no-op
    // for every other `denseSx` consumer that lacks this class.
    "& .MuiPickersInputBase-sectionsContainer": {padding: "22px 0"},
    "& .MuiInputLabel-root": {fontSize: "1.1rem"},
    // The outlined notch is sized by a hidden <legend> at MUI's 0.75em shrink
    // scale of the input font, so it has to grow with the 1.1rem label above.
    "& .MuiOutlinedInput-notchedOutline legend": {fontSize: "0.825em"},
    // MUI has no native size="large" Switch variant (it silently falls back
    // to plain, un-dense "medium" geometry), so start from the same coherent
    // 9px-padding geometry used at medium and scale the whole control up.
    // transformOrigin pins the left edge so it grows to the right/vertically
    // centered instead of shifting left into preceding content, and the
    // added `mr` reserves the ~14.5px (58px * 0.25) the scale adds to the
    // control's painted width so it doesn't crowd/overlap the label text,
    // which sits in an unscaled sibling node right after the control's
    // (unscaled) layout box.
    "&.MuiSwitch-root, & .MuiSwitch-root": {
      p: SWITCH_MEDIUM_PADDING,
      transform: "scale(1.25)",
      transformOrigin: "left center",
      mr: "16px",
    },
    // `large`'s track/thumb are the same unscaled DOM/geometry as `medium`
    // painted through a CSS `transform: scale(1.25)` on the root, which
    // preserves radius:height *proportions* under uniform scaling but does
    // NOT pull in `medium`'s own sx overrides (each size bucket here is a
    // fully separate sx object, never merged), so the fixed 7px native
    // radius bug is present here independently and needs the same explicit
    // override, not just because `medium` has it.
    ...SWITCH_TRACK_SX,
  },
}

// `Select`'s <InputLabel> is rendered as a *sibling* of <Select> under the
// same <FormControl> (not a descendant), so the `& .MuiInputLabel-root`
// selectors nested inside DENSE_CONTROL_SX above (passed to <Select>'s own
// sx) can never reach it. This gives InputLabel its own size-driven sx to
// apply directly, reusing the same font-size values as DENSE_CONTROL_SX so
// Select's label matches the sizing intent of every other dense control.
// "small" needs no entry: <FormControl size="small"> gives InputLabel MUI's
// native small geometry, matching TextField and Autocomplete.
const DENSE_INPUT_LABEL_SX = {
  large: {fontSize: "1.1rem"},
}

export const denseInputLabelSx = (size, sx) => {
  const base = DENSE_INPUT_LABEL_SX[size]
  if (!base) { return sx }
  return sx ? [base, sx] : base
}

const CHECKBOX_LABEL_SX = {
  small: {
    ml: "-4px",
    mr: "8px",
    lineHeight: 1.25,
    "& .MuiFormControlLabel-label": {lineHeight: 1.25},
  },
  medium: {
    ml: "-6px",
    mr: "16px",
  },
}

// Switch's own root padding (see SWITCH_MEDIUM_PADDING above) differs from
// Checkbox/Radio's at "medium" (9px vs 6px), so the label-margin cancellation
// that keeps the visible control flush with the widget's host edge has to
// differ too; `kind="switch"` opts into these instead of the shared defaults
// above, which remain exactly as before for Checkbox/Radio/CheckBoxGroup/
// RadioBoxGroup.
const SWITCH_LABEL_SX = {
  small: CHECKBOX_LABEL_SX.small,
  medium: {
    ml: `-${SWITCH_MEDIUM_PADDING}`,
    mr: "16px",
  },
  large: {
    ml: `-${SWITCH_MEDIUM_PADDING}`,
  },
}

export const denseLabelSx = (size, kind) => {
  const table = kind === "switch" ? SWITCH_LABEL_SX : CHECKBOX_LABEL_SX
  return table[size]
}

export const denseSx = (size, sx) => {
  const base = DENSE_CONTROL_SX[size] || DENSE_CONTROL_SX.medium
  // MUI ignores arrays nested inside an sx array, so callers' sx arrays are spread.
  return sx ? [base, ...(Array.isArray(sx) ? sx : [sx])] : base
}

// Wraps model.useState for values that change on every pointer move
// (slider drags, color space drags). The returned value updates locally on
// every change, while the model is synced at most once per `wait` ms with a
// trailing update, so the final value always reaches the server. `flush`
// sends a value immediately and cancels any pending update.
export function useThrottledModelState(model, name, wait = 50) {
  const [modelValue, setModelValue] = model.useState(name)
  const [pending, setPending] = React.useState(undefined)
  const state = React.useRef({timer: null, last: 0, value: undefined})
  // Unmounting mid-drag (e.g. a ColorPicker in a closing Popup) still sends
  // the trailing value. Depending on the Panel version the useState setter
  // either writes the model synchronously or only syncs from an effect, which
  // never runs once unmounted, so the model is written to directly.
  React.useEffect(() => () => {
    const s = state.current
    if (s.timer != null) {
      clearTimeout(s.timer)
      s.timer = null
      model[name] = s.value
    }
  }, [])

  const flush = React.useCallback((value) => {
    const s = state.current
    clearTimeout(s.timer)
    s.timer = null
    s.last = Date.now()
    s.value = undefined
    setPending(undefined)
    setModelValue(value)
  }, [setModelValue])

  const setThrottled = React.useCallback((value) => {
    const s = state.current
    s.value = value
    setPending(() => value)
    if (s.timer == null) {
      s.timer = setTimeout(() => flush(s.value), Math.max(0, wait - (Date.now() - s.last)))
    }
  }, [flush, wait])

  return [pending === undefined ? modelValue : pending, setThrottled, flush]
}

function aria_attribute(key) {
  const name = key.replace(/_/g, "-").toLowerCase()
  return name.startsWith("aria-") ? name : `aria-${name}`
}

/**
 * Collect the ARIA attributes a component declares through its `aria`,
 * `aria_label` and `aria_expanded` parameters, ready to spread onto an element.
 *
 * Keys of `aria` may be given with or without the `aria-` prefix and with
 * underscores, e.g. `{"haspopup": "dialog", "aria_controls": "panel"}`.
 * Booleans are written as "true" or "false" and None removes the attribute.
 */
export function useAria(model) {
  const [aria] = model.useState("aria")
  const [aria_label] = model.useState("aria_label")
  const [aria_expanded] = model.useState("aria_expanded")
  return React.useMemo(() => {
    const props = {}
    for (const [key, value] of Object.entries(aria || {})) {
      if (value != null) {
        props[aria_attribute(key)] = typeof value === "boolean" ? String(value) : value
      }
    }
    if (aria_label) {
      props["aria-label"] = aria_label
    }
    if (aria_expanded != null) {
      props["aria-expanded"] = String(aria_expanded)
    }
    return props
  }, [aria, aria_label, aria_expanded])
}

/**
 * Wrap `child`, usually a button's icon, in a badge showing `badge` unless
 * it is null, 0 or an empty string.
 */
export function render_badge(child, badge, color, max, overlap = "rectangular", sx = null) {
  if (badge == null || badge === 0 || badge === "") {
    return child
  }
  return (
    <Badge badgeContent={badge} color={color} max={max} overlap={overlap} sx={{...sx, ".MuiBadge-badge": {pointerEvents: "none"}}}>
      {child}
    </Badge>
  )
}
