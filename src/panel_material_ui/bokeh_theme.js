const themed_values = new WeakMap()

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
  }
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
    updates[name] = value
  }
  return updates
}

export function commit_plot_theme(model, updates) {
  if (Object.keys(updates).length === 0) {
    return
  }
  model.setv(updates)
  const previous = themed_values.get(model)
  // Record what the model holds after setv, which may normalize the value.
  for (const name of Object.keys(updates)) {
    previous.set(name, model[name])
  }
}

export function apply_plot_theme(model, values, custom_props = NO_PROPS) {
  const updates = plot_theme_updates(model, values, custom_props)
  commit_plot_theme(model, updates)
  return updates
}
