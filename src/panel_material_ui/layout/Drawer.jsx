import Drawer from "@mui/material/Drawer"
import Paper from "@mui/material/Paper"
import {apply_flex, child_model, render_icon} from "./utils"

const TAB_SIZE = 24
const TAB_LENGTH = 48
// Slightly longer than the drawer's slide and width transitions (225ms).
const TRANSITION_MS = 260

// An inline temporary drawer covers its parent container: the host is taken
// out of the parent's flow and the modal is mounted inside it, so the backdrop
// and paper overlay the siblings instead of pushing them.
const SCOPED_HOST_STYLE = {
  position: "absolute",
  top: "0px",
  left: "0px",
  width: "100%",
  height: "100%",
  margin: "0px",
  pointerEvents: "none",
  zIndex: "1",
}
const SCOPED_WRAPPER_STYLE = {position: "absolute", inset: 0, overflow: "hidden"}
const SCOPED_DRAWER_SX = {
  position: "absolute",
  pointerEvents: "auto",
  "& .MuiBackdrop-root": {position: "absolute"},
  "& .MuiDrawer-paper": {position: "absolute"},
}

const FOCUSABLE = [
  "a[href]", "button", "input", "select", "textarea", "summary", "[contenteditable]:not([contenteditable=false])", "[tabindex]",
].map((selector) => `${selector}:not([tabindex="-1"]):not([disabled])`).join(",")

const anchorToChevron = {
  left: {open: "chevron_left", closed: "chevron_right"},
  right: {open: "chevron_right", closed: "chevron_left"},
  top: {open: "expand_less", closed: "expand_more"},
  bottom: {open: "expand_more", closed: "expand_less"},
}

function deepActiveElement() {
  let active = document.activeElement
  while (active?.shadowRoot?.activeElement) {
    active = active.shadowRoot.activeElement
  }
  return active
}

// Panel components render inside their own shadow roots, so a plain
// querySelectorAll on the paper would miss their inputs and buttons.
function deepFocusable(root, found = []) {
  for (const el of root.querySelectorAll("*")) {
    if (el.matches(FOCUSABLE) && el.getClientRects().length > 0) { found.push(el) }
    if (el.shadowRoot) { deepFocusable(el.shadowRoot, found) }
  }
  return found
}

// Browsers make a radio group a single tab stop: the checked radio, or the
// first one when none is checked.
function tabStops(items) {
  const groups = new Map()
  for (const el of items) {
    if (el.type !== "radio" || !el.name) { continue }
    const key = `${el.form ? "f" : ""}${el.name}`
    const scope = groups.get(el.getRootNode()) || new Map()
    groups.set(el.getRootNode(), scope)
    const current = scope.get(key)
    if (!current || (el.checked && !current.checked)) { scope.set(key, el) }
  }
  return items.filter((el) => {
    if (el.type !== "radio" || !el.name) { return true }
    return groups.get(el.getRootNode()).get(`${el.form ? "f" : ""}${el.name}`) === el
  })
}

function deepContains(container, node) {
  while (node) {
    if (node === container) { return true }
    node = node.parentNode || node.host
  }
  return false
}

function getPositionStyle(anchor, dockPosition) {
  const isHorizontal = anchor === "left" || anchor === "right"
  if (isHorizontal) {
    switch (dockPosition) {
      case "start": return {top: `${TAB_LENGTH}px`}
      case "end": return {bottom: `${TAB_LENGTH}px`}
      default: return {top: "50%", transform: "translateY(-50%)"}
    }
  } else {
    switch (dockPosition) {
      case "start": return {left: `${TAB_LENGTH}px`}
      case "end": return {right: `${TAB_LENGTH}px`}
      default: return {left: "50%", transform: "translateX(-50%)"}
    }
  }
}

