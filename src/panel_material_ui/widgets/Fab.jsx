import Fab from "@mui/material/Fab"
import {render_badge, render_button_label, render_icon, render_icon_text_as_string, useAria} from "./utils"

export function render(props, ref) {
  const {compactLabel, data, el, model, view, ...other} = props
  const [badge] = model.useState("badge")
  const [badge_color] = model.useState("badge_color")
  const [badge_max] = model.useState("badge_max")
  const [color] = model.useState("color")
  const [disabled] = model.useState("disabled")
  const [end_icon] = model.useState("end_icon")
  const [icon] = model.useState("icon")
  const [icon_size] = model.useState("icon_size")
  const [href] = model.useState("href")
  const [label] = model.useState("label")
  const [loading] = model.useState("loading")
  const [size] = model.useState("size")
  const [sx] = model.useState("sx")
  const [target] = model.useState("target")
  const [variant] = model.useState("variant")

  const aria = useAria(model)
  const padding = variant === "extended" ? "1.2em" : "0.2em"

  if (ref == null || (Object.entries(ref).length === 0 && ref.constructor === Object)) {
    ref = React.useRef(null)
  }
  React.useEffect(() => {
    const focus_cb = () => ref.current?.focus()
    model.on("msg:custom", focus_cb)
    return () => model.off("msg:custom", focus_cb)
  }, [])

  const fab = (
    <Fab
      aria-label={render_icon_text_as_string(label)}
      color={color}
      disabled={disabled}
      href={href}
      loading={loading}
      onClick={() => model.send_event("click", {})}
      ref={ref}
      size={size}
      sx={sx}
      target={target}
      variant={variant}
      {...aria}
      {...other}
    >
      {icon && render_icon(icon, null, null, icon_size, null, {pr: padding})}
      {variant === "extended" && render_button_label(label, compactLabel)}
      {end_icon && render_icon(end_icon, null, null, icon_size, null, {pl: padding})}
    </Fab>
  )
  // The badge sits on the button's edge rather than over its icon.
  return render_badge(fab, badge, badge_color, badge_max, variant === "circular" ? "circular" : "rectangular")
}
