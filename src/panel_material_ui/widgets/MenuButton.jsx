import Button from "@mui/material/Button"
import Divider from "@mui/material/Divider"
import ListItemIcon from "@mui/material/ListItemIcon"
import MenuItem from "@mui/material/MenuItem"
import ArrowDropDownIcon from "@mui/icons-material/ArrowDropDown"
import {CustomMenu, MenuItemLabel} from "./menu"
import {render_button_label, render_icon, render_icon_text, useAria} from "./utils"

const MENU_BUTTON_BASE_SX = {
  "&.MuiButton-sizeSmall": {py: "6px"}
}

export function render(props, ref) {
  const {compactLabel, data, el, model, view, ...other} = props
  const [color] = model.useState("color")
  const [disabled] = model.useState("disabled")
  const [icon] = model.useState("icon")
  const [icon_size] = model.useState("icon_size")
  const [items] = model.useState("items")
  const [label] = model.useState("label")
  const [loading] = model.useState("loading")
  const [size] = model.useState("size")
  const [variant] = model.useState("variant")
  const [sx] = model.useState("sx")
  const [open, setOpen] = React.useState(false)
  const buttonSx = React.useMemo(
    () => (sx ? [MENU_BUTTON_BASE_SX, sx] : MENU_BUTTON_BASE_SX),
    [sx]
  )
  const anchorEl = React.useRef(null)
  const menuId = React.useId()
  const hasIcons = items.some(item => item?.icon && item.label !== "---")
  const aria = useAria(model)

  if (ref == null || (Object.entries(ref).length === 0 && ref.constructor === Object)) {
    ref = undefined
  }
  React.useEffect(() => {
    const focus_cb = (msg) => anchorEl.current?.focus()
    model.on("msg:custom", focus_cb)
    return () => model.off("msg:custom", focus_cb)
  }, [])

  return (
    <div ref={ref}>
      <Button
        aria-controls={open ? menuId : undefined}
        aria-expanded={String(open)}
        aria-haspopup="menu"
        aria-label={compactLabel}
        color={color}
        disabled={disabled}
        endIcon={<ArrowDropDownIcon />}
        fullWidth
        loading={loading}
        onClick={() => setOpen(!open)}
        ref={anchorEl}
        size={size}
        startIcon={icon && render_icon(icon, null, size, icon_size)}
        sx={buttonSx}
        variant={variant}
        {...aria}
        {...other}
      >
        {render_button_label(label, compactLabel)}
      </Button>
      <CustomMenu
        anchorEl={() => anchorEl.current}
        listProps={{id: menuId}}
        open={open}
        onClose={() => setOpen(false)}
        view={view}
      >
        {items.map((item, index) => {
          if (item === null || item.label === "---") {
            return <Divider key={`divider-${index}`} />
          }
          const menuItem = (
            <MenuItem
              key={`menu-item-${index}`}
              component={item.href == null ? "li" : "a"}
              href={item.href}
              onClick={() => {
                setOpen(false)
                model.send_msg({type: "click", item: index})
              }}
              sx={item.color ? theme => ({color: theme.palette[item.color]?.main ?? item.color}) : undefined}
              target={item.href ? (item.target ?? "_blank") : null}
            >
              {hasIcons && (
                <ListItemIcon sx={item.color ? {color: "inherit"} : undefined}>
                  {item.icon && render_icon(item.icon, null, "small", item.icon_size)}
                </ListItemIcon>
              )}
              <MenuItemLabel label={typeof item === "string" ? item : item.label} hint={item.hint} />
            </MenuItem>
          )
          if (item.tooltip) {
            return (
              <Tooltip
                key={`menu-item-tooltip-${index}`}
                title={render_icon_text(item.tooltip)}
                placement="right"
                disableInteractive
              >
                {menuItem}
              </Tooltip>
            )
          }
          return menuItem
        })}
      </CustomMenu>
    </div>
  )
}