function DockedTab({anchor, open, dockPosition, attached, inline, onClick, icon: customIcon}) {
  const isHorizontal = anchor === "left" || anchor === "right"
  const icon = customIcon || anchorToChevron[anchor][open ? "open" : "closed"]

  const positionStyles = (() => {
    if (inline) { return {} }
    if (attached) {
      const offsetSide = anchor === "left" ? "right" : anchor === "right" ? "left" : anchor === "top" ? "bottom" : "top"
      return {
        [offsetSide]: `-${TAB_SIZE + 1}px`,
        ...getPositionStyle(anchor, dockPosition),
      }
    }
    return {
      [anchor]: 0,
      ...getPositionStyle(anchor, dockPosition),
    }
  })()

  const tabStyle = {
    position: inline ? "relative" : "absolute",
    ...positionStyles,
    width: isHorizontal ? `${TAB_SIZE}px` : `${TAB_LENGTH}px`,
    height: isHorizontal ? `${TAB_LENGTH}px` : `${TAB_SIZE}px`,
    ...(inline && isHorizontal ? {height: "100%"} : {}),
    ...(inline && !isHorizontal ? {width: "100%"} : {}),
    minWidth: 0,
    minHeight: 0,
    padding: 0,
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    cursor: "pointer",
    zIndex: 1,
    borderRadius: (() => {
      switch (anchor) {
        case "left": return "0 4px 4px 0"
        case "right": return "4px 0 0 4px"
        case "top": return "0 0 4px 4px"
        case "bottom": return "4px 4px 0 0"
      }
    })(),
  }

  return (
    <Paper
      elevation={2}
      sx={tabStyle}
      onClick={onClick}
      role="button"
      aria-label={open ? "Close drawer" : "Open drawer"}
    >
      {render_icon(icon, null, null, "1.2rem")}
    </Paper>
  )
}

