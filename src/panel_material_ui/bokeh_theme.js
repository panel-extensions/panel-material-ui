const themed_values = new WeakMap()
const original_values = new WeakMap()
const watched_colors = new WeakMap()
let committing = false

const class_names = new WeakMap()
const NO_PROPS = new Set()

// Names of the model's class and its BokehJS base classes, e.g. LinearAxis,
// ContinuousAxis and Axis, so a theme naming a base class covers subclasses.
export function model_classes(model) {
  let names = class_names.get(model.constructor)
  if (names == null) {
    names = []
    let cls = model.constructor
    while (cls != null && cls.name && cls.name !== "HasProps") {
      names.push(cls.name)
      cls = Object.getPrototypeOf(cls)
    }
    class_names.set(model.constructor, names)
  }
  return names
}

// Properties set by the document's Bokeh theme for this model's classes.
export function custom_theme_props(model, custom_theme) {
  if (custom_theme == null || Object.keys(custom_theme).length === 0) {
    return NO_PROPS
  }
  const props = new Set()
  for (const name of model_classes(model)) {
    for (const prop of custom_theme[name] ?? []) {
      props.add(prop)
    }
  }
  return props
}

function is_custom(model, name, prior, custom_props) {
  if (custom_props.has(name)) {
    return true
  }
  const property = model.properties[name]
  if (prior.has(name)) {
    return !Object.is(model[name], prior.get(name))
  }
  return property.dirty
}

// Returns the subset of values the theme may apply, leaving properties that
// were set explicitly, changed after theming or set by a custom document theme.
export function plot_theme_updates(model, values, custom_props = NO_PROPS) {
  let previous = themed_values.get(model)
  if (previous == null) {
    previous = new Map()
    themed_values.set(model, previous)
    original_values.set(model, new Map())
  }
  const originals = original_values.get(model)
  const prior = new Map(previous)
  const updates = {}
  for (const [name, value] of Object.entries(values)) {
    if (model.properties[name] == null) {
      continue
    }
    if (name.endsWith("_alpha")) {
      const color = name.replace(/_alpha$/, "_color")
      // Bokeh omits explicit values equal to their defaults, including alpha=1,
      // so the alpha of a custom color is treated as custom as well.
      if (model.properties[color] != null && is_custom(model, color, prior, custom_props)) {
        previous.delete(name)
        continue
      }
    }
    if (is_custom(model, name, prior, custom_props)) {
      previous.delete(name)
      continue
    }
    if (!originals.has(name)) {
      originals.set(name, model[name])
    }
    updates[name] = value
  }
  return updates
}

// Python never sees themed values, so setting an alpha to the value it holds
// sends nothing. When the paired color is set, the alpha the theme applied
// goes back to its value from before theming, which Python still holds.
function watch_color(model, alpha) {
  const color = alpha.replace(/_alpha$/, "_color")
  const property = model.properties[color]
  if (property?.change == null || typeof model.connect !== "function") {
    return
  }
  let watched = watched_colors.get(model)
  if (watched == null) {
    watched = new Set()
    watched_colors.set(model, watched)
  }
  if (watched.has(color)) {
    return
  }
  watched.add(color)
  model.connect(property.change, () => {
    const previous = themed_values.get(model)
    if (committing || !previous.has(alpha) || !Object.is(model[alpha], previous.get(alpha))) {
      return
    }
    previous.delete(alpha)
    model.setv({[alpha]: original_values.get(model).get(alpha)}, {sync: false})
  })
}

export function commit_plot_theme(model, updates) {
  if (Object.keys(updates).length === 0) {
    return
  }
  // Themed values stay in the browser; syncing them would make Python, and
  // every later render of the same object, treat them as user-set.
  committing = true
  try {
    model.setv(updates, {sync: false})
  } finally {
    committing = false
  }
  const previous = themed_values.get(model)
  // Record what the model holds after setv, which may normalize the value.
  for (const name of Object.keys(updates)) {
    previous.set(name, model[name])
    if (name.endsWith("_alpha")) {
      watch_color(model, name)
    }
  }
}

export function apply_plot_theme(model, values, custom_props = NO_PROPS) {
  const updates = plot_theme_updates(model, values, custom_props)
  commit_plot_theme(model, updates)
  return updates
}
