import LinearProgress from "@mui/material/LinearProgress";

function percent(value, max) {
  return (value == null || value < 0) ? 0 : Math.min(value / max * 100, 100)
}

export function render({model}) {
  const [active] = model.useState("active")
  const [color] = model.useState("color")
  const [max] = model.useState("max")
  const [sx] = model.useState("sx")
  const [value] = model.useState("value")
  const [variant] = model.useState("variant")
  const [valueBuffer] = model.useState("value_buffer")

  const paused = variant === "indeterminate" && !active
  return (
    <LinearProgress
      color={color}
      variant={paused ? "determinate" : variant}
      value={paused ? 0 : percent(value, max)}
      valueBuffer={percent(valueBuffer, max)}
      sx={sx}
    />
  )
}
