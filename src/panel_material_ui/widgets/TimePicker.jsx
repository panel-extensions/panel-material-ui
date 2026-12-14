import {LocalizationProvider} from "@mui/x-date-pickers/LocalizationProvider"
import {AdapterDayjs} from "@mui/x-date-pickers/AdapterDayjs"
import {TimePicker} from "@mui/x-date-pickers/TimePicker"
import dayjs from "dayjs"
import {render_description} from "./description"
import {MUI_SIZE, denseSx, render_icon_text, overlay_container, useInputLabel} from "./utils"

const TIME_PICKER_BASE_SX = {width: "100%"}

export function render({model, el, view}) {
  const [color] = model.useState("color")
  const [disabled] = model.useState("disabled")
  const [clock] = model.useState("clock")
  const [error_state] = model.useState("error_state")
  const [format] = model.useState("format")
  const [helper_text] = model.useState("helper_text")
  const [label] = model.useState("label")
  const [max_time] = model.useState("end")
  const [min_time] = model.useState("start")
  const [mode] = model.useState("mode")
  const [seconds] = model.useState("seconds")
  const [size] = model.useState("size")
  const [sx] = model.useState("sx")
  const [modelValue, setModelValue] = model.useState("value")
  const [variant] = model.useState("variant")
  const inputLabel = useInputLabel(model, variant)
  const pickerSx = React.useMemo(() => (sx ? [TIME_PICKER_BASE_SX, sx] : TIME_PICKER_BASE_SX), [sx])

  const ref = React.useRef(null)
  React.useEffect(() => {
    const focus_cb = () => ref.current?.focus()
    model.on("msg:custom", focus_cb)
    return () => model.off("msg:custom", focus_cb)
  }, [])

  function parseTime(timeString) {
    if (!timeString) { return null; }

    if (typeof timeString === "string") {
      const [hours, minutes, seconds] = timeString.split(":").map(Number);
      return dayjs().hour(hours).minute(minutes).second(seconds || 0);
    } else {
      console.warn("Unexpected time format:", timeString);
      return null;
    }
  }

  const [value, setValue] = React.useState(parseTime(modelValue))
  React.useEffect(() => {
    const parsedTime = parseTime(modelValue)
    setValue(parsedTime)
  }, [modelValue])
  const commit = (timeString) => {
    if (timeString !== (model.value ?? null)) {
      setModelValue(timeString)
    }
  }

  // Partial edits (a cleared or half-typed section) are reported as null or
  // an invalid date; keep them local so the other sections are not wiped and
  // only send complete times to Python.
  const handleChange = (newValue) => {
    setValue(newValue)
    if (newValue && newValue.isValid()) {
      commit(newValue.format("HH:mm:ss"))
    }
  }

  const handleBlur = () => {
    if (value && value.isValid()) {
      return
    }
    if (/\d/.test(ref.current?.value ?? "")) {
      setValue(parseTime(model.value))
    } else {
      commit(null)
    }
  }

  const views = seconds ? ["hours", "minutes", "seconds"] : ["hours", "minutes"];
  const media_query = mode === "auto" ? "@media (pointer:fine)" : (mode === "digital" ? "@media all" : "@media (width: 0px)");

  return (
    <LocalizationProvider dateAdapter={AdapterDayjs}>
      <TimePicker
        ampm={clock === "12h"}
        desktopModeMediaQuery={media_query}
        disabled={disabled}
        format={format}
        inputRef={ref}
        label={
          model.description ? (
            <>{render_icon_text(label)}{render_description({model, el, view})}</>
          ) : render_icon_text(label)
        }
        onChange={handleChange}
        minTime={min_time ? parseTime(min_time) : undefined}
        maxTime={max_time ? parseTime(max_time) : undefined}
        slotProps={{
          textField: {
            slotProps: {inputLabel},
            variant,
            color,
            size: MUI_SIZE(size),
            // MUI's OutlinedInput has no native size="large" variant, so
            // compensate the same way TextField-based widgets do; "small"
            // is left to MUI's own native small styling, which already works.
            // The picker-level sx is passed here too because slotProps.textField.sx
            // replaces it rather than merging with it.
            sx: size === "large" ? denseSx(size, pickerSx) : pickerSx,
            error: error_state,
            onBlur: handleBlur,
            helperText: helper_text ? render_icon_text(helper_text) : undefined,
          },
          popper: {container: overlay_container(view.container)},
        }}
        value={value}
        views={views}
      />
    </LocalizationProvider>
  )
}
