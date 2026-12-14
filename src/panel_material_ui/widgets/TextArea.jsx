import TextField from "@mui/material/TextField"
import {render_description} from "./description"
import {render_icon_text, render_icon_text_as_string, useInputLabel} from "./utils"
import {MUI_SIZE, denseSx, useDraftInput} from "./utils"

export function render({model, el}) {
  const [autogrow] = model.useState("auto_grow")
  const [color] = model.useState("color")
  const [disabled] = model.useState("disabled")
  const [error_state] = model.useState("error_state")
  const [helper_text] = model.useState("helper_text")
  const [max_length] = model.useState("max_length")
  const [max_rows] = model.useState("max_rows")
  const [label] = model.useState("label")
  const [placeholder] = model.useState("placeholder")
  const [resizable] = model.useState("resizable")
  const [rows] = model.useState("rows")
  const [size] = model.useState("size")
  const [variant] = model.useState("variant")
  const inputLabel = useInputLabel(model, variant)
  const [sx] = model.useState("sx")
  const {draft, commit, inputProps} = useDraftInput(model)

  const ref = React.useRef(null)
  React.useEffect(() => {
    const focus_cb = () => ref.current?.focus()
    model.on("msg:custom", focus_cb)
    return () => model.off("msg:custom", focus_cb)
  }, [])

  el.style.display = "flex"

  let props = {}
  if (autogrow) {
    props = {minRows: rows}
  } else if (rows) {
    props = {rows}
  }

  const resizeMode =
    !resizable ? "none"
      : resizable === "height" ? "vertical"
        : resizable === "width" ? "horizontal"
          : resizable

  const effectiveResize = autogrow ? "none" : resizeMode
  const textAreaBaseSx = React.useMemo(() => ({
    flexGrow: 1,
    "& .MuiInputBase-root": {
      flexGrow: 1,
      alignItems: "stretch",
    },
    "& .MuiInputBase-inputMultiline": {
      resize: effectiveResize,
      height: (resizeMode === "vertical" || resizeMode === "both" || autogrow) ? "unset" : "100% !important",
      overflow: "auto"
    }
  }), [effectiveResize, resizeMode, autogrow])
  const textAreaSx = React.useMemo(() => (sx ? [sx, textAreaBaseSx] : textAreaBaseSx), [sx, textAreaBaseSx])
  return (
    <TextField
      color={color}
      disabled={disabled}
      error={error_state}
      fullWidth
      helperText={helper_text ? render_icon_text(helper_text) : undefined}
      slotProps={{inputLabel, htmlInput: {maxLength: max_length}}}
      inputRef={ref}
      label={model.description ? <>{render_icon_text(label)}{render_description({model, el})}</> : render_icon_text(label)}
      multiline
      maxRows={max_rows}
      onKeyDown={(e) => {
        if (e.key === "Enter" && e.shiftKey) {
          e.preventDefault()
          model.send_event("enter", e)
          commit()
        }
      }}
      {...inputProps}
      placeholder={render_icon_text_as_string(placeholder)}
      sx={denseSx(size, textAreaSx)}
      size={MUI_SIZE(size)}
      value={draft}
      variant={variant}
      {...props}
    />
  )
}
