import Badge from "@mui/material/Badge"
import Box from "@mui/material/Box"
import ButtonBase from "@mui/material/ButtonBase"
import Divider from "@mui/material/Divider"
import MenuItem from "@mui/material/MenuItem"
import Tooltip from "@mui/material/Tooltip"
import {CustomMenu} from "./menu"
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

const SECTION_SX = {
  display: "flex",
  flexDirection: "column",
  alignItems: "stretch",
  gap: "12px",
}

// The narrow rail shows a section as a divider; a wide one, e.g. in the drawer
// of a Page on small screens, shows its label as a header instead.
const SECTION_HEADER_SX = {
  display: "flex",
  alignItems: "center",
  "& .pmui-rail-section-divider": {flexGrow: 1, mx: "16px"},
  "& .pmui-rail-section-icon": {display: "none"},
  "& .pmui-rail-section-label": VISUALLY_HIDDEN,
  "&.first .pmui-rail-section-divider": {visibility: "hidden"},
  "@container (min-width: 160px)": {
    gap: "12px",
    px: "24px",
    pt: "8px",
    color: "text.secondary",
    fontSize: "12px",
    fontWeight: 500,
    lineHeight: "16px",
    letterSpacing: "0.5px",
    "& .pmui-rail-section-divider": {display: "none"},
    // An icon sits in the column of the destinations' icons, its label in
    // the column of their labels.
    "&.with-icon": {px: "12px"},
    "& .pmui-rail-section-icon": {display: "inline-flex", justifyContent: "center", width: "56px", flexShrink: 0},
    "& .pmui-rail-section-label": {
      position: "static",
      width: "auto",
      height: "auto",
      margin: 0,
      overflow: "hidden",
      clip: "auto",
      textOverflow: "ellipsis",
      whiteSpace: "nowrap",
    },
  },
}

const SECTION_END_SX = {mx: "16px"}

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

const MENU_ANCHOR_ORIGIN = {vertical: "top", horizontal: "right"}
const MENU_TRANSFORM_ORIGIN = {vertical: "top", horizontal: "left"}

function is_spacer(item) {
  return item == null || item.label === "---"
}

function is_section(item) {
  return item != null && typeof item === "object" && Array.isArray(item.items)
}

// A top-level destination is addressed by its index, others by their path.
function to_index(path) {
  return path.length === 1 ? path[0] : path
}

function resolve(items, path) {
  let item = items?.[path[0]]
  if (path.length > 1) {
    item = item?.items?.[path[1]]
  }
  return item
}

function render_menu_item(item, index, path, model, close) {
  if (is_spacer(item)) {
    return <Divider key={`divider-${index}`}/>
  }
  const isObject = typeof item === "object"
  const label = isObject ? item.label : item
  const href = isObject ? item.href : null
  const menuItem = (
    <MenuItem
      key={`menu-item-${index}`}
      component={href ? "a" : "li"}
      href={href || undefined}
      target={(href && item.target) || undefined}
      onClick={() => {
        close()
        model.send_msg({type: "click", item: [...path, index]})
      }}
    >
      {isObject && item.icon && render_icon(item.icon, null, null, null, null, {paddingRight: "1.5em"})}
      {render_icon_text(label)}
    </MenuItem>
  )
  if (isObject && item.tooltip) {
    return (
      <Tooltip key={`menu-item-tooltip-${index}`} title={render_icon_text(item.tooltip)} placement="right" disableInteractive>
        {menuItem}
      </Tooltip>
    )
  }
  return menuItem
}

