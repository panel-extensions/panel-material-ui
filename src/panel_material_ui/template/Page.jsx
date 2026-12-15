import AppBar from "@mui/material/AppBar";
import Box from "@mui/material/Box";
import Divider from "@mui/material/Divider";
import Drawer from "@mui/material/Drawer";
import Toolbar from "@mui/material/Toolbar";
import Typography from "@mui/material/Typography";
import IconButton from "@mui/material/IconButton";
import LinearProgress from "@mui/material/LinearProgress";
import MenuIcon from "@mui/icons-material/Menu";
import MenuOpenIcon from "@mui/icons-material/MenuOpen";
import DarkMode from "@mui/icons-material/DarkMode";
import LightMode from "@mui/icons-material/LightMode";
import TocIcon from "@mui/icons-material/Toc";
import KeyboardDoubleArrowLeftIcon from "@mui/icons-material/KeyboardDoubleArrowLeft";
import KeyboardDoubleArrowRightIcon from "@mui/icons-material/KeyboardDoubleArrowRight";
import Tooltip from "@mui/material/Tooltip";
import useMediaQuery from "@mui/material/useMediaQuery";
import {styled, useTheme} from "@mui/material/styles";
import {apply_flex, dark_mode, overlay_container, setup_global_styles, render_icon_text} from "./utils"

const PAGE_ROOT_SX = {display: "flex", width: "100vw", height: "100vh", overflow: "hidden"}
// Inline pages size to their host (or content) and become the containing block
// for the header and temporary drawers, which otherwise escape to the viewport.
const PAGE_INLINE_ROOT_SX = {display: "flex", position: "relative", width: "100%", height: "100%", overflow: "hidden"}
const PAGE_APPBAR_SX = {zIndex: (theme) => theme.zIndex.drawer + 1}
const PAGE_APPBAR_PAPER_SX = {
  bgcolor: "background.paper",
  backgroundImage: "none",
  color: "text.primary",
  boxShadow: "none",
  borderBottom: 1,
  borderColor: "divider",
}
const INLINE_MODAL_SX = {position: "absolute"}
const PAGE_RAIL_CONTENT_SX = {flexGrow: 1, display: "flex", flexDirection: "column", minHeight: 0, overflowY: "auto"}
// Stacked above the sidebar the rail keeps its content height, so rail
// components that stretch in height neither collapse nor push the sidebar to
// the bottom of the drawer.
const PAGE_DRAWER_RAIL_SX = {
  flexShrink: 0,
  display: "flex",
  flexDirection: "column",
  "& > .child-wrapper > *": {flex: "0 0 auto", height: "auto"},
}

// A null href means there is nowhere sensible to link (see Page._get_model),
// while "" is a valid link to the current app.
function SiteLink({href, style, children}) {
  return href == null ? <Box sx={style}>{children}</Box> : <a href={href} style={style}>{children}</a>
}

// A Page only owns the viewport when it is a document root mounted directly in
// <body> (panel serve, save). In notebook outputs or nested inside other
// layouts, fixed positioning would attach it to the notebook or tab instead.
function is_fullscreen(view) {
  if (view.parent != null) { return false }
  const container = view.el.parentNode
  return container == null || container.parentNode === document.body
}

const DEFAULT_DOCUMENT_TITLES = new Set(["", "Panel App", "Panel Application", "Bokeh Application"])

function update_head_icon(rel, href) {
  const links = document.head.querySelectorAll(`link[rel="${rel}"]`)
  if (!href) {
    links.forEach((link) => link.remove())
    return
  }
  const fresh = document.createElement("link")
  fresh.rel = rel
  fresh.href = href
  if (links.length === 0) {
    document.head.appendChild(fresh)
    return
  }
  // Browsers only notice a new icon when its link node changes, not its href alone.
  links[0].replaceWith(fresh)
  for (let i = 1; i < links.length; i++) {
    links[i].remove()
  }
}
const PAGE_BUSY_TOOLBAR_SX = {m: "4px"}
const MAIN_REGION_SX = {
  display: "grid",
  position: "relative",
  height: "100%",
  gridTemplateColumns: "auto minmax(0, 1fr)",
  gridTemplateRows: "auto minmax(0, 1fr)",
  // Panes can set their own visibility inside a shadow root. Opacity hides the entire subtree.
  "& > [inert]": {visibility: "hidden", opacity: 0},
}
const PAGE_HEADER_ICON_SX = {
  mr: 2,
  animation: "var(--pmui-header-menu-animation, none)",
  "@keyframes pulse": {
    "0%": {transform: "scale(1)"},
    "50%": {transform: "scale(1.25)"},
    "100%": {transform: "scale(1)"}
  }
}
const PAGE_RAIL_COLLAPSE_SX = {display: "flex", justifyContent: "center", flexShrink: 0, py: 1}
const RAIL_SHORTCUT = typeof navigator !== "undefined" && /Mac|iPhone|iPad/.test(navigator.platform || navigator.userAgent) ? "\u2318\\" : "Ctrl+\\"
const PAGE_DRAWER_RESIZE_HANDLE_SX = {
  position: "absolute",
  top: 0,
  right: 0,
  width: "4px",
  height: "100%",
  cursor: "col-resize",
  backgroundColor: "transparent",
  zIndex: 1000,
  "&:hover": {
    borderRightWidth: "2px",
  },
  "&:before": {
    content: '""',
    position: "absolute",
    top: 0,
    right: "-3px",
    width: "6px",
    height: "100%",
    backgroundColor: "transparent"
  }
}

