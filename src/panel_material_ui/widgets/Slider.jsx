import Box from "@mui/material/Box"
import FormControl from "@mui/material/FormControl"
import FormLabel from "@mui/material/FormLabel"
import Grid from "@mui/material/Grid";
import IconButton from "@mui/material/IconButton"
import InputAdornment from "@mui/material/InputAdornment"
import RemoveIcon from "@mui/icons-material/Remove"
import AddIcon from "@mui/icons-material/Add"
import ArrowDropUpIcon from "@mui/icons-material/ArrowDropUp"
import ArrowDropDownIcon from "@mui/icons-material/ArrowDropDown"
import Slider from "@mui/material/Slider"
import TextField from "@mui/material/TextField"
import Typography from "@mui/material/Typography"
import dayjs from "dayjs"
import {render_description} from "./description"
import {MUI_SIZE, denseSx, float_regex, render_icon_text, render_icon_text_as_string, useThrottledModelState} from "./utils"

const SLIDER_BASE_SX = {
  "& .MuiSlider-track": {
    backgroundColor: "var(--pmui-slider-bar-color)",
    borderColor: "var(--pmui-slider-bar-color)"
  },
  "& .MuiSlider-rail": {
    backgroundColor: "var(--pmui-slider-bar-color)",
  }
}

const spinner = (increment, index) => {
  return (
    <Grid container>
      <Grid item size={12}>
        <InputAdornment position="end">
          <IconButton onClick={(e) => { increment(index, 1); e.stopPropagation(); e.preventDefault(); }} size="small" color="default" sx={{p: 0}}>
            <ArrowDropUpIcon fontSize="small" />
          </IconButton>
        </InputAdornment>
      </Grid>
      <Grid item size={12}>
        <InputAdornment position="end">
          <IconButton onClick={(e) => { increment(index, -1); e.stopPropagation(); e.preventDefault(); }} size="small" color="default" sx={{p: 0}}>
            <ArrowDropDownIcon fontSize="small" />
          </IconButton>
        </InputAdornment>
      </Grid>
    </Grid>
  )
}

