import Box from "@mui/material/Box"
import Checkbox from "@mui/material/Checkbox"
import FormControl from "@mui/material/FormControl"
import FormControlLabel from "@mui/material/FormControlLabel"
import FormLabel from "@mui/material/FormLabel"
import Radio from "@mui/material/Radio"
import RadioGroup from "@mui/material/RadioGroup"
import Typography from "@mui/material/Typography"
import {alpha, useTheme} from "@mui/material/styles"
import {render_description} from "./description"
import {MUI_SIZE, denseLabelSx, denseSx, render_icon, render_icon_text} from "./utils"

const CARD_SIZES = {
  small: {p: 1, gap: 1, titleVariant: "body2", descVariant: "caption", iconSize: "1.125rem"},
  medium: {p: 1.5, gap: 1.5, titleVariant: "body1", descVariant: "body2", iconSize: "1.25rem"},
  large: {p: 2, gap: 1.5, titleVariant: "subtitle1", descVariant: "body2", iconSize: "1.5rem"},
}

export function render({model, el, view}) {
  const [color] = model.useState("color")
  const [descriptions] = model.useState("descriptions")
  const [disabled] = model.useState("disabled")
  const [disabled_options] = model.useState("disabled_options")
  const [icons] = model.useState("icons")
  const [inline] = model.useState("inline")
  const [label] = model.useState("label")
  const [label_placement] = model.useState("label_placement")
  const [options] = model.useState("options")
  const [size] = model.useState("size")
  const [sx] = model.useState("sx")
  const [value, setValue] = model.useState("value")
  const [variant] = model.useState("variant")
  const exclusive = model.esm_constants.exclusive

  const theme = useTheme()
  const labelId = React.useId()
  const ref = React.useRef(null)
  const cardRefs = React.useRef([])

  const descList = Array.isArray(descriptions) ? descriptions : []
  const iconList = Array.isArray(icons) ? icons : []
  const disabledSet = React.useMemo(
    () => new Set(Array.isArray(disabled_options) ? disabled_options : []),
    [disabled_options]
  )
  const selectedValues = Array.isArray(value) ? value : []

  const isChecked = (option) => (exclusive ? value === option : selectedValues.includes(option))

  const toggleOption = (option) => {
    if (disabled || disabledSet.has(option)) {
      return
    }
    if (exclusive) {
      if (value !== option) {
        setValue(option)
      }
    } else if (selectedValues.includes(option)) {
      setValue(selectedValues.filter((v) => v !== option))
    } else {
      setValue([...selectedValues, option])
    }
  }

  React.useEffect(() => {
    const focus_cb = () => {
      if (variant === "card") {
        const activeIdx = options.findIndex((opt) => !disabledSet.has(opt) && isChecked(opt))
        const fallbackIdx = options.findIndex((opt) => !disabledSet.has(opt))
        const targetIdx = activeIdx >= 0 ? activeIdx : fallbackIdx
        if (targetIdx >= 0) {
          cardRefs.current[targetIdx]?.focus()
        }
      } else {
        ref.current?.focus()
      }
    }
    model.on("msg:custom", focus_cb)
    return () => model.off("msg:custom", focus_cb)
  }, [variant, options, value, disabledSet])

  const labelEl = label ? (
    <FormLabel id={labelId} sx={variant === "card" ? {mb: 1} : undefined}>
      {render_icon_text(label)}
      {model.description ? render_description({model, el, view}) : null}
    </FormLabel>
  ) : null

  if (variant === "card") {
    const accent = theme.palette[color]?.main || theme.palette.primary.main
    const cardSize = CARD_SIZES[size] || CARD_SIZES.medium
    const enabledIndices = options
      .map((opt, i) => (disabled || disabledSet.has(opt) ? -1 : i))
      .filter((i) => i >= 0)

    const checkedEnabledIdx = enabledIndices.find((i) => isChecked(options[i]))
    const rovingFocusIdx = checkedEnabledIdx !== undefined ? checkedEnabledIdx : enabledIndices[0]

    const handleCardKeyDown = (event, index) => {
      if (disabled || disabledSet.has(options[index]) || !enabledIndices.length) {
        return
      }
      const pos = enabledIndices.indexOf(index)
      let targetIdx = null
      if (event.key === "ArrowDown" || event.key === "ArrowRight") {
        targetIdx = enabledIndices[(pos + 1) % enabledIndices.length]
      } else if (event.key === "ArrowUp" || event.key === "ArrowLeft") {
        targetIdx = enabledIndices[(pos - 1 + enabledIndices.length) % enabledIndices.length]
      } else if (event.key === "Home") {
        targetIdx = enabledIndices[0]
      } else if (event.key === "End") {
        targetIdx = enabledIndices[enabledIndices.length - 1]
      } else if (event.key === "Enter" || event.key === " ") {
        event.preventDefault()
        toggleOption(options[index])
        return
      }
      if (targetIdx !== null) {
        event.preventDefault()
        if (exclusive) {
          toggleOption(options[targetIdx])
        }
        cardRefs.current[targetIdx]?.focus()
      }
    }

    return (
      <FormControl component="fieldset" disabled={disabled} fullWidth>
        {labelEl}
        <Box
          ref={ref}
          role={exclusive ? "radiogroup" : "group"}
          aria-labelledby={label ? labelId : undefined}
          sx={[
            {
              display: "flex",
              flexDirection: inline ? "row" : "column",
              flexWrap: inline ? "wrap" : "nowrap",
              gap: 1,
              width: "100%",
            },
            ...(Array.isArray(sx) ? sx : sx ? [sx] : []),
          ]}
        >
          {options.map((option, index) => {
            const checked = isChecked(option)
            const isOptionDisabled = disabled || disabledSet.has(option)
            const optionDesc = descList[index]
            const optionIcon = iconList[index]
            const tabIndex = isOptionDisabled
              ? -1
              : (exclusive ? (index === rovingFocusIdx ? 0 : -1) : 0)

            return (
              <Box
                key={option}
                ref={(node) => {
                  cardRefs.current[index] = node
                }}
                role={exclusive ? "radio" : "checkbox"}
                aria-checked={checked ? "true" : "false"}
                aria-disabled={isOptionDisabled ? "true" : undefined}
                tabIndex={tabIndex}
                className={`pmui-choice-card${checked ? " Mui-selected" : ""}${isOptionDisabled ? " Mui-disabled" : ""}`}
                onClick={() => {
                  if (!isOptionDisabled) {
                    toggleOption(option)
                    cardRefs.current[index]?.focus()
                  }
                }}
                onKeyDown={(event) => handleCardKeyDown(event, index)}
                sx={{
                  display: "flex",
                  alignItems: "flex-start",
                  gap: cardSize.gap,
                  p: cardSize.p,
                  flex: inline ? "1 1 0" : undefined,
                  minWidth: 0,
                  borderRadius: 1,
                  border: "1px solid",
                  borderColor: checked ? accent : "divider",
                  boxShadow: checked ? `inset 3px 0 0 0 ${accent}` : "none",
                  bgcolor: checked
                    ? alpha(accent, theme.palette.mode === "dark" ? 0.16 : 0.08)
                    : "transparent",
                  color: "text.primary",
                  cursor: isOptionDisabled ? "default" : "pointer",
                  opacity: isOptionDisabled ? theme.palette.action.disabledOpacity : 1,
                  userSelect: "none",
                  transition: theme.transitions.create(["background-color", "border-color"], {
                    duration: theme.transitions.duration.shortest,
                  }),
                  "&:hover": isOptionDisabled ? undefined : {
                    bgcolor: checked
                      ? alpha(accent, theme.palette.mode === "dark" ? 0.22 : 0.12)
                      : "action.hover",
                  },
                  "&:focus": {outline: "none"},
                  "&:focus-visible": {
                    outline: `2px solid ${accent}`,
                    outlineOffset: "-2px",
                  },
                }}
              >
                {optionIcon && (
                  <Box
                    component="span"
                    aria-hidden="true"
                    sx={{
                      display: "inline-flex",
                      alignItems: "center",
                      mt: "2px",
                      flexShrink: 0,
                      color: checked ? accent : "text.secondary",
                    }}
                  >
                    {render_icon(optionIcon, null, null, cardSize.iconSize)}
                  </Box>
                )}
                <Box sx={{display: "flex", flexDirection: "column", minWidth: 0, flex: 1}}>
                  <Typography
                    component="span"
                    variant={cardSize.titleVariant}
                    sx={{fontWeight: 500, lineHeight: 1.4, color: "inherit"}}
                  >
                    {render_icon_text(option)}
                  </Typography>
                  {optionDesc && (
                    <Typography
                      component="span"
                      variant={cardSize.descVariant}
                      sx={{color: "text.secondary", lineHeight: 1.4, mt: 0.25}}
                    >
                      {optionDesc}
                    </Typography>
                  )}
                </Box>
              </Box>
            )
          })}
        </Box>
      </FormControl>
    )
  }

  const RadioButton = exclusive ? Radio : Checkbox
  const hasDescriptions = descList.some(Boolean)

  return (
    <FormControl component="fieldset" disabled={disabled} fullWidth>
      {labelEl}
      <RadioGroup
        aria-labelledby={label ? labelId : undefined}
        fullWidth
        ref={ref}
        row={inline}
        sx={denseSx(size, sx)}
        value={value}
      >
        {options.map((option, index) => {
          const optionDesc = descList[index]
          const optionIcon = iconList[index]
          const isOptionDisabled = disabled || disabledSet.has(option)
          const optionLabel = (optionDesc || optionIcon) ? (
            <Box sx={{display: "flex", alignItems: optionDesc ? "flex-start" : "center", gap: 1}}>
              {optionIcon && (
                <Box
                  component="span"
                  aria-hidden="true"
                  sx={{display: "inline-flex", alignItems: "center", mt: optionDesc ? "2px" : 0, color: "text.secondary"}}
                >
                  {render_icon(optionIcon, null, size)}
                </Box>
              )}
              <Box sx={{display: "flex", flexDirection: "column", minWidth: 0}}>
                <Box component="span">{render_icon_text(option)}</Box>
                {optionDesc && (
                  <Typography component="span" variant="body2" sx={{color: "text.secondary", lineHeight: 1.35}}>
                    {optionDesc}
                  </Typography>
                )}
              </Box>
            </Box>
          ) : render_icon_text(option)

          const baseLabelSx = denseLabelSx(size)
          const itemSx = hasDescriptions
            ? {...baseLabelSx, alignItems: "flex-start", "& .MuiRadio-root, & .MuiCheckbox-root": {mt: -0.5}}
            : baseLabelSx

          return (
            <FormControlLabel
              key={option}
              value={option}
              disabled={isOptionDisabled}
              label={optionLabel}
              labelPlacement={label_placement}
              sx={itemSx}
              control={
                <RadioButton
                  checked={isChecked(option)}
                  color={color}
                  size={MUI_SIZE(size)}
                  onClick={() => toggleOption(option)}
                />
              }
            />
          )
        })}
      </RadioGroup>
    </FormControl>
  )
}