// Normalize a width value into an MUI sx `maxWidth`.
// Accepts a number (interpreted as pixels), a CSS length string
// (e.g. "70ch", "60rem", "90%"), or a breakpoint dict
// (e.g. {xs: "100%", md: 720, lg: 960}) which maps to a responsive sx object
// where each value applies at that breakpoint and up. Returns undefined when unset.
const to_css_width = (v) => (typeof v === "number" ? `${v}px` : v)
const to_max_width = (v) => {
  if (v == null) { return undefined }
  if (typeof v === "object") {
    return Object.fromEntries(
      Object.entries(v).map(([bp, w]) => [bp, to_css_width(w)])
    )
  }
  return to_css_width(v)
}

const Main = styled("main", {shouldForwardProp: (prop) => !["open", "variant", "sidebar_width", "contextbar_open", "context_variant", "contextbar_width"].includes(prop)})(
  ({sidebar_width, contextbar_width, theme, open, variant, contextbar_open, context_variant}) => {
    return ({
      backgroundColor: theme.palette.background.paper,
      flexGrow: 1,
      marginLeft: variant === "persistent" ? `-${sidebar_width}px` : "0px",
      marginRight: context_variant === "persistent" ? `-${contextbar_width}px` : "0px",
      padding: "0px",
      maxWidth: "100%",
      p: 3,
      transition: theme.transitions.create("margin", {
        easing: theme.transitions.easing.sharp,
        duration: theme.transitions.duration.leavingScreen,
      }),
      height: "auto",
      overflow: "hidden",
      width: {sm: `calc(100% - ${sidebar_width}px)`},
      variants: [
        {
          props: ({open, variant}) => open && variant === "persistent",
          style: {
            transition: theme.transitions.create("margin", {
              easing: theme.transitions.easing.easeOut,
              duration: theme.transitions.duration.enteringScreen,
            }),
            marginLeft: 0,
          },
        },
        {
          props: ({contextbar_open, context_variant}) => contextbar_open && context_variant === "persistent",
          style: {
            transition: theme.transitions.create("margin", {
              easing: theme.transitions.easing.easeOut,
              duration: theme.transitions.duration.enteringScreen,
            }),
            marginRight: 0,
          },
        },
      ],
    })
  }
)

function applyPendingFlex(child) {
  apply_flex(child, "column")
  if (child && child.box_sizing().width_policy !== "max") {
    child.parent_style.append(":host", {align_self: "center"})
  }
}

function PendingContent({header, scope, delay, slowDelay, children}) {
  const overlay = React.useRef(null)
  const [waiting, setWaiting] = React.useState(false)
  const [slow, setSlow] = React.useState(false)
  const reduced = useMediaQuery("(prefers-reduced-motion: reduce)", {noSsr: true})

  // The spacer toolbar need not match the app bar's border, progress bar or custom height.
  React.useLayoutEffect(() => {
    const resize = new ResizeObserver(([entry]) => {
      overlay.current.style.top = `${entry.borderBoxSize[0].blockSize}px`
    })
    resize.observe(header.current, {box: "border-box"})
    return () => resize.disconnect()
  }, [header])

  React.useEffect(() => {
    const spinner = setTimeout(() => setWaiting(true), delay)
    const message = setTimeout(() => setSlow(true), slowDelay)
    return () => {
      clearTimeout(spinner)
      clearTimeout(message)
    }
  }, [delay, slowDelay])

  return (
    <Box ref={overlay} className="main-pending" sx={{
      position: "absolute", inset: 0, gridColumn: scope === "main" ? "2 / -1" : "1 / -1",
      display: "flex", flexDirection: "column", color: "text.secondary",
    }}>
      <LinearProgress aria-label="Loading content" sx={{
        flexShrink: 0,
        "@media (prefers-reduced-motion: reduce)": {
          "& .MuiLinearProgress-bar": {animation: "none", left: 0, right: 0},
        },
      }} />
      <Box sx={{display: "flex", flex: 1, overflow: "auto"}}>
        <Box sx={{display: "flex", flexDirection: "column", alignItems: "center", width: "100%", m: "auto", gap: 2}}>
          {waiting && <CircularProgress aria-hidden="true" size={32} variant={reduced ? "determinate" : "indeterminate"} value={75} />}
          {slow && children.length ? children : (
            <Typography role="status" variant="body2">{waiting && "Loading…"}</Typography>
          )}
        </Box>
      </Box>
    </Box>
  )
}

