import React from "react"
import InfoOutlinedIcon from "@mui/icons-material/InfoOutlined"
import Tooltip from "@mui/material/Tooltip"
import {ThemeProvider, useTheme} from "@mui/material/styles"
import {CacheProvider} from "@emotion/react"
import {render_icon_text, overlay_container} from "./utils"

// Reserve the icon and its margin in outlined-input notches, which only accept text.
export const DESCRIPTION_LABEL_SPACER = "\u00A0\u00A0\u00A0\u00A0\u00A0"

// An input label that has not shrunk yet ignores the pointer, which would
// keep the icon from opening the tooltip until the widget has a value.
const DESCRIPTION_ICON_SX = {ml: "0.5em", fontSize: "0.9em", pointerEvents: "auto"}

export function render_description({model, el, view}) {
  const theme = useTheme()
  const [description] =  model.useState("description")
  const title = render_icon_text(description)

  const iconRef = React.useRef(null)
  const [open, setOpen] = React.useState(false);

  let container = overlay_container(el)
  let cache = null
  if (view && view.root.model.class_name == "Page" && view.root.mui_cache != null) {
    container = overlay_container(view.root.shadow_el)
    cache = view.root.mui_cache
    return (
      <>
        <InfoOutlinedIcon
          ref={iconRef}
          onMouseEnter={() => setOpen(true)}
          onMouseLeave={() => setOpen(false)}
          onFocus={() => setOpen(true)}
          onBlur={() => setOpen(false)}
          sx={DESCRIPTION_ICON_SX}
        />
        <CacheProvider value={cache}>
          <ThemeProvider theme={theme}>
            <Tooltip
              title={title}
              arrow
              open={open}
              placement="right"
              slotProps={{
                popper: {
                  container,
                  anchorEl: () => iconRef.current
                }
              }}
              sx={{zIndex: 5000}}
            >
              <span />
            </Tooltip>
          </ThemeProvider>
        </CacheProvider>
      </>
    )
  }
  return (
    <Tooltip
      title={title}
      arrow
      placement="right"
      slotProps={{
        popper: {
          container
        }
      }}
      sx={{zIndex: 5000}}
    >
      <InfoOutlinedIcon sx={DESCRIPTION_ICON_SX}/>
    </Tooltip>
  )
}
