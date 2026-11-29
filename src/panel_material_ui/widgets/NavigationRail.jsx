import Badge from "@mui/material/Badge"
import Box from "@mui/material/Box"
import ButtonBase from "@mui/material/ButtonBase"
import Tooltip from "@mui/material/Tooltip"
import {render_icon, render_icon_text} from "./utils"

const RAIL_SX = {
  display: "flex",
  flexDirection: "column",
  alignItems: "stretch",
  gap: "12px",
  py: "12px",
  height: "100%",
  boxSizing: "border-box",
  containerType: "inline-size",
}

const SPACER_SX = {flexGrow: 1, minHeight: "12px"}

const VISUALLY_HIDDEN = {
  position: "absolute",
  width: "1px",
  height: "1px",
  padding: 0,
  margin: "-1px",
  overflow: "hidden",
  clip: "rect(0 0 0 0)",
  whiteSpace: "nowrap",
  border: 0,
}

const ITEM_SX = {
  display: "flex",
  flexDirection: "column",
  alignItems: "center",
  gap: "4px",
  width: "100%",
  px: "4px",
  boxSizing: "border-box",
  color: "text.secondary",
  fontFamily: "inherit",
  fontSize: "12px",
  fontWeight: 500,
  lineHeight: "16px",
  letterSpacing: "0.03em",
  textAlign: "center",
  textDecoration: "none",
  "& .pmui-rail-pill": {
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    flexShrink: 0,
    width: "56px",
    height: "32px",
    borderRadius: "16px",
    transition: "background-color 150ms",
  },
  "& .pmui-rail-label": {
    maxWidth: "100%",
    overflow: "hidden",
    textOverflow: "ellipsis",
    whiteSpace: "nowrap",
  },
  "& .MuiBadge-badge": {
    height: "16px",
    minWidth: "16px",
    px: "4px",
    fontSize: "11px",
    fontWeight: 700,
  },
  "&:hover .pmui-rail-pill": {bgcolor: "action.hover"},
  "&.Mui-focusVisible .pmui-rail-pill": {
    outline: "2px solid var(--pmui-rail-accent)",
    outlineOffset: "2px",
  },
  "&.active": {color: "text.primary", fontWeight: 700},
  "&.active .pmui-rail-pill": {
    bgcolor: "rgba(var(--pmui-rail-accent-channel) / calc(var(--mui-palette-action-selectedOpacity, 0.08) + 0.08))",
    color: "var(--pmui-rail-accent)",
  },
  "&.Mui-disabled": {opacity: 0.38},
  // In a wide container, e.g. when a Page moves the rail into its drawer on
  // small screens, destinations are laid out as rows like a navigation drawer.
  "@container (min-width: 160px)": {
    flexDirection: "row",
    justifyContent: "flex-start",
    gap: "12px",
    px: "12px",
    fontSize: "14px",
    textAlign: "left",
  },
}

export function render({model}) {
  const [active, setActive] = model.useState("active")
  const [badge_color] = model.useState("badge_color")
  const [badge_max] = model.useState("badge_max")
  const [color] = model.useState("color")
  const [disabled] = model.useState("disabled")
  const [items] = model.useState("items")
  const [sx] = model.useState("sx")

  const railSx = React.useMemo(() => ({...RAIL_SX, ...(sx || {})}), [sx])
  const accentStyle = {
    "--pmui-rail-accent": `var(--mui-palette-${color}-main)`,
    "--pmui-rail-accent-channel": `var(--mui-palette-${color}-mainChannel)`,
  }

  const render_item = (item, index) => {
    if (item == null || item.label === "---") {
      return <Box key={`spacer-${index}`} className="pmui-rail-spacer" sx={SPACER_SX} aria-hidden="true"/>
    }
    const isObject = typeof item === "object"
    const item_label = isObject ? item.label : item
    const selectable = isObject ? (item.selectable ?? true) : true
    const isActive = selectable && index === active
    const icon = isObject ? (isActive ? (item.active_icon || item.icon) : item.icon) : null
    const badge = isObject ? item.badge : null
    const showBadge = badge != null && badge !== false && badge !== "" && badge !== 0
    const badgeText = showBadge ? (typeof badge === "number" && badge > badge_max ? `${badge_max}+` : String(badge)) : null
    const href = isObject ? item.href : null

    let iconNode = icon ? render_icon(icon, null, null, null, isActive ? "filled" : "outlined") : null
    if (showBadge) {
      iconNode = (
        <Badge
          badgeContent={badge}
          color={badge_color}
          max={badge_max}
          slotProps={{badge: {"aria-hidden": true}}}
        >
          {iconNode || <span style={{width: 24, height: 24}}/>}
        </Badge>
      )
    }

    const button = (
      <ButtonBase
        key={`item-${index}`}
        aria-current={isActive ? "page" : undefined}
        className={isActive ? "pmui-rail-item active" : "pmui-rail-item"}
        component={href ? "a" : "button"}
        disabled={disabled}
        disableRipple
        href={href || undefined}
        target={(href && item.target) || undefined}
        onClick={() => {
          if (selectable) {
            setActive(index)
          }
          model.send_msg({type: "click", item: index})
        }}
        style={accentStyle}
        sx={ITEM_SX}
      >
        <span className="pmui-rail-pill">{iconNode}</span>
        <span className="pmui-rail-label">{render_icon_text(item_label)}</span>
        {badgeText && <span style={VISUALLY_HIDDEN}>{`(${badgeText})`}</span>}
      </ButtonBase>
    )
    const tooltip = isObject ? item.tooltip : null
    if (tooltip) {
      return (
        <Tooltip key={`item-${index}`} title={render_icon_text(tooltip)} placement="right" describeChild disableInteractive>
          {button}
        </Tooltip>
      )
    }
    return button
  }

  return (
    <Box className="pmui-navigation-rail" sx={railSx}>
      {(items || []).map(render_item)}
    </Box>
  )
}