export function render({model, view}) {
  const theme = useTheme()
  const [apple_touch_icon] = model.useState("apple_touch_icon")
  const [busy] = model.useState("busy")
  const [busy_indicator] = model.useState("busy_indicator")
  const [contextbar_open, contextOpen] = model.useState("contextbar_open")
  const [contextbar_resizable] = model.useState("contextbar_resizable")
  const [contextbar_variant] = model.useState("contextbar_variant")
  const [contextbar_width, setContextbarWidth] = model.useState("contextbar_width")
  const [favicon] = model.useState("favicon")
  const [main_width] = model.useState("main_width")
  const [header_color] = model.useState("header_color")
  const [header_width] = model.useState("header_width")
  const [dark_theme, setDarkTheme] = model.useState("dark_theme")
  const [leave_confirmation] = model.useState("leave_confirmation")
  const [logo] = model.useState("logo")
  const [pending, setPending] = React.useState(model.pending)
  const [pendingDelay] = model.useState("pending_delay")
  const [slowDelay] = model.useState("pending_slow_delay")
  const appBar = React.useRef(null)
  const [open, setOpen] = model.useState("sidebar_open")
  const [rail_open, setRailOpen] = model.useState("rail_open")
  const [rail_collapse_button] = model.useState("rail_collapse_button")
  const [rail_width] = model.useState("rail_width")
  const [sidebar_resizable] = model.useState("sidebar_resizable")
  const [sidebar_width, setSidebarWidth] = model.useState("sidebar_width")
  const [theme_toggle] = model.useState("theme_toggle")

  // Draggable sidebar state
  const [isDragging, setIsDragging] = React.useState(false)
  const [dragStartX, setDragStartX] = React.useState(0)
  const [dragStartWidth, setDragStartWidth] = React.useState(0)

  // Draggable contextbar state
  const [isContextDragging, setIsContextDragging] = React.useState(false)
  const [contextDragStartX, setContextDragStartX] = React.useState(0)
  const [contextDragStartWidth, setContextDragStartWidth] = React.useState(0)
  const [site] = model.useState("site")
  const [site_url] = model.useState("site_url")
  const site_href = site_url || null
  // Without a linkable site_url (e.g. embedded) there is no app URL either.
  const title_href = site ? (site_href == null ? null : "") : site_href
  const [title] = model.useState("title")
  const [variant] = model.useState("sidebar_variant")
  const [sx] = model.useState("sx")
  const sidebar = model.get_child("sidebar")
  const rail = model.get_child("rail")
  const contextbar = model.get_child("contextbar")
  const header = model.get_child("header")
  const main = model.get_child("main")
  const mainSidebar = model.get_child("main_sidebar")
  const pendingSlow = model.get_child("pending_slow")
  // noSsr resolves each query on the first render so breakpoint and mobile
  // layout see the real width rather than the server-side default of false.
  const isXl = useMediaQuery(theme.breakpoints.up("xl"), {noSsr: true})
  const isLg = useMediaQuery(theme.breakpoints.up("lg"), {noSsr: true})
  const isMd = useMediaQuery(theme.breakpoints.up("md"), {noSsr: true})
  const isSm = useMediaQuery(theme.breakpoints.up("sm"), {noSsr: true})
  const isMobile = useMediaQuery(theme.breakpoints.down("sm"), {noSsr: true})
  const current_breakpoint = isXl ? "xl" : isLg ? "lg" : isMd ? "md" : isSm ? "sm" : "xs"

  React.useEffect(() => {
    if (model.breakpoint !== current_breakpoint) {
      model.breakpoint = current_breakpoint
    }
  }, [current_breakpoint])

  // A callback ref, since refs are attached parent-last, so a ref object is
  // still unset when a child drawer's portal resolves its container and the
  // portal falls back to <body>, outside the shadow root and its styles.
  const [root, setRoot] = React.useState(null)
  const [fullscreen, setFullscreen] = React.useState(() => is_fullscreen(view))
  const [mounted, setMounted] = React.useState(false)
  React.useLayoutEffect(() => {
    setFullscreen(is_fullscreen(view))
    setMounted(true)
  }, [])

  // A browser override lasts until the router cancels it or Python changes pending.
  React.useEffect(() => {
    if (!root) { return }
    const syncPending = () => setPending(model.pending)
    const onPending = (event) => {
      if (![null, "main", "section"].includes(event.detail)) { return }
      event.stopPropagation()
      setPending(event.detail ?? model.pending)
    }
    syncPending()
    model.on("pending", syncPending)
    root.addEventListener("pmui-pending", onPending)
    return () => {
      model.off("pending", syncPending)
      root.removeEventListener("pmui-pending", onPending)
    }
  }, [root, model])

  const prevTitle = React.useRef(title)
  React.useEffect(() => {
    if (!fullscreen) { return }
    const changed = prevTitle.current !== title
    prevTitle.current = title
    if (title && (changed || DEFAULT_DOCUMENT_TITLES.has(document.title))) {
      document.title = title
    }
  }, [fullscreen, title])

  const prevFavicon = React.useRef(favicon)
  React.useEffect(() => {
    if (!fullscreen || prevFavicon.current === favicon) { return }
    prevFavicon.current = favicon
    update_head_icon("icon", favicon)
  }, [fullscreen, favicon])

  const prevAppleTouchIcon = React.useRef(apple_touch_icon)
  React.useEffect(() => {
    if (!fullscreen || prevAppleTouchIcon.current === apple_touch_icon) { return }
    prevAppleTouchIcon.current = apple_touch_icon
    update_head_icon("apple-touch-icon", apple_touch_icon)
  }, [fullscreen, apple_touch_icon])

  React.useEffect(() => {
    if (!fullscreen || !leave_confirmation) { return }
    const onBeforeUnload = (event) => {
      event.preventDefault()
      event.returnValue = ""
    }
    window.addEventListener("beforeunload", onBeforeUnload)
    return () => window.removeEventListener("beforeunload", onBeforeUnload)
  }, [fullscreen, leave_confirmation])
  // Temporary drawers are mounted inside the root, so the page's sx styles
  // them too. An inline page is part of a larger document (notebook, docs), so
  // its temporary drawers must not pull focus or keep it from the rest of it.
  const modalProps = React.useMemo(() => (
    fullscreen ? {container: overlay_container(root)} : {container: root, disableAutoFocus: true, disableEnforceFocus: true}
  ), [fullscreen, root])
  const portal_ready = mounted && root != null
  const backdropProps = fullscreen ? undefined : {sx: INLINE_MODAL_SX}

  // Below the sm breakpoint the rail moves into the sidebar drawer.
  const rail_docked = rail.length > 0 && !isMobile
  const rail_in_drawer = rail.length > 0 && isMobile
  const has_drawer = sidebar.length > 0 || rail_in_drawer
  const drawer_variant = variant === "auto" ? (isMobile ? "temporary": "persistent") : variant
  const context_drawer_variant = contextbar_variant === "auto" ? (isMobile ? "temporary" : "persistent") : contextbar_variant

  // On a phone the auto sidebar is a temporary drawer that would cover the
  // page, so it starts closed like MUI's responsive drawer.
  React.useLayoutEffect(() => {
    if (variant === "auto" && isMobile && open) {
      setOpen(false)
    }
  }, [])

  const rail_id = `pmui-rail-${view.model.id}`
  const collapseRef = React.useRef(null)
  const expandRef = React.useRef(null)
  const railRef = React.useRef(null)
  const refocus = React.useRef(false)
  const toggleRail = (from_button) => {
    const active = railRef.current?.getRootNode().activeElement
    const focus_lost = rail_open ? railRef.current?.contains(active) : active != null && active === expandRef.current
    refocus.current = from_button || Boolean(focus_lost)
    setRailOpen(!rail_open)
  }
  // Hiding the focused button (or the rail around the focus) would drop focus
  // to the body, so it moves to the button that takes its place.
  React.useEffect(() => {
    if (!refocus.current) { return }
    refocus.current = false
    const target = rail_open ? collapseRef.current : expandRef.current
    target?.focus({preventScroll: true})
  }, [rail_open])
  // A served Page is the app, so the shortcut works from anywhere; an inline
  // Page shares the document with other outputs and only reacts while it has
  // focus.
  React.useEffect(() => {
    const target = fullscreen ? document : root
    if (!rail_docked || target == null) { return }
    const onKeyDown = (e) => {
      if (e.defaultPrevented || e.repeat || !(e.ctrlKey || e.metaKey) || e.altKey || e.shiftKey) { return }
      if (e.key === "\\" || e.code === "Backslash") {
        e.preventDefault()
        toggleRail(false)
      }
    }
    target.addEventListener("keydown", onKeyDown)
    return () => target.removeEventListener("keydown", onKeyDown)
  }, [rail_docked, rail_open, fullscreen, root])

  const toolbarSx = busy_indicator === "linear" ? PAGE_BUSY_TOOLBAR_SX : undefined
  const pageRootSx = React.useMemo(() => {
    const root = fullscreen ? PAGE_ROOT_SX : PAGE_INLINE_ROOT_SX
    return sx ? [root, sx] : root
  }, [fullscreen, sx])
  // Inline pages may have an auto height, so drawers stretch via flex instead of
  // a height that would resolve against the viewport or an indefinite parent.
  const drawerHeight = fullscreen ? "100vh" : undefined
  const drawerSx = React.useMemo(() => ({
    display: "flex",
    flexDirection: "column",
    flexShrink: 0,
    height: drawerHeight,
    ...(!fullscreen && drawer_variant === "temporary" && INLINE_MODAL_SX),
    "& .MuiDrawer-paper": {
      width: sidebar_width,
      height: drawerHeight,
      boxSizing: "border-box",
      position: drawer_variant === "temporary" && !fullscreen ? "absolute" : "relative",
      overflowX: "hidden",
    },
  }), [sidebar_width, fullscreen, drawer_variant])
  // A hidden rail stays mounted, so its components keep their state, and
  // shrinks to nothing the way a persistent sidebar slides away. Visibility
  // flips once it has shrunk, so its buttons can't be tabbed to meanwhile.
  // Clipping rather than hiding the overflow keeps it from being a scroll
  // container, which the browser would scroll sideways while it shrinks to keep
  // the focused item in view, leaving the reopened rail offset.
  const railSx = React.useMemo(() => {
    const easing = rail_open ? theme.transitions.easing.easeOut : theme.transitions.easing.sharp
    const duration = rail_open ? theme.transitions.duration.enteringScreen : theme.transitions.duration.leavingScreen
    return {
      display: "flex",
      flexDirection: "column",
      flexShrink: 0,
      width: rail_open ? rail_width : 0,
      height: drawerHeight,
      boxSizing: "border-box",
      bgcolor: "background.paper",
      borderRight: rail_open ? 1 : 0,
      borderColor: "divider",
      overflowX: "clip",
      visibility: rail_open ? "visible" : "hidden",
      transition: [
        theme.transitions.create("width", {easing, duration}),
        `visibility 0ms linear ${rail_open ? 0 : duration}ms`,
      ].join(", "),
      "& > *": {minWidth: rail_width},
    }
  }, [rail_open, rail_width, drawerHeight, theme])
  const contextDrawerSx = React.useMemo(() => {
    const temporary = context_drawer_variant === "temporary"
    return {
      display: "flex",
      flexDirection: "column",
      flexShrink: 0,
      height: drawerHeight,
      ...(!temporary && {width: contextbar_width}),
      ...(!fullscreen && temporary && INLINE_MODAL_SX),
      zIndex: (theme) => theme.zIndex.drawer + 2,
      "& .MuiDrawer-paper": {
        width: contextbar_width,
        height: drawerHeight,
        boxSizing: "border-box",
        ...(!temporary ? {position: "relative"} : !fullscreen && INLINE_MODAL_SX),
        overflowX: "hidden",
      },
    }
  }, [contextbar_width, context_drawer_variant, fullscreen])

  const logoContent = React.useMemo(() => {
    if (!logo) { return null }
    if (typeof logo === "string") { return logo }

    let resolved = logo
    if (isXl && resolved.xl) {
      resolved = resolved.xl
    } else if (isLg && resolved.lg) {
      resolved = resolved.lg
    } else if (isMd && resolved.md) {
      resolved = resolved.md
    } else if (isSm && resolved.sm) {
      resolved = resolved.sm
    } else if (resolved.xs) {
      resolved = resolved.xs
    }

    if (dark_theme && resolved.dark) { return resolved.dark }
    if (!dark_theme && resolved.light) { return resolved.light }
    if (typeof resolved === "string") { return resolved }

    return logo.default || Object.values(logo)[0];
  }, [logo, theme.breakpoints, isXl, isLg, isMd, isSm, dark_theme])

  React.useEffect(() => {
    const handler = () => {
      sidebar.map((object, index) => {
        apply_flex(view.get_child_view(model.sidebar[index]), "column")
      })
      rail.map((object, index) => {
        apply_flex(view.get_child_view(model.rail[index]), "column")
      })
      contextbar.map((object, index) => {
        apply_flex(view.get_child_view(model.contextbar[index]), "column")
      })
      header.map((object, index) => {
        apply_flex(view.get_child_view(model.header[index]), "row")
      })
      mainSidebar.map((object, index) => {
        apply_flex(view.get_child_view(model.main_sidebar[index]), "column")
      })
      main.map((object, index) => {
        apply_flex(view.get_child_view(model.main[index]), "column")
      })
      pendingSlow.map((object, index) => {
        applyPendingFlex(view.get_child_view(model.pending_slow[index]))
      })
    }
    model.on("lifecycle:update_layout", handler)
    // Children mounting clear parent_style before this passive effect registers
    handler()
    return () => model.off?.("lifecycle:update_layout", handler)
  }, [])

  // Set up debouncing of busy indicator
  const [idle, setIdle] = React.useState(true);
  const timerRef = React.useRef(undefined)
  React.useEffect(() => {
    if (busy && !pending) {
      timerRef.current = setTimeout(() => {
        setIdle(false)
      }, 1000)
    } else {
      setIdle(true)
      clearTimeout(timerRef.current)
    }
  }, [busy, pending])
  React.useEffect(() => () => clearTimeout(timerRef.current), [])

  const toggleTheme = () => {
    dark_mode.switched = true
    setDarkTheme(!dark_theme)
  }

  setup_global_styles(view, theme, view.model.data._custom_theme, !fullscreen)
  React.useEffect(() => dark_mode.set_value(dark_theme), [dark_theme])

  const [highlight, setHighlight] = React.useState(false)

  const triggerHighlight = () => {
    setHighlight(true)
    setTimeout(() => setHighlight(false), 300)
  }

  const handleDragEnd = React.useCallback(() => {
    setIsDragging(false)
    setDragStartX(null)
    setDragStartWidth(null)
    document.body.style.cursor = ""
  }, [])

  // Drag handlers for sidebar resizing
  const handleDragStart = React.useCallback((e) => {
    const clientX = e.type.startsWith("touch") ? e.touches[0].clientX : e.clientX
    setIsDragging(true)
    setDragStartX(clientX)
    setDragStartWidth(sidebar_width)
    e.preventDefault()
  }, [sidebar_width])

  const handleDragMove = React.useCallback((e) => {
    if (!isDragging) { return }

    const clientX = e.type.startsWith("touch") ? e.touches[0].clientX : e.clientX
    const deltaX = clientX - dragStartX
    const newWidth = dragStartWidth + deltaX

    // If width gets close to 0, collapse the sidebar completely
    if (newWidth < 50) {
      setOpen(false)
      triggerHighlight()
      handleDragEnd()
    } else {
      // Update width immediately for responsive feedback
      setSidebarWidth(Math.round(newWidth))
    }
    e.preventDefault()
  }, [isDragging, dragStartX, dragStartWidth, setOpen, triggerHighlight, handleDragEnd])

  // Contextbar drag handlers
  const handleContextDragEnd = React.useCallback(() => {
    setIsContextDragging(false)
    setContextDragStartX(null)
    setContextDragStartWidth(null)
    document.body.style.cursor = ""
  }, [])

  const handleContextDragStart = React.useCallback((e) => {
    const clientX = e.type.startsWith("touch") ? e.touches[0].clientX : e.clientX
    setIsContextDragging(true)
    setContextDragStartX(clientX)
    setContextDragStartWidth(contextbar_width)
    e.preventDefault()
  }, [contextbar_width])

  const handleContextDragMove = React.useCallback((e) => {
    if (!isContextDragging) { return }

    const clientX = e.type.startsWith("touch") ? e.touches[0].clientX : e.clientX
    const deltaX = contextDragStartX - clientX
    const newWidth = contextDragStartWidth + deltaX

    if (newWidth < 50) {
      contextOpen(false)
      handleContextDragEnd()
    } else {
      setContextbarWidth(Math.round(newWidth))
    }
    e.preventDefault()
  }, [isContextDragging, contextDragStartX, contextDragStartWidth, contextOpen, handleContextDragEnd])

  // Add global mouse/touch event listeners when dragging contextbar
  React.useEffect(() => {
    if (isContextDragging) {
      const handleMouseMove = (e) => handleContextDragMove(e)
      const handleMouseUp = () => handleContextDragEnd()
      const handleTouchMove = (e) => handleContextDragMove(e)
      const handleTouchEnd = () => handleContextDragEnd()

      document.addEventListener("mousemove", handleMouseMove)
      document.addEventListener("mouseup", handleMouseUp)
      document.addEventListener("touchmove", handleTouchMove, {passive: false})
      document.addEventListener("touchend", handleTouchEnd)

      return () => {
        document.removeEventListener("mousemove", handleMouseMove)
        document.removeEventListener("mouseup", handleMouseUp)
        document.removeEventListener("touchmove", handleTouchMove)
        document.removeEventListener("touchend", handleTouchEnd)
      }
    }
  }, [isContextDragging, handleContextDragMove, handleContextDragEnd])

  // Add global mouse/touch event listeners when dragging
  React.useEffect(() => {
    if (isDragging) {
      const handleMouseMove = (e) => handleDragMove(e)
      const handleMouseUp = () => handleDragEnd()
      const handleTouchMove = (e) => handleDragMove(e)
      const handleTouchEnd = () => handleDragEnd()

      document.addEventListener("mousemove", handleMouseMove)
      document.addEventListener("mouseup", handleMouseUp)
      document.addEventListener("touchmove", handleTouchMove, {passive: false})
      document.addEventListener("touchend", handleTouchEnd)

      return () => {
        document.removeEventListener("mousemove", handleMouseMove)
        document.removeEventListener("mouseup", handleMouseUp)
        document.removeEventListener("touchmove", handleTouchMove)
        document.removeEventListener("touchend", handleTouchEnd)
      }
    }
  }, [isDragging, handleDragMove, handleDragEnd])

  const render_rail = () => rail.map((object, index) => {
    apply_flex(view.get_child_view(model.rail[index]), "column")
    return object
  })

  const drawer = has_drawer ? (
    <Drawer
      slotProps={{paper: {className: "sidebar"}, backdrop: backdropProps}}
      anchor="left"
      open={open && (drawer_variant !== "temporary" || portal_ready)}
      onClose={drawer_variant === "temporary" ? (() => setOpen(false)) : null}
      ModalProps={modalProps}
      sx={drawerSx}
      variant={drawer_variant}
    >
      <Toolbar sx={toolbarSx}>
        <Typography variant="h5">&nbsp;</Typography>
      </Toolbar>
      <Box sx={{flexGrow: 1, display: "flex", flexDirection: "column"}}>
        {rail_in_drawer && <Box sx={sidebar.length > 0 ? PAGE_DRAWER_RAIL_SX : PAGE_RAIL_CONTENT_SX}>{render_rail()}</Box>}
        {rail_in_drawer && sidebar.length > 0 && <Divider />}
        {sidebar.map((object, index) => {
          apply_flex(view.get_child_view(model.sidebar[index]), "column")
          return object
        })}
      </Box>
      {sidebar_resizable && (
        <Box
          onMouseDown={handleDragStart}
          onTouchStart={handleDragStart}
          sx={[PAGE_DRAWER_RESIZE_HANDLE_SX, {
            borderRight: `1px solid ${theme.palette.divider}`,
            "&:hover": {borderRightColor: theme.palette.divider, borderRightWidth: "2px"}
          }]}
          aria-label="Resize sidebar"
          title="Drag to resize sidebar"
        />
      )}
    </Drawer>
  ) : null

  const context_drawer = contextbar.length > 0 ? (
    <Drawer
      slotProps={{paper: {className: "contextbar"}, backdrop: backdropProps}}
      anchor="right"
      open={contextbar_open && (context_drawer_variant !== "temporary" || portal_ready)}
      onClose={context_drawer_variant === "temporary" ? (() => contextOpen(false)) : null}
      ModalProps={modalProps}
      sx={contextDrawerSx}
      variant={context_drawer_variant}
    >
      {context_drawer_variant !== "temporary" && (
        <Toolbar sx={toolbarSx}>
          <Typography variant="h5">&nbsp;</Typography>
        </Toolbar>
      )}
      {contextbar_resizable && (
        <Box
          onMouseDown={handleContextDragStart}
          onTouchStart={handleContextDragStart}
          sx={[PAGE_DRAWER_RESIZE_HANDLE_SX, {
            right: "auto",
            left: 0,
            borderLeft: `1px solid ${theme.palette.divider}`,
            borderRight: "none",
            "&:hover": {borderLeftColor: theme.palette.divider, borderLeftWidth: "2px"},
            "&:before": {right: "auto", left: "-3px"}
          }]}
          aria-label="Resize contextbar"
          title="Drag to resize contextbar"
        />
      )}
      {contextbar.map((object, index) => {
        apply_flex(view.get_child_view(model.contextbar[index]), "column")
        return object
      })}
    </Drawer>
  ) : null

  const color_scheme = dark_theme ? "dark" : "light"
  const main_stretch = model.main.length === 1 && (model.main[0].sizing_mode && (model.main[0].sizing_mode.includes("height") ||  model.main[0].sizing_mode.includes("both")))
  const primary_color = model.theme_config?.palette?.primary?.main ?? model.theme_config?.[color_scheme]?.palette?.primary?.main
  const paper_header = header_color === "paper"
  const header_sx = React.useMemo(() => {
    if (paper_header) { return PAGE_APPBAR_PAPER_SX }
    return primary_color == null ? {backgroundColor: "#0072b5", color: "#ffffff"} : {}
  }, [primary_color, paper_header])
  const header_text_color = paper_header ? "text.primary" : "white"
  const appBarSx = React.useMemo(() => [PAGE_APPBAR_SX, header_sx], [header_sx])
  const appBarToolbarSx = React.useMemo(() => {
    const maxWidth = to_max_width(header_width)
    return maxWidth == null ? undefined : {maxWidth, width: "100%", alignSelf: "center"}
  }, [header_width])
  // Scrolling happens on a full-width wrapper so the scrollbar sits at the
  // edge of the main area and wheel events in the gutters around a clamped
  // main_width still scroll the content.
  const mainScrollSx = React.useMemo(() => ({
    gridColumn: 2, gridRow: 2,
    display: "flex",
    minHeight: 0,
    flexDirection: "column",
    overflowY: main_stretch ? "hidden" : "auto",
  }), [main_stretch])
  const mainContentSx = React.useMemo(() => {
    const maxWidth = to_max_width(main_width)
    return {
      flexGrow: 1,
      flexShrink: main_stretch ? 1 : 0,
      display: "flex",
      minHeight: 0,
      flexDirection: "column",
      // alignSelf centers the clamped content within the (column) flex parent;
      // margin:auto would compute to resolved pixels and is harder to assert on.
      ...(maxWidth == null ? {} : {maxWidth, width: "100%", alignSelf: "center"}),
    }
  }, [main_stretch, main_width])

  return (
    <Box ref={setRoot} className={`mui-${color_scheme}`} sx={pageRootSx}>
      <AppBar ref={appBar} position={fullscreen ? "fixed" : "absolute"} color={paper_header ? "inherit" : "primary"} className="header" sx={appBarSx}>
        <Toolbar sx={appBarToolbarSx}>
          {(rail_docked && !rail_open) &&
            <Tooltip enterDelay={500} title={`Show navigation (${RAIL_SHORTCUT})`}>
              <IconButton
                ref={expandRef}
                color="inherit"
                aria-label="Show navigation"
                aria-expanded={false}
                aria-controls={rail_id}
                onClick={() => toggleRail(true)}
                edge="start"
                sx={PAGE_HEADER_ICON_SX}
              >
                <KeyboardDoubleArrowRightIcon />
              </IconButton>
            </Tooltip>
          }
          {(has_drawer && drawer_variant !== "permanent") &&
            <Tooltip enterDelay={500} title={open ? "Close drawer" : "Open drawer"}>
              <IconButton
                color="inherit"
                aria-label={open ? "Close drawer" : "Open drawer"}
                onClick={() => setOpen(!open)}
                edge={rail_docked && !rail_open ? false : "start"}
                sx={PAGE_HEADER_ICON_SX}
                style={{"--pmui-header-menu-animation": highlight ? "pulse 300ms ease-out" : "none"}}
              >
                {open ? <MenuOpenIcon/> : <MenuIcon />}
              </IconButton>
            </Tooltip>
          }
          {(logo || site || title) && (
            <Box sx={{display: "flex", alignItems: "center", gap: 2}}>
              {logo && (
                <SiteLink href={site_href} style={{display: "flex", alignItems: "center"}}>
                  <img
                    src={logoContent}
                    alt="Logo"
                    className="logo"
                    style={{height: "2.5em", display: "block"}}
                  />
                </SiteLink>
              )}
              {site && (
                <SiteLink href={site_href} style={{textDecoration: "none", display: "flex", alignItems: "center"}}>
                  <Typography variant="h3" className="site" sx={{color: header_text_color, lineHeight: 1}}>
                    {render_icon_text(site)}
                  </Typography>
                </SiteLink>
              )}
              {site && title && (
                <Typography variant="h3" className="separator" aria-hidden="true" sx={{color: header_text_color, lineHeight: 1, opacity: 0.7}}>
                  /
                </Typography>
              )}
              {title && (
                <SiteLink href={title_href} style={{textDecoration: "none", display: "flex", alignItems: "center"}}>
                  <Typography variant="h3" className="title" sx={{color: header_text_color, lineHeight: 1}}>
                    {render_icon_text(title)}
                  </Typography>
                </SiteLink>
              )}
            </Box>
          )}
          <Box sx={{alignItems: "center", flexGrow: 1, display: "flex", flexDirection: "row"}}>
            {header.map((object, index) => {
              apply_flex(view.get_child_view(model.header[index]), "row")
              return object
            })}
          </Box>
          {theme_toggle &&
            <Tooltip enterDelay={500} title="Toggle theme">
              <IconButton onClick={toggleTheme} aria-label="Toggle theme" color="inherit" align="right">
                {dark_theme ? <DarkMode /> : <LightMode />}
              </IconButton>
            </Tooltip>
          }
          {(model.contextbar.length > 0 && context_drawer_variant !== "permanent") &&
            <Tooltip enterDelay={500} title={contextbar_open ? "Close contextbar" : "Open contextbar"}>
              <IconButton
                color="inherit"
                aria-label={contextbar_open ? "Close contextbar" : "Open contextbar"}
                onClick={() => contextOpen(!contextbar_open)}
                edge="end"
              >
                <TocIcon />
              </IconButton>
            </Tooltip>
          }
          {busy_indicator === "circular" &&
            <CircularProgress
              disableShrink
              size="1.4em"
              sx={{color: header_text_color}}
              thickness={5}
              variant={idle ? "determinate" : "indeterminate"}
              value={idle ? 100 : 0}
            />}
        </Toolbar>
        {busy_indicator === "linear" &&
          <LinearProgress
            sx={{
              width: "100%",
              opacity: idle ? 0 : 1,
              transition: theme.transitions.create("opacity", {
                duration: theme.transitions.duration.short,
              })
            }}
            variant={idle ? "determinate" : "indeterminate"}
            color="primary"
            value={idle ? 100 : 0}
          />
        }
      </AppBar>
      {rail_docked &&
      <Box ref={railRef} component="nav" id={rail_id} className="rail" sx={railSx} aria-hidden={!rail_open}>
        <Toolbar sx={toolbarSx}>
          <Typography variant="h5">&nbsp;</Typography>
        </Toolbar>
        <Box sx={PAGE_RAIL_CONTENT_SX}>
          {render_rail()}
        </Box>
        {rail_collapse_button && <>
          <Divider />
          <Box className="rail-collapse" sx={PAGE_RAIL_COLLAPSE_SX}>
            <Tooltip enterDelay={500} placement="right" title={`Collapse navigation (${RAIL_SHORTCUT})`}>
              <IconButton
                ref={collapseRef}
                size="small"
                aria-label="Collapse navigation"
                aria-expanded={rail_open}
                aria-controls={rail_id}
                onClick={() => toggleRail(true)}
                sx={{color: "text.secondary"}}
              >
                <KeyboardDoubleArrowLeftIcon fontSize="small" />
              </IconButton>
            </Tooltip>
          </Box>
        </>}
      </Box>}
      {drawer &&
      <Box
        component="nav"
        sx={
          drawer_variant === "temporary" ? (
            {width: 0, flexShrink: {xs: 0}}
          ) : (
            {width: {sm: sidebar_width}, flexShrink: {sm: 0}, display: fullscreen ? undefined : "flex"}
          )
        }
      >
        {drawer}
      </Box>}
      <Main
        className="main"
        open={open}
        sidebar_width={drawer ? sidebar_width : 0}
        variant={drawer ? drawer_variant : null}
        contextbar_open={contextbar_open}
        contextbar_width={contextbar_width}
        context_variant={context_drawer ? context_drawer_variant : null}
      >
        <Box sx={MAIN_REGION_SX}>
          <Toolbar sx={{...toolbarSx, gridColumn: "1 / -1"}}>
            <Typography variant="h5">&nbsp;</Typography>
          </Toolbar>
          {mainSidebar.length > 0 && (
            <Box className="main-sidebar" inert={pending === "section" ? "" : undefined}
              sx={{gridColumn: 1, gridRow: 2, display: "flex", flexDirection: "column", overflowY: "auto"}}>
              {mainSidebar.map((object, index) => {
                apply_flex(view.get_child_view(model.main_sidebar[index]), "column")
                return object
              })}
            </Box>
          )}
          <Box className="main-scroll" sx={mainScrollSx} aria-busy={!!pending} inert={pending ? "" : undefined}>
            <Box className="main-content" sx={mainContentSx}>
              {main.map((object, index) => {
                apply_flex(view.get_child_view(model.main[index]), "column")
                return object
              })}
            </Box>
          </Box>
          {pending && (
            <PendingContent header={appBar} scope={pending} delay={pendingDelay} slowDelay={slowDelay}>
              {pendingSlow.map((object, index) => {
                applyPendingFlex(view.get_child_view(model.pending_slow[index]))
                return object
              })}
            </PendingContent>
          )}
        </Box>
      </Main>
      {context_drawer &&
      <Box
        component="nav"
        sx={
          context_drawer_variant === "temporary" ? (
            {width: 0, flexShrink: {xs: 0}}
          ) : (
            {width: {sm: contextbar_width}, flexShrink: {sm: 0}, display: fullscreen ? undefined : "flex"}
          )
        }
      >
        {context_drawer}
      </Box>}
    </Box>
  );
}
