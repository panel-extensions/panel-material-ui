import {Typography} from "@mui/material"
import {useTheme} from "@mui/material/styles"

function html_decode(input) {
  const doc = new DOMParser().parseFromString(input, "text/html")
  return doc.documentElement.textContent
}

export function render({model}) {
  const [color] = model.useState("color")
  const [sx] = model.useState("sx")
  const [text] = model.useState("object")
  const [variant] = model.useState("variant")
  const theme = useTheme()

  // The color prop of Typography only applies palette colors, so any
  // other CSS color is set through sx.
  const palette_color = color == null || theme.palette[color]?.main != null || /^text[A-Z]/.test(color)

  return (
    <Typography
      sx={{...(palette_color ? {} : {color}), ...sx, "& p": {marginBlockStart: "0.25em", marginBlockEnd: "0.25em"}}}
      dangerouslySetInnerHTML={{__html: html_decode(text)}}
      variant={variant}
      color={palette_color ? color : undefined}
    />
  )
}