export function render({model, view}) {
  const [anchor] = model.useState("anchor")
  const [dockIcon] = model.useState("dock_icon")
  const [dockPosition] = model.useState("dock_position")
  const [inline] = model.useState("inline")
  const [open, setOpen] = model.useState("open")
  const [size] = model.useState("size")
  const [sx] = model.useState("sx")
  const [variant] = model.useState("variant")
  const objects = model.get_child("objects")

  const isDocked = variant === "docked"
  const isHorizontal = anchor === "left" || anchor === "right"
  const scoped = inline && variant === "temporary"
  const [wrapper, setWrapper] = React.useState(null)

  let dims
  if (!["top", "bottom"].includes(anchor)) {
    dims = {width: `${size}px`}
    if (!inline && !["temporary", "docked"].includes(variant)) {
      view.el.style.width = `${open ? size : 0}px`
    }
  } else {
    dims = {height: `${size}px`}
    if (!inline && !["temporary", "docked"].includes(variant)) {
      view.el.style.height = `${open ? size : 0}px`
    }
  }

  React.useEffect(() => {
    const handler = () => {
      objects.map((object, index) => {
        apply_flex(view.get_child_view(child_model(model.objects, object, index)), "column")
      })
    }
    model.on("lifecycle:update_layout", handler)
    // Children mounting clear parent_style before this passive effect registers
    handler()
    return () => model.off("lifecycle:update_layout", handler)
  }, [])

  // Tell Python once the drawer has finished opening or closing.
  const mounted = React.useRef(false)
  React.useEffect(() => {
    if (!mounted.current) {
      mounted.current = true
      return
    }
    const timer = setTimeout(() => {
      model.send_msg({type: "transition", open})
    }, TRANSITION_MS)
    return () => clearTimeout(timer)
  }, [open])

  React.useLayoutEffect(() => {
    if (!scoped) { return }
    Object.assign(view.el.style, SCOPED_HOST_STYLE)
    return () => {
      for (const prop of Object.keys(SCOPED_HOST_STYLE)) {
        view.el.style[prop] = ""
      }
    }
  }, [scoped])

  // MUI records the element to restore focus to from the focus event, whose
  // relatedTarget is retargeted to a shadow host that can't take focus, so the
  // scoped drawer restores focus itself. Layout effects run before the focus
  // trap moves focus into the drawer.
  const restoreFocus = React.useRef(null)
  React.useLayoutEffect(() => {
    if (!scoped) { return }
    if (open) {
      restoreFocus.current = deepActiveElement()
      return
    }
    const node = restoreFocus.current
    restoreFocus.current = null
    const active = deepActiveElement()
    if (node?.isConnected && (active == null || active === document.body || deepContains(wrapper, active))) {
      node.focus()
    }
  }, [scoped, open, wrapper])

  // Update view.el dimensions so Panel's layout system tracks our size when inline.
  React.useEffect(() => {
    if (!inline || scoped) { return }
    const apply = () => {
      // A zero flex-basis left over from the forced zero size would override the width.
      view.el.style.flex = "0 0 auto"
      if (isDocked) {
        if (isHorizontal) {
          view.el.style.width = open ? `${size + TAB_SIZE}px` : "0px"
          view.el.style.height = "100%"
          view.el.style.overflow = "visible"
        } else {
          view.el.style.height = open ? `${size + TAB_SIZE}px` : "0px"
          view.el.style.width = "100%"
          view.el.style.overflow = "visible"
        }
      } else {
        if (isHorizontal) {
          view.el.style.width = `${open ? size : 0}px`
          view.el.style.height = "100%"
        } else {
          view.el.style.height = `${open ? size : 0}px`
          view.el.style.width = "100%"
        }
      }
    }
    // Panel resets the host's size when sizing_mode, width or height change.
    apply()
    model.on("lifecycle:update_layout", apply)
    return () => model.off("lifecycle:update_layout", apply)
  }, [inline, scoped, isDocked, open, size, isHorizontal])

  if (isDocked) {
    if (inline) {
      // Inline docked: container collapses to 0 when closed; the tab is absolutely
      // positioned so it overlays adjacent content rather than pushing it.
      const containerStyle = {
        position: "relative",
        [isHorizontal ? "width" : "height"]: open ? `${size + TAB_SIZE}px` : "0px",
        [isHorizontal ? "height" : "width"]: "100%",
        transition: "width 225ms cubic-bezier(0, 0, 0.2, 1), height 225ms cubic-bezier(0, 0, 0.2, 1)",
        overflow: "visible",
        pointerEvents: "none",
        flexShrink: 0,
      }

      const innerStyle = {
        position: "relative",
        width: "100%",
        height: "100%",
        pointerEvents: "auto",
      }

      const closedTabStyle = (() => {
        const offsetSide = anchor === "left" ? "right" : anchor === "right" ? "left" : anchor === "top" ? "bottom" : "top"
        return {
          position: "absolute",
          [offsetSide]: `-${TAB_SIZE}px`,
          ...getPositionStyle(anchor, dockPosition),
          width: isHorizontal ? `${TAB_SIZE}px` : `${TAB_LENGTH}px`,
          height: isHorizontal ? `${TAB_LENGTH}px` : `${TAB_SIZE}px`,
          pointerEvents: "auto",
          zIndex: 1200,
        }
      })()

      return (
        <div style={containerStyle}>
          <div style={innerStyle}>
            <Drawer
              anchor={anchor}
              open={open}
              onClose={() => setOpen(false)}
              slotProps={{paper: {sx: [dims, {overflow: "visible"}, sx || {}]}}}
              variant="persistent"
              sx={{"& .MuiDrawer-root": {position: "absolute"}, "& .MuiPaper-root": {position: "absolute"}}}
            >
              {objects.map((object, index) => {
                apply_flex(view.get_child_view(child_model(model.objects, object, index)), "column")
                return object
              })}
              <DockedTab anchor={anchor} open={open} dockPosition={dockPosition} attached onClick={() => setOpen(false)} />
            </Drawer>
            {!open && (
              <div style={closedTabStyle}>
                <DockedTab anchor={anchor} open={false} dockPosition={dockPosition} inline attached={false} onClick={() => setOpen(true)} />
              </div>
            )}
          </div>
        </div>
      )
    }

    // Fixed docked: tab strip fixed to the page edge.
    const containerStyle = {
      position: "fixed",
      top: 0,
      [anchor]: 0,
      [isHorizontal ? "width" : "height"]: open ? `${size + TAB_SIZE}px` : `${TAB_SIZE}px`,
      [isHorizontal ? "height" : "width"]: "100%",
      zIndex: 1200,
      pointerEvents: "none",
    }

    const innerStyle = {
      position: "relative",
      [isHorizontal ? "width" : "height"]: "100%",
      [isHorizontal ? "height" : "width"]: "100%",
      pointerEvents: "auto",
    }

    return (
      <div style={containerStyle}>
        <div style={innerStyle}>
          <Drawer
            anchor={anchor}
            open={open}
            onClose={() => setOpen(false)}
            slotProps={{paper: {sx: [dims, {overflow: "visible"}, sx || {}]}}}
            variant="persistent"
          >
            {objects.map((object, index) => {
              apply_flex(view.get_child_view(child_model(model.objects, object, index)), "column")
              return object
            })}
            <DockedTab anchor={anchor} open={open} dockPosition={dockPosition} attached onClick={() => setOpen(false)} icon={dockIcon} />
          </Drawer>
          {!open && (
            <DockedTab anchor={anchor} open={false} dockPosition={dockPosition} attached={false} onClick={() => setOpen(true)} icon={dockIcon} />
          )}
        </div>
      </div>
    )
  }

  // For temporary / persistent / permanent: use MUI Drawer directly.
  // When inline, persistent and permanent drawers render inside the parent's flow
  // (position: relative container) so siblings are pushed rather than overlaid.
  const slotProps = {paper: {sx: [dims, sx || {}]}}
  if (scoped) {
    // The modal is mounted into the wrapper rather than the page, so it must not
    // lock the page's scroll or keep focus from the rest of the page (a second
    // scoped drawer, say). Escape is handled here instead of by MUI, which only
    // lets the most recently opened modal close, so it closes the drawer that
    // has focus. Popups opened from the drawer handle their own Escape first.
    // Without enforced focus MUI no longer loops Tab, so Tab is wrapped inside the
    // paper here to keep keyboard focus off the content behind the backdrop.
    const trapTab = (event) => {
      const paper = wrapper?.querySelector(".MuiDrawer-paper")
      if (!paper) { return }
      const items = tabStops(deepFocusable(paper))
      const active = deepActiveElement()
      const first = items[0]
      const last = items[items.length - 1]
      let target = null
      if (!items.length) {
        target = paper
      } else if (event.shiftKey && (active === paper || active === first)) {
        target = last
      } else if (!event.shiftKey && (active === paper || active === last)) {
        target = first
      } else if (!deepContains(paper, active)) {
        target = event.shiftKey ? last : first
      }
      if (target) {
        event.preventDefault()
        target.focus()
      }
    }
    const onKeyDown = (event) => {
      if (event.key === "Tab") {
        trapTab(event)
      } else if (event.key === "Escape" && !event.defaultPrevented && event.which !== 229) {
        event.stopPropagation()
        setOpen(false)
      }
    }
    return (
      <div ref={setWrapper} style={SCOPED_WRAPPER_STYLE}>
        <Drawer
          anchor={anchor}
          open={open && wrapper != null}
          onClose={() => setOpen(false)}
          slotProps={slotProps}
          variant="temporary"
          ModalProps={{
            container: wrapper,
            disableEnforceFocus: true,
            disableEscapeKeyDown: true,
            disableRestoreFocus: true,
            disableScrollLock: true,
            onKeyDown,
          }}
          sx={SCOPED_DRAWER_SX}
        >
          {objects.map((object, index) => {
            apply_flex(view.get_child_view(child_model(model.objects, object, index)), "column")
            return object
          })}
        </Drawer>
      </div>
    )
  }

  if (inline) {
    return (
      <div style={{position: "relative", overflow: "hidden", [isHorizontal ? "height" : "width"]: "100%"}}>
        <Drawer
          anchor={anchor}
          open={open}
          onClose={() => setOpen(false)}
          slotProps={slotProps}
          variant={variant}
          sx={{"& .MuiDrawer-root": {position: "absolute"}, "& .MuiPaper-root": {position: "absolute"}}}
        >
          {objects.map((object, index) => {
            apply_flex(view.get_child_view(child_model(model.objects, object, index)), "column")
            return object
          })}
        </Drawer>
      </div>
    )
  }

  return (
    <Drawer anchor={anchor} open={open} onClose={() => setOpen(false)} slotProps={slotProps} variant={variant}>
      {objects.map((object, index) => {
        apply_flex(view.get_child_view(child_model(model.objects, object, index)), "column")
        return object
      })}
    </Drawer>
  )
}
