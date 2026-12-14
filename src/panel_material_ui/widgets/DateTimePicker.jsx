import {LocalizationProvider} from "@mui/x-date-pickers/LocalizationProvider"
import {AdapterDayjs} from "@mui/x-date-pickers/AdapterDayjs"
import {DatePicker} from "@mui/x-date-pickers/DatePicker"
import {DateTimePicker} from "@mui/x-date-pickers/DateTimePicker"
import dayjs from "dayjs"
import {render_description} from "./description"
import {MUI_SIZE, denseSx, render_icon_text, overlay_container, useInputLabel} from "./utils"

const DATE_TIME_PICKER_BASE_SX = {width: "100%"}

export function render({model, view, el}) {
  const [clearable] = model.useState("clearable")
  const [color] = model.useState("color")
  const [disabled] = model.useState("disabled")
  const [disabled_dates] = model.useState("disabled_dates")
  const [disable_future] = model.useState("disable_future")
  const [disable_past] = model.useState("disable_past")
  const [enabled_dates] = model.useState("enabled_dates")
  const [error_state] = model.useState("error_state")
  const [format] = model.useState("format")
  const [helper_text] = model.useState("helper_text")
  const [label] = model.useState("label")
  const [max_date] = model.useState("end")
  const [min_date] = model.useState("start")
  const [open_to] = model.useState("open_to")
  const [size] = model.useState("size")
  const [sx] = model.useState("sx")
  const [variant] = model.useState("variant")
  const inputLabel = useInputLabel(model, variant)
  const [modelValue] = model.useState("value")
  const [views] = model.useState("views")
  const pickerSx = React.useMemo(
    () => (sx ? [DATE_TIME_PICKER_BASE_SX, sx] : DATE_TIME_PICKER_BASE_SX),
    [sx]
  )

  const time = model.esm_constants.time

  const timeProps = {}
  if (time) {
    const [military_time] = model.useState("military_time")
    timeProps.ampm = !military_time
  }

  function parseDate(d) {
    if (d === null || d === undefined) {
      return null
    }

    // Handle array values (for range pickers)
    if (Array.isArray(d)) {
      return d.map(timestamp => dayjs(timestamp))
    }

    // Handle numeric timestamp (milliseconds since epoch)
    if (typeof d === "number") {
      // Create a dayjs date from the timestamp
      // For non-time components, use UTC parsing to avoid timezone issues
      if (!time) {
        // Create date from milliseconds, then extract only the date part
        const date = new Date(d);
        const year = date.getUTCFullYear()
        const month = date.getUTCMonth()
        const day = date.getUTCDate()

        // Set to noon to avoid timezone issues
        return dayjs().year(year).month(month).date(day).hour(12)
      } else {
        // For time components, use local timezone as expected
        return dayjs(d)
      }
    }

    // Handle string values
    if (typeof d === "string") {
      return dayjs(d)
    }

    return dayjs(d)
  }

  const [value, setValue] = React.useState(() => parseDate(modelValue));
  const [internalValue, setInternalValue] = React.useState(() => parseDate(modelValue));
  const [isCalendarOpen, setIsCalendarOpen] = React.useState(false);
  const lastCommittedRef = React.useRef(null);
  const ref = React.useRef(null);

  React.useEffect(() => {
    const handler = () => {
      ref.current?.focus()
    }
    model.on("msg:custom", handler)
    return () => model.off("msg:custom", handler)
  }, [model])

  // Update local state when model value changes from Python
  React.useEffect(() => {
    const parsedDate = parseDate(modelValue);
    // Track the value Python actually holds, so re-picking a date the server
    // rejected (and reset) is sent again instead of being deduplicated.
    lastCommittedRef.current = formatDateForPython(parsedDate);
    setValue(parsedDate);
    setInternalValue(parsedDate);
  }, [modelValue]);

  // Format the date value for Python
  function formatDateForPython(date) {
    if (!date || !date.isValid()) {
      return null;
    }

    if (time) {
      // For DateTimePicker, format with time
      return date.format("YYYY-MM-DD HH:mm:ss");
    } else {
      // For DatePicker, manually construct the date string to avoid timezone issues
      const year = date.year();
      const month = date.month() + 1; // dayjs months are 0-indexed
      const day = date.date();

      // Format with leading zeros
      return `${year}-${month.toString().padStart(2, "0")}-${day.toString().padStart(2, "0")}`;
    }
  }

  // Safely update the model value
  function updateModelValue(date) {
    if (!date) {
      if (clearable) {
        lastCommittedRef.current = null;
        setValue(null);
        setInternalValue(null);
        model.value = null;
      }
      return;
    }

    if (!date.isValid()) {
      // Partial/incomplete edit (e.g. only some date sections filled in) -
      // do not clear the committed value, just restore the display.
      setInternalValue(value)
      return;
    }

    const formattedDate = formatDateForPython(date);
    // Skip update if this is the same value we just committed
    if (lastCommittedRef.current === formattedDate) {
      return;
    }

    lastCommittedRef.current = formattedDate;

    // Update the model
    setValue(date);
    model.value = formattedDate;
  }

  // Handle calendar open
  const handleOpen = () => {
    setIsCalendarOpen(true)
  };

  // Handle changes from the date picker UI
  const handleChange = (newValue) => {
    // Ignore transient invalid states produced while a section is being
    // typed (e.g. only the year digit typed so far) so the other, already
    // filled-in sections aren't wiped from the display mid-edit. A fully
    // empty field is reported as `null`, not an invalid date, so that case
    // is still tracked to support clearing.
    if (!newValue || newValue.isValid()) {
      setInternalValue(newValue)
    }

    // For direct calendar selection, update immediately
    if (isCalendarOpen && newValue && newValue.isValid()) {
      updateModelValue(newValue)
    }
  };

  // Handle explicit accept (enter key or click on today button)
  const handleAccept = (newValue) => {
    updateModelValue(newValue)
  };

  // Handle blur to catch manual edits
  const handleBlur = () => {
    if (!isCalendarOpen) {  // Don't update on blur if calendar is open
      updateModelValue(internalValue)
    }
  };

  // Handle calendar close
  const handleClose = () => {
    setIsCalendarOpen(false)
  };

  // Check whether a given date falls within a specified range.
  function dateInRange(date, range) {
    let from, to;
    if (Array.isArray(range)) {
      from = parseDate(range[0])
      to = parseDate(range[1])
    } else if (range && typeof range === "object" && range.from && range.to) {
      from = parseDate(range.from)
      to = parseDate(range.to)
    } else {
      return false;
    }
    return date >= from && date <= to
  }

  const getDateOnly = (date) => dayjs(date).format("YYYY-MM-DD")

  // Check whether the given date (JS Date) is in a list of dates or ranges.
  function inList(date, list) {
    if (!list || list.length === 0) { return false }
    for (const item of list) {
      if (Array.isArray(item) || (item && typeof item === "object" && ("from" in item || "to" in item))) {
        if (dateInRange(date, item)) {
          return true
        }
      } else {
        // Compare single date values for a day-level match.
        if (getDateOnly(item) === getDateOnly(date)) {
          return true
        }
      }
    }
    return false
  }

  function shouldDisableDate(date) {
    if (enabled_dates && enabled_dates.length > 0) {
      return !inList(date, enabled_dates)
    }
    if (disabled_dates && disabled_dates.length > 0) {
      return inList(date, disabled_dates)
    }
    return false
  }

  // Use the appropriate component based on whether we need date+time or just date
  const Component = time ? DateTimePicker : DatePicker

  // Handle keyboard events (like Enter)
  const handleKeyDown = (e) => {
    if (e.key === "Enter" && internalValue && internalValue.isValid()) {
      updateModelValue(internalValue)
      e.preventDefault()
    }
  }

  return (
    <LocalizationProvider dateAdapter={AdapterDayjs}>
      <Component
        disabled={disabled}
        disableFuture={disable_future}
        disablePast={disable_past}
        format={format}
        fullWidth
        inputRef={ref}
        label={model.description ? <>{render_icon_text(label)}{render_description({model, el, view})}</> : render_icon_text(label)}
        minDate={min_date ? parseDate(min_date) : undefined}
        maxDate={max_date ? parseDate(max_date) : undefined}
        openTo={open_to}
        onChange={handleChange}
        onAccept={handleAccept}
        onClose={handleClose}
        onOpen={handleOpen}
        shouldDisableDate={shouldDisableDate}
        value={internalValue}
        views={views}
        slotProps={{
          field: {clearable, onClear: () => updateModelValue(null)},
          textField: {
            variant,
            size: MUI_SIZE(size),
            color,
            // MUI's OutlinedInput has no native size="large" variant, so
            // compensate the same way TextField-based widgets do; "small"
            // is left to MUI's own native small styling, which already works.
            // The picker-level sx is passed here too because slotProps.textField.sx
            // replaces it rather than merging with it.
            sx: size === "large" ? denseSx(size, pickerSx) : pickerSx,
            error: error_state,
            helperText: helper_text ? render_icon_text(helper_text) : undefined,
            onBlur: handleBlur,
            onKeyDown: handleKeyDown,
            slotProps: {
              inputLabel,
              input: {
                onBlur: handleBlur
              }
            }
          },
          popper: {container: overlay_container(view.container)}
        }}
        {...timeProps}
      />
    </LocalizationProvider>
  );
}
