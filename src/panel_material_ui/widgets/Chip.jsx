import Chip from "@mui/material/Chip"
import {render_icon, render_icon_text} from "./utils"

const SIZES = {
  small: "1.2em",
  medium: "2em",
}

export function render(props, ref) {
  const {data, el, model, view, ...other} = props

  const [color] = model.useState("color")
  const [disabled] = model.useState("disabled")
  const [icon] = model.useState("icon")
  const [label] = model.useState("label")
  const [size] = model.useState("size")
  const [variant] = model.useState("variant")
  const [sx] = model.useState("sx")

  if (ref == null || (Object.entries(ref).length === 0 && ref.constructor === Object)) {
    ref = React.useRef(null)
  }

  const chip = (
    <Chip
      color={color}
      disabled={disabled}
      fullWidth
      icon={icon ? render_icon(icon, null, size, SIZES[size]) : null}
      label={render_icon_text(label)}
      onClick={(e) => model.send_event("click", e)}
      ref={disabled ? null : ref}
      size={size}
      sx={sx}
      variant={variant}
      {...(disabled ? {} : other)}
    />
  )

  // Disabled Chips ignore pointer events, so the tooltip needs its own hover target.
  return disabled ? (
    <span {...other} ref={ref} style={{display: "inline-flex", maxWidth: "100%"}}>
      {chip}
    </span>
  ) : chip
}