export function render({model, view}) {
  const [active, setActive] = model.useState("active")
  const [badge_color] = model.useState("badge_color")
  const [badge_max] = model.useState("badge_max")
  const [color] = model.useState("color")
  const [disabled] = model.useState("disabled")
  const [items] = model.useState("items")
  const [sx] = model.useState("sx")
  const [menu, setMenu] = React.useState(null)
  const menuId = React.useId()
  const sectionId = React.useId()

  const menuItems = menu == null ? null : resolve(items, menu.path)?.menu
  // An empty menu stays closed until on_click fills its items.
  const menuVisible = Array.isArray(menuItems) && menuItems.length > 0 && menu.anchor.isConnected
  const closeMenu = () => setMenu(null)

  React.useEffect(() => {
    // The destination's button remounts e.g. when its tooltip changes.
    if (menu != null && !menu.anchor.isConnected) {
      setMenu(null)
    }
  }, [items])

  const railSx = React.useMemo(() => ({...RAIL_SX, ...(sx || {})}), [sx])
  const accentStyle = {
    "--pmui-rail-accent": `var(--mui-palette-${color}-main)`,
    "--pmui-rail-accent-channel": `var(--mui-palette-${color}-mainChannel)`,
  }

  const activePath = active == null ? null : (Array.isArray(active) ? active : [active])
  // A destination is also active while one of its sub-destinations is.
  const is_active = (path) => activePath != null && activePath.length >= path.length && path.every((i, depth) => activePath[depth] === i)

  const render_item = (item, path) => {
    const key = path.join("-")
    if (is_spacer(item)) {
      return <Box key={`spacer-${key}`} className="pmui-rail-spacer" sx={SPACER_SX} aria-hidden="true"/>
    }
    const isObject = typeof item === "object"
    const item_label = isObject ? item.label : item
    const selectable = isObject ? (item.selectable ?? true) : true
    const isActive = selectable && is_active(path)
    const icon = isObject ? (isActive ? (item.active_icon || item.icon) : item.icon) : null
    const badge = isObject ? item.badge : null
    const showBadge = badge != null && badge !== false && badge !== "" && badge !== 0
    const badgeText = showBadge ? (typeof badge === "number" && badge > badge_max ? `${badge_max}+` : String(badge)) : null
    const hasMenu = isObject && Array.isArray(item.menu)
    const href = isObject && !hasMenu ? item.href : null
    const menuOpen = hasMenu && menuVisible && menu.key === key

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
        key={`item-${key}`}
        aria-controls={menuOpen ? menuId : undefined}
        aria-current={isActive ? "page" : undefined}
        aria-expanded={hasMenu ? String(menuOpen) : undefined}
        aria-haspopup={hasMenu ? "menu" : undefined}
        className={isActive ? "pmui-rail-item active" : "pmui-rail-item"}
        component={href ? "a" : "button"}
        disabled={disabled}
        disableRipple
        href={href || undefined}
        target={(href && item.target) || undefined}
        onClick={(event) => {
          if (hasMenu) {
            setMenu({path, key, anchor: event.currentTarget})
          } else {
            setMenu(null)
            if (selectable) {
              setActive(to_index(path))
            }
          }
          model.send_msg({type: "click", item: to_index(path)})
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
        <Tooltip key={`item-${key}`} title={render_icon_text(tooltip)} placement="right" describeChild disableInteractive>
          {button}
        </Tooltip>
      )
    }
    return button
  }

  // A section is a group of its destinations; a section without any is
  // skipped rather than announced as an empty group. Spacers only work at
  // the top level.
  const render_section = (item, index, first) => {
    const members = item.items
      .map((child, i) => (is_spacer(child) ? null : render_item(child, [index, i])))
      .filter(Boolean)
    if (members.length === 0) {
      return null
    }
    const labelId = `${sectionId}-${index}`
    return (
      <Box key={`section-${index}`} className="pmui-rail-section" role="group" aria-labelledby={labelId} sx={SECTION_SX}>
        <Box className={["pmui-rail-section-header", first && "first", item.icon && "with-icon"].filter(Boolean).join(" ")} sx={SECTION_HEADER_SX}>
          <Divider className="pmui-rail-section-divider" aria-hidden="true"/>
          {item.icon && <span className="pmui-rail-section-icon" aria-hidden="true">{render_icon(item.icon, null, "18px", "18px")}</span>}
          <span id={labelId} className="pmui-rail-section-label" aria-hidden="true">{render_icon_text(item.label)}</span>
        </Box>
        {members}
      </Box>
    )
  }

  // A destination after a section gets a divider of its own, so it does not
  // read as part of that section.
  const children = []
  let previous = null
  ;(items || []).forEach((item, index) => {
    if (is_section(item)) {
      const section = render_section(item, index, children.length === 0)
      if (section) {
        children.push(section)
        previous = "section"
      }
      return
    }
    if (previous === "section" && !is_spacer(item)) {
      children.push(<Divider key={`section-end-${index}`} className="pmui-rail-section-end" aria-hidden="true" sx={SECTION_END_SX}/>)
    }
    children.push(render_item(item, [index]))
    previous = is_spacer(item) ? "spacer" : "item"
  })

  return (
    <Box className="pmui-navigation-rail" sx={railSx}>
      {children}
      <CustomMenu
        anchorEl={menu?.anchor}
        anchorOrigin={MENU_ANCHOR_ORIGIN}
        listProps={{id: menuId}}
        onClose={closeMenu}
        open={menuVisible}
        placement="right-start"
        transformOrigin={MENU_TRANSFORM_ORIGIN}
        view={view}
      >
        {(menuItems || []).map((item, index) => render_menu_item(item, index, menu.path, model, closeMenu))}
      </CustomMenu>
    </Box>
  )
}