export function render({model, el, view}) {
  const [bar_color] = model.useState("bar_color")
  const [color] = model.useState("color")
  const [disabled] = model.useState("disabled")
  const [direction] = model.useState("direction")
  const [format] = model.useState("format")
  const [label] = model.useState("label")
  const [marks] = model.useState("marks")
  const [orientation] = model.useState("orientation")
  const [show_value] = model.useState("show_value")
  const [size] = model.useState("size")
  const [step] = model.useState("step")
  const [sx] = model.useState("sx")
  const [tooltips] = model.useState("tooltips")
  const [track] = model.useState("track")
  const [value, setDragValue, setValue] = useThrottledModelState(model, "value")
  const [valueLabel] = model.useState("value_label")
  const [_, setValueThrottled] = model.useState("value_throttled")
  const [inline_layout] = model.useState("inline_layout")
  const [value_label, setValueLabel] = React.useState()
  let [end, setEnd] = model.useState("end")
  let [start, setStart] = model.useState("start")

  const ref = React.useRef(null)
  const editableRef = React.useRef(null)
  React.useEffect(() => {
    const handler = () => {
      if (editable && editableRef.current) {
        editableRef.current?.focus()
      } else {
        const thumb = ref.current?.querySelector(".MuiSlider-thumb").children[0]
        thumb?.focus()
      }
    }
    model.on("msg:custom", handler)
    return () => model.off("msg:custom", handler)
  }, [])

  const date = model.esm_constants.date
  const datetime = model.esm_constants.datetime
  const discrete = model.esm_constants.discrete
  const editable = model.esm_constants.editable
  const int = model.esm_constants.int

  let labels = null
  if (discrete) {
    const [labels_state] = model.useState("options")
    labels = labels_state === undefined ? [] : labels_state
    start = 0
    // MUI divides by (max - min), so a slider with fewer than two options needs a non-empty range
    end = Math.max(labels.length - 1, 1)
  }
  const empty = discrete && labels.length === 0
  const slider_disabled = disabled || (discrete && labels.length < 2)

  let editableValue = null
  let handleKeyDown = null
  let increment = null
  let setFocused = null
  let focused = false
  let handleChange = null
  let commitValue = null
  if (editable) {
    const [fixed_start] = model.useState("fixed_start")
    const [fixed_end] = model.useState("fixed_end")
    const [focus, set_focused] = React.useState(false)

    const [editable_value, setEditableValue] = React.useState()
    // Enter keeps DOM focus while resetting `focus`, so a subsequent edit
    // would not fire onFocus again; track pending edits explicitly.
    const dirty = React.useRef(false)

    editableValue = editable_value ?? editableValue
    setFocused = set_focused ?? setFocused
    focused = focus ?? focused
    React.useEffect(() => {
      if (Array.isArray(value)) {
        setEditableValue(format && !focused ? value.map((v) => format_value(v, v, true)) : value)
      } else {
        setEditableValue(format && !focused ? format_value(value, value, true) : value)
      }
    }, [format, value, focused])

    const parse = (new_value) => {
      // Int sliders accept floats and round them
      const text = String(new_value).trim()
      if (text === "" || !float_regex.test(text) || isNaN(Number(text))) {
        return null
      }
      return int ? Math.round(Number(text)) : Number(text)
    }

    const resetEditable = () => {
      if (Array.isArray(value)) {
        setEditableValue(format ? value.map((v) => format_value(v, v, true)) : value)
      } else {
        setEditableValue(format ? format_value(value, value, true) : value)
      }
    }

    const applyValue = (index, new_value) => {
      if (Array.isArray(value)) {
        if (index === 0 && value[1] != null) {
          new_value = Math.min(new_value, value[1])
        } else if (index === 1 && value[0] != null) {
          new_value = Math.max(new_value, value[0])
        }
      }
      if (fixed_start != null && new_value < fixed_start) {
        new_value = fixed_start
      }
      if (fixed_end != null && new_value > fixed_end) {
        new_value = fixed_end
      }
      const full_new_value = Array.isArray(value) ? (index === 0 ? [new_value, value[1]] : [value[0], new_value]) : new_value
      setValue(full_new_value)
      setValueThrottled(full_new_value)
      if (new_value < start) {
        setStart(new_value)
      }
      if (new_value > end) {
        setEnd(new_value)
      }
    }

    handleChange = (event, index) => {
      dirty.current = true
      if (Array.isArray(value)) {
        setEditableValue(index === 0 ? [event.target.value, value[1]] : [value[0], event.target.value])
      } else {
        setEditableValue(event.target.value)
      }
    }

    handleKeyDown = (e, index) => {
      if (e.key === "Enter") {
        setFocused(false)
        commitValue(index)
      } else if (e.key === "ArrowUp") {
        e.preventDefault()
        increment(index, 1)
      } else if (e.key === "ArrowDown") {
        e.preventDefault()
        increment(index, -1)
      } else if (e.key === "PageUp") {
        e.preventDefault()
        increment(index, 1)
      } else if (e.key === "PageDown") {
        e.preventDefault()
        increment(index, -1)
      }
    }

    commitValue = (index) => {
      if (!focus && !dirty.current) { return }
      dirty.current = false
      const edited_value = parse(Array.isArray(value) ? editableValue[index] : editableValue)
      if (edited_value === null) {
        resetEditable()
        return
      }
      applyValue(index, edited_value)
    }

    increment = (index, multiplier = 1) => {
      const current = Array.isArray(value) ? value[index] : value
      if (current === null) {
        const fixed = index === 0 ? fixed_start : fixed_end
        applyValue(index, fixed != null ? fixed : 0)
      } else {
        applyValue(index, Math.round((current + (step * multiplier)) * 100000000000) / 100000000000)
      }
    }
  }

  function format_value(d, _, useLabel=true) {
    if (valueLabel && useLabel) {
      return valueLabel
    } else if (discrete) {
      return labels[d]
    } else if (datetime) {
      return dayjs.unix(d / 1000).format(format || "YYYY-MM-DD HH:mm:ss")
    } else if (date) {
      return dayjs.unix(d / 1000).format(format || "YYYY-MM-DD")
    } else if (format) {
      if (typeof format === "string") {
        const tickers = window.Bokeh.require("models/formatters")
        return new tickers.NumeralTickFormatter({format}).doFormat([d])[0]
      } else {
        return format.doFormat([d])[0]
      }
    } else {
      return d
    }
  }

  // aria-valuetext is a string-only attribute, so tokens are stripped
  function aria_value_text(d, i) {
    const formatted = format_value(d, i)
    return typeof formatted === "string" ? render_icon_text_as_string(formatted) : formatted
  }

  React.useEffect(() => {
    if (valueLabel) {
      setValueLabel(valueLabel)
    } else if (discrete) {
      setValueLabel(labels.length ? labels[value] : "-")
    } else if (Array.isArray(value)) {
      let [v1, v2] = value;
      [v1, v2] = [format_value(v1), format_value(v2)];
      setValueLabel(`${v1} .. ${v2}`)
    } else {
      setValueLabel(format_value(value))
    }
  }, [format, value, labels])

  const ticks = React.useMemo(() => {
    if (!marks) {
      return undefined
    } else if (typeof marks === "boolean") {
      return true
    } else if (Array.isArray(marks)) {
      return marks.map(tick => {
        if (typeof tick === "object" && tick !== null) {
          if (date || datetime) {
            tick = {...tick, value: dayjs.unix(tick.value / 1000)}
          }
          if (typeof tick.label === "string") {
            tick = {...tick, label: render_icon_text(tick.label)}
          }
          return tick
        }
        return {
          value: date || datetime ? dayjs.unix(tick / 1000) : tick,
          label: render_icon_text(format_value(tick, tick, false))
        }
      })
    }
  }, [marks, format, labels])
  const formControlSx = React.useMemo(() => {
    if (orientation === "vertical") {
      return sx ? [{height: "100%"}, sx] : {height: "100%"}
    }
    return sx || undefined
  }, [orientation, sx])
  const sliderSx = React.useMemo(() => {
    // MUI centres the thumbs on the rail ends, so at start/end they overhang the
    // widget by half their width and collide with the container edge or label.
    const thumbInset = (size === "small" ? 12 : 20) / 2
    const orientationSx = orientation !== "vertical" ?
      {width: `calc(100% - ${2 * thumbInset}px)`, mx: `${thumbInset}px`} :
      {height: `calc(100% - ${2 * thumbInset}px)`, my: `${thumbInset}px`}
    const baseSx = bar_color == null ? [] : [SLIDER_BASE_SX]
    const emptySx = empty ? [{"& .MuiSlider-thumb": {display: "none"}}] : []
    return sx ? [...baseSx, orientationSx, ...emptySx, sx] : [...baseSx, orientationSx, ...emptySx]
  }, [sx, orientation, bar_color, size, empty])
  const sliderStyle = React.useMemo(() => {
    return bar_color == null ? undefined : {"--pmui-slider-bar-color": bar_color}
  }, [bar_color])

  return (
    <FormControl disabled={disabled} fullWidth sx={formControlSx}>
      {editable ? (
        <Box sx={{display: "flex", flexDirection: "row", alignItems: "center", width: "100%"}}>
          <FormLabel sx={{mr: "0.5em", maxWidth: "50%", overflowWrap: "break-word", whiteSpace: "normal"}}>
            {label && <>{render_icon_text(label)}: </>}
          </FormLabel>
          <Box sx={{display: "flex", flexDirection: "row", flexGrow: 1}}>
            {(!inline_layout || orientation === "vertical") && <TextField
              color={color}
              disabled={disabled}
              inputRef={editableRef}
              onBlur={() => { setFocused(false); commitValue(0) }}
              onChange={(e) => handleChange(e, 0)}
              onFocus={() => setFocused(true)}
              onKeyDown={(e) => handleKeyDown(e, 0)}
              size="small"
              sx={{flexGrow: 1, minWidth: 0, mr: "0.5em"}}
              value={Array.isArray(value) ? (editableValue ? editableValue[0] : "") : editableValue}
              variant="standard"
              slotProps={{
                input: {
                  sx: {ml: "0.5em", mt: "0.2em"},
                  endAdornment: spinner(increment, 0),
                }
              }}
            />}
            {(!inline_layout || orientation === "vertical") && Array.isArray(value) && (
              <>
                <Typography sx={{alignSelf: "center", fontWeight: 600}}>-</Typography>
                <TextField
                  color={color}
                  disabled={disabled}
                  onBlur={() => { setFocused(false); commitValue(1) }}
                  onChange={(e) => handleChange(e, 1)}
                  onFocus={() => setFocused(true)}
                  onKeyDown={(e) => handleKeyDown(e, 1)}
                  size="small"
                  sx={{flexGrow: 1, minWidth: 0, ml: "0.5em"}}
                  value={Array.isArray(value) ? (editableValue ? editableValue[1] : "") : editableValue}
                  variant="standard"
                  slotProps={{
                    input: {
                      sx: {ml: "0.5em", mt: "0.2em"},
                      endAdornment: spinner(increment, 1)
                    }
                  }}
                />
              </>
            )}
            {model.description ? render_description({model, el, view}) : null}
          </Box>
        </Box>
      ) : (
        <FormLabel>
          {label && <>{render_icon_text(label)}{show_value && ": "}</>}
          { show_value &&
          <strong>
            {render_icon_text(value_label)}
          </strong>
          }
          {model.description && render_description({model, el, view})}
        </FormLabel>)}
      <Box sx={{display: "flex", flexDirection: orientation !== "vertical"? "row" : "initial", alignItems: "center", width: "100%", height: "100%"}}>
        {editable && inline_layout && orientation !== "vertical" && Array.isArray(value) && (
          <TextField
            color={color}
            disabled={disabled}
            onBlur={() => { setFocused(false); commitValue(0) }}
            onChange={(e) => handleChange(e, 0)}
            onFocus={() => setFocused(true)}
            onKeyDown={(e) => handleKeyDown(e, 0)}
            size="small"
            sx={{...(orientation !== "vertical" ? {flexShrink: 1.2} : {}), mr: "0.8em", minWidth: 0}}
            value={Array.isArray(value) ? (editableValue ? editableValue[0] : "") : editableValue}
            variant="standard"
            slotProps={{
              input: {
                sx: {ml: "0.5em", mt: "0.2em"},
                endAdornment: spinner(increment, 0),
              }
            }}
          />)}
        <Slider
          color={color}
          dir={direction}
          disabled={slider_disabled}
          getAriaLabel={() => render_icon_text_as_string(label)}
          getAriaValueText={aria_value_text}
          marks={ticks}
          max={end}
          min={start}
          orientation={orientation}
          onChange={(_, newValue) => setDragValue(newValue)}
          onChangeCommitted={(_, newValue) => { setValue(newValue); setValueThrottled(newValue) }}
          ref={ref}
          size={MUI_SIZE(size)}
          step={date ? step*86400000 : (datetime ? step*1000 : step)}
          sx={denseSx(size, sliderSx)}
          style={sliderStyle}
          track={empty ? false : track}
          value={empty ? start : value}
          valueLabelDisplay={tooltips === "auto" ? "auto" : tooltips ? "on" : "off"}
          valueLabelFormat={(d, i) => render_icon_text(format_value(d, i))}
        />
        {editable && inline_layout && orientation !== "vertical" && (
          <TextField
            color={color}
            disabled={disabled}
            onBlur={() => { setFocused(false); commitValue(1) }}
            onChange={(e) => handleChange(e, 1)}
            onFocus={() => setFocused(true)}
            onKeyDown={(e) => handleKeyDown(e, 1)}
            size="small"
            sx={{flexShrink: Array.isArray(value) ? 1.2 : 2.3, minWidth: 0, ml: "0.8em"}}
            value={Array.isArray(value) ? (editableValue ? editableValue[1] : "") : editableValue}
            variant="standard"
            slotProps={{
              input: {
                sx: {ml: "0.5em", mt: "0.2em"},
                endAdornment: spinner(increment, Array.isArray(value) ? 1 : 0)
              }
            }}
          />
        )}
      </Box>
    </FormControl>
  );
}
