import Avatar from "@mui/material/Avatar"
import Breadcrumbs from "@mui/material/Breadcrumbs"
import InputBase from "@mui/material/InputBase"
import Link from "@mui/material/Link"
import ListSubheader from "@mui/material/ListSubheader"
import Typography from "@mui/material/Typography"
import IconButton from "@mui/material/IconButton"
import MenuItem from "@mui/material/MenuItem"
import Tooltip from "@mui/material/Tooltip"
import NavigateNextIcon from "@mui/icons-material/NavigateNext"
import ArrowDropDownIcon from "@mui/icons-material/ArrowDropDown"
import ChevronLeftIcon from "@mui/icons-material/ChevronLeft"
import SearchIcon from "@mui/icons-material/Search"
import {useTheme, styled} from "@mui/material/styles"
import {CustomMenu} from "./menu"
import {render_icon, render_icon_text} from "./utils"

const StyledAvatar = styled(Avatar)(({color, spacing}) => ({
  backgroundColor: color,
  fontSize: "1em",
  width: 24,
  height: 24,
  marginRight: spacing
}))

const BREADCRUMBS_BASE_SX = {
  "& .MuiBreadcrumbs-li": {display: "flex", alignItems: "center"},
  "& .MuiBreadcrumbs-separator": {mx: 0.5, display: "flex", alignItems: "center"},
  "& .nb-segment:focus-visible, & .nb-segment.Mui-focusVisible": {
    outline: "2px solid",
    outlineColor: "primary.main",
    outlineOffset: 1,
    borderRadius: 0.5,
  },
}

// With overflow="collapse" the trail stays on one line and steps down this
// ladder until it fits: shorten the middle labels, fold the middle segments
// into one, let the last segment shrink, then take the compact form.
const LEVEL_SHORTEN = 1
const LEVEL_FOLD = 2
const LEVEL_SHRINK = 3
const LEVEL_COMPACT = 4
const LAST_MIN_WIDTH = 120

// MUI Breadcrumbs collapses its middle items when there are more than
// maxItems, which defaults to 8.
const MUI_MAX_ITEMS = 8

const COLLAPSE_SX = {
  overflow: "hidden",
  minWidth: 0,
  width: "100%",
  "& .MuiBreadcrumbs-ol": {flexWrap: "nowrap"},
  "& .MuiBreadcrumbs-li": {flex: "0 0 auto", minWidth: 0},
  "& .MuiBreadcrumbs-separator": {flex: "0 0 auto"},
}

const LABEL_SX = {
  display: "block",
  minWidth: 0,
  whiteSpace: "nowrap",
  overflow: "hidden",
  textOverflow: "ellipsis",
}

function selectedRoot(items, active) {
  const roots = Array.isArray(items) ? items : [items]
  const rIdx = (active && active.length ? active[0] : 0) ?? 0
  return roots[rIdx] ?? roots[0] ?? null
}

function chainFromActive(items, active) {
  const chain = []
  const roots = Array.isArray(items) ? items : [items]
  if (!roots.length) { return chain }

  // depth 0: pick the root from active[0]
  let node = selectedRoot(items, active)
  if (!node) { return chain }
  chain.push(node)

  // depth >=1: walk children using active[1:], active[2:], ...
  for (let d = 1; d < (active?.length ?? 0); d++) {
    const idx = active[d] ?? 0
    const kids = Array.isArray(node.items) ? node.items : []
    if (!kids.length || idx < 0 || idx >= kids.length) { break }
    node = kids[idx]
    chain.push(node)
  }
  return chain
}

// Auto-descend tail (first-child path) starting from a node
function descendFirsts(node) {
  const tail = []
  let cur = node
  while (cur && Array.isArray(cur.items) && cur.items.length) {
    tail.push(0)
    cur = cur.items[0]
  }
  return tail
}

// A click the browser should handle itself, e.g. opening the link in a new tab.
function isModifiedClick(event) {
  return event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey
}

function labelText(label) {
  return typeof label === "string" ? label : String(label ?? "")
}

function shorten(label, max) {
  if (!max || typeof label !== "string" || label.length <= max + 1) {
    return label
  }
  return `${label.slice(0, max)}…`
}

function Highlight({text, query}) {
  const lower = text.toLowerCase()
  const q = query.toLowerCase()
  const parts = []
  let at = 0
  let i = lower.indexOf(q)
  while (i >= 0 && q) {
    if (i > at) { parts.push(text.slice(at, i)) }
    parts.push(<b key={i}>{text.slice(i, i + q.length)}</b>)
    at = i + q.length
    i = lower.indexOf(q, at)
  }
  parts.push(text.slice(at))
  return parts
}

// Children of a MenuList that are not rows: MenuList skips them when it picks
// the row to focus, and they ignore the props it hands that row.
function MenuSearch({inputRef, query, setQuery, total, shown}) {
  return (
    <div className="nb-menu-search" style={{display: "flex", alignItems: "center", gap: 8, margin: "4px 8px", padding: "0 8px"}}>
      <SearchIcon fontSize="small" sx={{color: "text.secondary"}}/>
      <InputBase
        inputRef={inputRef}
        value={query}
        placeholder="Search"
        onChange={(event) => setQuery(event.target.value)}
        inputProps={{"aria-label": "Search", role: "searchbox"}}
        sx={{flex: 1, fontSize: "0.875rem"}}
      />
      {query ? (
        <Typography variant="caption" color="text.secondary" sx={{whiteSpace: "nowrap"}}>
          {shown} of {total}
        </Typography>
      ) : null}
    </div>
  )
}
MenuSearch.muiSkipListHighlight = true

function MenuEmpty() {
  return (
    <Typography className="nb-menu-empty" variant="body2" color="text.secondary" sx={{px: 2, py: 1}}>
      No matches
    </Typography>
  )
}
MenuEmpty.muiSkipListHighlight = true

// A segment's menu: its rows, with an optional search field, group headings
// and keyboard handling that follows the WAI-ARIA menubar pattern.
function SegmentMenu({
  anchorEl, entries, keyboard, onClose, onNeighbour, onPick, onTab, searchThreshold,
  interceptLinks, pendingKeysRef, view
}) {
  const theme = useTheme()
  const searchable = searchThreshold != null && entries.length > searchThreshold
  const [query, setQuery] = React.useState("")
  const inputRef = React.useRef(null)
  const listRef = React.useRef(null)
  const focusedRef = React.useRef(false)
  const focusFrameRef = React.useRef(null)

  const q = query.trim().toLowerCase()
  const shown = q ? entries.filter((e) => labelText(e.item.label).toLowerCase().includes(q)) : entries

  const rows = () => (
    listRef.current ? Array.from(listRef.current.querySelectorAll('[role="menuitem"]:not(.Mui-disabled)')) : []
  )

  const focusMenu = React.useCallback((node) => {
    if (!node) { return false }
    const root = node.getRootNode()
    if (searchable && inputRef.current) {
      inputRef.current.focus()
      return root.activeElement === inputRef.current
    }
    const all = Array.from(node.querySelectorAll('[role="menuitem"]:not(.Mui-disabled)'))
    const selected = all.find((el) => el.classList.contains("Mui-selected"))
    const target = selected || all[0]
    if (target) {
      target.focus()
      return root.activeElement === target
    }
    return false
  }, [searchable])

  const replayPendingKeys = React.useCallback((node) => {
    const queued = pendingKeysRef?.current?.splice(0) ?? []
    if (!queued.length || !node) { return }
    const root = node.getRootNode()
    for (const key of queued) {
      const active = root.activeElement
      const inInput = inputRef.current != null && active === inputRef.current
      const all = Array.from(node.querySelectorAll('[role="menuitem"]:not(.Mui-disabled)'))
      if (inInput) {
        if (key === "ArrowDown" || key === "ArrowUp") {
          const target = key === "ArrowDown" ? all[0] : all[all.length - 1]
          if (target) { target.focus() }
        } else if (key === "Enter") {
          const first = entries.find((e) => e.item.selectable ?? true)
          if (first) { onPick(first) }
          return
        }
        continue
      }
      if (!all.length) { continue }
      const idx = all.indexOf(active)
      if (key === "Home") {
        all[0].focus()
      } else if (key === "End") {
        all[all.length - 1].focus()
      } else if (key === "ArrowDown") {
        all[idx < 0 ? 0 : (idx + 1) % all.length].focus()
      } else if (key === "ArrowUp") {
        all[idx < 0 ? all.length - 1 : (idx - 1 + all.length) % all.length].focus()
      } else if (key === "Enter") {
        const target = idx >= 0 ? all[idx] : all[0]
        if (target) { target.click() }
        return
      }
    }
  }, [entries, onPick, pendingKeysRef])

  const setListRef = React.useCallback((node) => {
    listRef.current = node
    if (focusFrameRef.current != null) {
      cancelAnimationFrame(focusFrameRef.current)
      focusFrameRef.current = null
    }
    if (node && !focusedRef.current) {
      focusedRef.current = true
      if (focusMenu(node)) {
        replayPendingKeys(node)
      } else {
        focusFrameRef.current = requestAnimationFrame(() => {
          focusFrameRef.current = null
          if (listRef.current && focusMenu(listRef.current)) {
            replayPendingKeys(listRef.current)
          }
        })
      }
    }
  }, [focusMenu, replayPendingKeys])

  React.useEffect(() => () => {
    if (focusFrameRef.current != null) {
      cancelAnimationFrame(focusFrameRef.current)
    }
  }, [])

  const onKeyDownCapture = (event) => {
    const key = event.key
    const inInput = inputRef.current != null && event.target === inputRef.current
    if (key === "Escape") {
      event.preventDefault()
      event.stopPropagation()
      onClose(true)
      return
    }
    if (key === "Tab") {
      // Focus goes back to the segment before the browser moves it on, so Tab
      // leaves the trail as it would from the segment itself.
      event.stopPropagation()
      onTab()
      return
    }
    if ((key === "ArrowLeft" || key === "ArrowRight") && !(inInput && query)) {
      event.preventDefault()
      event.stopPropagation()
      onNeighbour(key === "ArrowLeft" ? -1 : 1)
      return
    }
    if (inInput) {
      // Keys typed into the search field are its own, not the list's type-ahead.
      event.stopPropagation()
      if (key === "ArrowDown" || key === "ArrowUp") {
        event.preventDefault()
        const all = rows()
        const target = key === "ArrowDown" ? all[0] : all[all.length - 1]
        if (target) { target.focus() }
      } else if (key === "Enter") {
        event.preventDefault()
        const first = shown.find((e) => e.item.selectable ?? true)
        if (first) { onPick(first) }
      }
      return
    }
    if (searchable && key.length === 1 && !event.metaKey && !event.ctrlKey && !event.altKey) {
      event.preventDefault()
      event.stopPropagation()
      setQuery((prev) => prev + key)
      if (inputRef.current) { inputRef.current.focus() }
    }
  }

  const children = []
  if (searchable) {
    children.push(
      <MenuSearch
        key="search"
        inputRef={inputRef}
        query={query}
        setQuery={setQuery}
        total={entries.length}
        shown={shown.length}
      />
    )
  }
  let group = null
  shown.forEach((entry) => {
    const {item, key, selected, current} = entry
    if (item.group && item.group !== group) {
      children.push(<ListSubheader key={`group-${key}`} sx={{lineHeight: "32px"}}>{item.group}</ListSubheader>)
    }
    group = item.group || null
    const isSelectable = item.selectable ?? true
    const asLink = interceptLinks && item.href && isSelectable
    const label = q && typeof item.label === "string"
      ? <Highlight text={item.label} query={q}/>
      : render_icon_text(item.label)
    const row = (
      <MenuItem
        key={key}
        disabled={!isSelectable}
        selected={selected}
        aria-current={current || undefined}
        {...(asLink ? {component: "a", href: item.href, target: item.target} : {})}
        onClick={(event) => {
          if (asLink && isModifiedClick(event)) {
            return
          }
          if (asLink) { event.preventDefault() }
          if (isSelectable) { onPick(entry) }
        }}
      >
        {item.icon ? render_icon(item.icon, null, null, null, null, {mr: 1}) : null}
        {item.avatar ? (
          <StyledAvatar spacing={theme.spacing(0.5)} sx={{mr: 1}}>
            {render_icon_text(item.avatar)}
          </StyledAvatar>
        ) : null}
        <Typography sx={{flex: "1 1 auto", ...LABEL_SX}}>{label}</Typography>
        {item.secondary ? (
          <Typography
            className="nb-secondary"
            variant="body2"
            color="text.secondary"
            sx={{ml: 3, flex: "0 0 auto", textAlign: "right"}}
          >
            {render_icon_text(item.secondary)}
          </Typography>
        ) : null}
      </MenuItem>
    )
    if (item.tooltip) {
      children.push(
        <Tooltip
          key={`${key}-tooltip`}
          title={render_icon_text(item.tooltip)}
          placement="right"
          disableInteractive
        >
          {row}
        </Tooltip>
      )
    } else {
      children.push(row)
    }
  })
  if (!shown.length) {
    children.push(<MenuEmpty key="empty"/>)
  }

  return (
    <CustomMenu
      anchorEl={anchorEl}
      open
      onClose={() => onClose(keyboard)}
      autoFocus={false}
      view={view}
      listProps={{ref: setListRef, onKeyDownCapture}}
      paperProps={{className: "nb-menu", sx: searchable ? {minWidth: 240} : undefined}}
    >
      {children}
    </CustomMenu>
  )
}

export function render({model, view}) {
  const [active, setActive] = model.useState("active")
  const [auto_descend] = model.useState("auto_descend")
  const [color] = model.useState("color")
  const [compact] = model.useState("compact")
  const [compact_below] = model.useState("compact_below")
  const [current_opens_menu] = model.useState("current_opens_menu")
  const [intercept_links] = model.useState("intercept_links")
  const [items] = model.useState("items")
  const [max_items] = model.useState("max_items")
  const [max_label_chars] = model.useState("max_label_chars")
  const [menu_search_threshold] = model.useState("menu_search_threshold")
  const [overflow] = model.useState("overflow")
  const [path] = model.useState("path")
  const [separator] = model.useState("separator")
  const [sx] = model.useState("sx")

  const theme = useTheme()
  const navRef = React.useRef(null)

  const activeArr = Array.isArray(active)
    ? active : (active != null ? [active] : [])

  // Resolved path for rendering depends on auto_descend
  const resolvedActive = React.useMemo(() => {
    if (!auto_descend) { return activeArr }
    const pathArr = path || (activeArr.length ? activeArr : [0])
    const ch = chainFromActive(items, pathArr)
    const last = ch.at(-1)
    const tail = last ? descendFirsts(last) : []
    return pathArr.concat(tail)
  }, [items, activeArr, path, auto_descend])

  // Build the visible chain from whichever path we render from
  const chain = React.useMemo(() => {
    return chainFromActive(items, resolvedActive)
  }, [items, resolvedActive])

  const explicitActiveDepth = activeArr.length - 1

  // If auto_descend is disabled and the last explicit node has children,
  // we show an extra *placeholder selector* segment at the end (unselected).
  const lastExplicitNode = chain.at(-1) || null
  const hasUnresolvedChildren =
    !auto_descend &&
    lastExplicitNode &&
    Array.isArray(lastExplicitNode.items) &&
    lastExplicitNode.items.length > 0

  // Compact form below a viewport width
  const [narrowScreen, setNarrowScreen] = React.useState(
    () => compact_below != null && window.innerWidth < compact_below
  )
  React.useEffect(() => {
    if (compact_below == null) {
      setNarrowScreen(false)
      return
    }
    const query = window.matchMedia(`(max-width: ${compact_below - 0.02}px)`)
    const update = () => setNarrowScreen(query.matches)
    update()
    query.addEventListener("change", update)
    return () => query.removeEventListener("change", update)
  }, [compact_below])

  // Collapse ladder: the level resets whenever the trail or its width changes.
  const collapse = overflow === "collapse"
  const [width, setWidth] = React.useState(0)
  const fitKey = `${JSON.stringify(chain.map((c) => labelText(c.label)))}|${hasUnresolvedChildren}|${width}|${max_label_chars}|${compact}|${narrowScreen}`
  const [fit, setFit] = React.useState({key: "", level: 0})
  const level = collapse && fit.key === fitKey ? fit.level : 0

  React.useEffect(() => {
    const nav = navRef.current
    if (!collapse || !nav || typeof ResizeObserver === "undefined") {
      return
    }
    const observer = new ResizeObserver(() => setWidth(Math.round(nav.getBoundingClientRect().width)))
    observer.observe(nav)
    return () => observer.disconnect()
  }, [collapse])

  React.useLayoutEffect(() => {
    const nav = navRef.current
    if (!collapse || !nav || level >= LEVEL_COMPACT) {
      return
    }
    if (nav.scrollWidth > nav.clientWidth + 1) {
      setFit({key: fitKey, level: level + 1})
    }
  })

  const isCompact = compact || narrowScreen || level >= LEVEL_COMPACT

  // Menu UI state
  const [menu, setMenu] = React.useState(null)
  const [focusIndex, setFocusIndex] = React.useState(-1)
  const menuRef = React.useRef(null)
  const menuKeyRef = React.useRef(0)
  const refocusRef = React.useRef(-1)
  const pendingKeysRef = React.useRef([])

  function updateMenu(next) {
    pendingKeysRef.current = []
    menuRef.current = next
    setMenu(next)
  }

  // Depth here is *chain index*. If we render the placeholder, its depth is chain.length.
  function siblingsAtDepth(depth) {
    if (depth === 0) { return Array.isArray(items) ? items : [] }
    const parent = chain[depth - 1]
    return parent && Array.isArray(parent.items) ? parent.items : []
  }

  function selectedIdxAtDepth(depth, siblings) {
    // If placeholder depth (no explicit selection at that depth), return -1
    if ((hasUnresolvedChildren && depth === chain.length) || activeArr.length == 0) { return -1 }
    const idx = Number.isInteger(activeArr[depth]) ? activeArr[depth] : 0
    return idx >= 0 && idx < siblings.length ? idx : 0
  }

  function truncateTo(depth) {
    // Include the index for this depth, store explicitly up to this depth
    const base = resolvedActive.slice(0, depth + 1)
    setActive(base)

    const full = (() => {
      if (!auto_descend) { return base }
      const ch0 = chainFromActive(items, base)
      const last = ch0.at(-1)
      return base.concat(last ? descendFirsts(last) : [])
    })()

    model.send_msg({
      type: "click",
      item: base,
      path: full
    })
  }

  function selectAtDepth(depth, idx) {
    // Replace index at this depth
    const base = resolvedActive.slice(0, depth) // keep up to depth-1
    const newExplicit = base.concat([idx])      // set depth
    setActive(newExplicit)                      // store explicit

    const ch = chainFromActive(items, newExplicit)
    const item = ch.at(-1)
    const resolved = (() => {
      if (!auto_descend) { return newExplicit }
      return newExplicit.concat(item ? descendFirsts(item) : [])
    })()

    model.send_msg({
      type: "click",
      item: newExplicit,
      path: resolved
    })
  }

  // Segments of the full trail: the chain plus the unresolved placeholder.
  const segments = chain.map((item, depth) => ({kind: "item", item, depth}))
  if (hasUnresolvedChildren) {
    segments.push({kind: "placeholder", depth: chain.length})
  }

  // The segments shown, after the compact form or the collapse ladder.
  let shown
  if (isCompact && segments.length > 1) {
    const parent = segments.at(-2)
    shown = [{kind: "up", item: parent.item, depth: parent.depth}, segments.at(-1)]
  } else if (level >= LEVEL_FOLD && segments.length > 2) {
    shown = [
      segments[0],
      {kind: "fold", depths: segments.slice(1, -1).filter((s) => s.kind === "item").map((s) => s.depth)},
      segments.at(-1)
    ]
  } else {
    shown = segments.map((seg, i) => (
      level >= LEVEL_SHORTEN && i > 0 && i < segments.length - 1 ? {...seg, short: true} : seg
    ))
  }
  const lastShown = shown.length - 1
  const muiCollapses = !(collapse || isCompact) && shown.length > 2 && shown.length > (max_items || MUI_MAX_ITEMS)

  // A menu belongs to the segment it was opened from: close it when the trail
  // changes shape, since its index and anchor may then refer to another one.
  const shapeKey = `${isCompact}|${shown.map((seg) => `${seg.kind}:${seg.depth ?? ""}`).join(",")}`
  React.useEffect(() => {
    refocusRef.current = -1
    updateMenu(null)
  }, [shapeKey])

  React.useLayoutEffect(() => {
    if (!menu && refocusRef.current >= 0) {
      const i = refocusRef.current
      refocusRef.current = -1
      focusSegment(i)
    }
  }, [menu])

  function menuEntries(seg) {
    if (!seg) { return [] }
    if (seg.kind === "fold") {
      return seg.depths.map((depth) => ({
        key: `fold-${depth}`,
        item: {...chain[depth], items: undefined, group: undefined, secondary: undefined},
        depth,
        fold: true,
        selected: false,
      }))
    }
    if (seg.kind !== "item" && seg.kind !== "placeholder") { return [] }
    const siblings = siblingsAtDepth(seg.depth)
    const selectedIdx = selectedIdxAtDepth(seg.depth, siblings)
    return siblings.map((item, idx) => {
      const selected = selectedIdx === idx
      let current
      if (selected && seg.depth <= explicitActiveDepth) {
        current = seg.depth === explicitActiveDepth ? "page" : "true"
      }
      return {key: `d${seg.depth}-i${idx}`, item, depth: seg.depth, idx, selected, current}
    })
  }

  function hasMenu(seg) {
    if (!seg) { return false }
    if (seg.kind === "fold") { return seg.depths.length > 0 }
    if (seg.kind === "placeholder") { return siblingsAtDepth(seg.depth).length > 0 }
    if (seg.kind === "item") { return siblingsAtDepth(seg.depth).length > 1 }
    return false
  }

  const segmentEl = (i) => navRef.current?.querySelector(`[data-nb-index="${i}"]`)
  const segmentIndex = (el) => {
    const i = el?.dataset?.nbIndex
    return i == null ? -1 : Number(i)
  }

  function focusSegment(i) {
    setFocusIndex(i)
    const el = segmentEl(i)
    if (el) { el.focus() }
  }

  function openMenu(i, keyboard = false) {
    const seg = shown[i]
    if (!hasMenu(seg)) { return false }
    refocusRef.current = -1
    setFocusIndex(i)
    const anchor = navRef.current?.querySelector(`[data-nb-anchor="${i}"]`) || segmentEl(i)
    menuKeyRef.current += 1
    updateMenu({index: i, keyboard, anchor, key: menuKeyRef.current})
    return true
  }

  function closeMenu(refocus) {
    const i = menuRef.current ? menuRef.current.index : -1
    refocusRef.current = refocus ? i : -1
    updateMenu(null)
  }

  function tabOut() {
    const i = menuRef.current ? menuRef.current.index : -1
    refocusRef.current = -1
    updateMenu(null)
    if (i >= 0) { focusSegment(i) }
  }

  function neighbour(step) {
    const activeMenu = menuRef.current
    if (!activeMenu) { return }
    let i = activeMenu.index + step
    while (i >= 0 && i < shown.length && !hasMenu(shown[i])) {
      i += step
    }
    if (i < 0 || i >= shown.length) { return }
    openMenu(i, true)
  }

  function pick(entry) {
    const keyboard = menuRef.current?.keyboard
    if (entry.fold) {
      truncateTo(entry.depth)
    } else {
      selectAtDepth(entry.depth, entry.idx)
    }
    closeMenu(keyboard)
  }

  // Roving focus: one tab stop, arrows move between segments. Segments MUI
  // has collapsed are not rendered, so they can't be the tab stop.
  const defaultFocus = (() => {
    const idx = shown.findIndex((seg) => seg.kind === "item" && seg.depth === explicitActiveDepth)
    const hidden = muiCollapses && idx > 0 && idx < lastShown
    return idx >= 0 && !hidden ? idx : lastShown
  })()
  const focusAt = focusIndex >= 0 && focusIndex < shown.length ? focusIndex : defaultFocus

  function onNavKeyDown(event) {
    const i = segmentIndex(event.target)
    if (i < 0) { return }
    const key = event.key
    const activeMenu = menuRef.current
    if (activeMenu && hasMenu(shown[activeMenu.index]) && activeMenu.anchor?.isConnected) {
      if (key === "Escape") {
        event.preventDefault()
        event.stopPropagation()
        closeMenu(true)
        return
      }
      if (key === "Tab") {
        event.stopPropagation()
        tabOut()
        return
      }
      if (key === "ArrowLeft" || key === "ArrowRight") {
        event.preventDefault()
        event.stopPropagation()
        neighbour(key === "ArrowLeft" ? -1 : 1)
        return
      }
      if (key === "ArrowDown" || key === "ArrowUp" || key === "Home" || key === "End" || key === "Enter") {
        event.preventDefault()
        event.stopPropagation()
        pendingKeysRef.current.push(key)
        return
      }
      if (key === " ") {
        event.preventDefault()
        return
      }
    }
    if (key === "ArrowLeft" || key === "ArrowRight") {
      event.preventDefault()
      const step = key === "ArrowLeft" ? -1 : 1
      let j = i + step
      while (j >= 0 && j < shown.length && !segmentEl(j)) { j += step }
      if (j >= 0 && j < shown.length) { focusSegment(j) }
    } else if (key === "Home" || key === "End") {
      event.preventDefault()
      focusSegment(key === "Home" ? 0 : lastShown)
    } else if (key === "ArrowDown") {
      if (openMenu(i, true)) {
        event.preventDefault()
      }
    } else if (key === " ") {
      // Opened on keyup, so the release doesn't activate the menu's first row.
      if (hasMenu(shown[i])) {
        event.preventDefault()
      }
    } else if (key === "Enter" && event.target.tagName !== "A" && event.target.tagName !== "BUTTON") {
      event.preventDefault()
      event.target.click()
    }
  }

  function onNavKeyUp(event) {
    const i = segmentIndex(event.target)
    if (i >= 0 && event.key === " " && !menuRef.current && openMenu(i, true)) {
      event.preventDefault()
    }
  }

  // Clicks on a segment label: a plain click goes to Python; with
  // intercept_links a modified click is left to the browser's link handling.
  function followHandler(item, action) {
    return (event) => {
      if (intercept_links && item?.href) {
        if (isModifiedClick(event)) { return }
        event.preventDefault()
      }
      action(event)
    }
  }

  function renderLabelBits(item, colorStr, text) {
    return (
      <>
        {item.icon ? render_icon(item.icon, colorStr, null, null, null, {mr: 0.5}) : null}
        {item.avatar ? (
          <StyledAvatar
            color={theme.palette[colorStr]?.main || colorStr}
            spacing={theme.spacing(0.5)}
            sx={{width: 24, height: 24, mr: 0.5}}
          >
            {render_icon_text(item.avatar)}
          </StyledAvatar>
        ) : null}
        <span className="nb-label" style={collapse || isCompact ? LABEL_SX : undefined}>
          {render_icon_text(text)}
        </span>
      </>
    )
  }

  function chevron(i, label) {
    const isOpen = menu?.index === i
    return (
      <IconButton
        size="small"
        aria-label={label}
        aria-haspopup="menu"
        aria-expanded={isOpen}
        tabIndex={-1}
        data-nb-anchor={i}
        onClick={() => (isOpen ? closeMenu(false) : openMenu(i))}
        sx={{ml: 0.25, flex: "0 0 auto"}}
      >
        <ArrowDropDownIcon fontSize="small" />
      </IconButton>
    )
  }

  const segmentSx = {
    display: "inline-flex",
    alignItems: "center",
    lineHeight: 1.2,
    minWidth: 0,
    cursor: "pointer",
    outline: "none",
  }

  const breadcrumbItems = shown.map((seg, i) => {
    const isLast = i === lastShown
    const tabIndex = i === focusAt ? 0 : -1
    const onFocus = () => setFocusIndex(i)
    const shrink = isLast && (isCompact || level >= LEVEL_SHRINK)
    const wrapperStyle = {
      display: "inline-flex",
      alignItems: "center",
      minWidth: shrink && !isCompact ? LAST_MIN_WIDTH : 0,
      maxWidth: "100%",
    }

    if (seg.kind === "up") {
      const item = seg.item
      const label = labelText(item.label)
      const linkProps = item.href ? {href: item.href, target: item.target} : {}
      return (
        <span key="up" className="nb-up" style={wrapperStyle}>
          <Link
            {...linkProps}
            component={linkProps.href ? "a" : "span"}
            data-nb-index={i}
            role={linkProps.href ? undefined : "link"}
            className="nb-segment"
            color="inherit"
            underline="hover"
            tabIndex={tabIndex}
            aria-label={`Up to ${label}`}
            title={label}
            onFocus={onFocus}
            onClick={followHandler(item, () => truncateTo(seg.depth))}
            sx={segmentSx}
          >
            <ChevronLeftIcon fontSize="small"/>
            <span className="nb-label" style={LABEL_SX}>{render_icon_text(item.label)}</span>
          </Link>
        </span>
      )
    }

    if (seg.kind === "fold") {
      const isOpen = menu?.index === i
      const title = seg.depths.map((d) => labelText(chain[d].label)).join(" / ")
      return (
        <span key="fold" className="nb-fold" style={wrapperStyle}>
          <Link
            component="button"
            data-nb-index={i}
            className="nb-segment"
            color="inherit"
            underline="none"
            tabIndex={tabIndex}
            aria-label="Show path"
            aria-haspopup="menu"
            aria-expanded={isOpen}
            title={title}
            onFocus={onFocus}
            onClick={(event) => (isOpen ? closeMenu(false) : openMenu(i, event.detail === 0))}
            sx={segmentSx}
          >
            …
          </Link>
        </span>
      )
    }

    if (seg.kind === "placeholder") {
      const menuable = hasMenu(seg)
      return (
        <span key={`seg-placeholder-${seg.depth}`} style={wrapperStyle}>
          <Typography
            data-nb-index={i}
            className="nb-segment"
            color="inherit"
            role="button"
            tabIndex={tabIndex}
            aria-haspopup={menuable ? "menu" : undefined}
            onFocus={onFocus}
            sx={{...segmentSx, fontStyle: "italic"}}
            onClick={() => openMenu(i)}
          >
            Select…
          </Typography>
          {menuable && chevron(i, "Choose item")}
        </span>
      )
    }

    // An item segment
    const {item, depth} = seg
    const isActiveDepth = depth === explicitActiveDepth
    const colorStr = isActiveDepth ? color : "inherit"
    const menuable = hasMenu(seg)
    const label = seg.short ? shorten(item.label, max_label_chars) : item.label
    const commonProps = {
      "data-nb-index": i,
      className: "nb-segment",
      color: colorStr,
      tabIndex,
      onFocus,
      "aria-current": isActiveDepth ? "page" : undefined,
      // Labels can be cut short by max_label_chars or by an ellipsis.
      title: label !== item.label || collapse || isCompact ? labelText(item.label) : undefined,
      sx: segmentSx,
    }

    // In the compact form, or with current_opens_menu, the last segment is
    // one button that opens its menu.
    if (isLast && menuable && (current_opens_menu || (isCompact && shown.length > 1))) {
      const isOpen = menu?.index === i
      return (
        <span key={`seg-${depth}`} style={wrapperStyle}>
          <Typography
            {...commonProps}
            role="button"
            aria-haspopup="menu"
            aria-expanded={isOpen}
            onClick={(event) => (isOpen ? closeMenu(false) : openMenu(i, event.detail === 0))}
          >
            {renderLabelBits(item, colorStr, label)}
            <ArrowDropDownIcon fontSize="small"/>
          </Typography>
        </span>
      )
    }

    const isLastRendered = depth === chain.length - 1 && !hasUnresolvedChildren
    const onClick = followHandler(item, () => truncateTo(depth))
    const segment = (!isLastRendered || intercept_links) && item.href ? (
      <Link href={item.href} target={item.target} {...commonProps} onClick={onClick}>
        {renderLabelBits(item, colorStr, label)}
      </Link>
    ) : (
      <Typography {...commonProps} role="link" onClick={onClick}>
        {renderLabelBits(item, colorStr, label)}
      </Typography>
    )

    return (
      <span key={`seg-${depth}`} style={wrapperStyle}>
        {segment}
        {menuable && chevron(i, "Change selection")}
      </span>
    )
  })

  const breadcrumbsSx = React.useMemo(() => {
    const base = [BREADCRUMBS_BASE_SX]
    if (collapse || isCompact) {
      base.push(COLLAPSE_SX)
    }
    if (isCompact) {
      // The way up gives way well before the current segment does.
      base.push({
        "& .MuiBreadcrumbs-li:first-of-type": {flex: "0 100 auto", minWidth: 32},
        "& .MuiBreadcrumbs-li:last-of-type": {flex: "0 1 auto"},
      })
    } else if (level >= LEVEL_SHRINK) {
      base.push({"& .MuiBreadcrumbs-li:last-of-type": {flex: "0 1 auto"}})
    }
    if (sx) { base.push(sx) }
    return base
  }, [sx, collapse, isCompact, level])

  const openSeg = menu ? shown[menu.index] : null

  return (
    <>
      <Breadcrumbs
        ref={navRef}
        maxItems={(collapse || isCompact) ? undefined : (max_items || undefined)}
        separator={render_icon_text(separator) || <NavigateNextIcon fontSize="small" />}
        sx={breadcrumbsSx}
        data-level={level}
        data-compact={isCompact ? "true" : undefined}
        onKeyDown={onNavKeyDown}
        onKeyUp={onNavKeyUp}
      >
        {breadcrumbItems}
      </Breadcrumbs>
      {openSeg && hasMenu(openSeg) && menu.anchor?.isConnected ? (
        <SegmentMenu
          key={menu.key}
          anchorEl={menu.anchor}
          entries={menuEntries(openSeg)}
          keyboard={menu.keyboard}
          onClose={closeMenu}
          onNeighbour={neighbour}
          onPick={pick}
          onTab={tabOut}
          searchThreshold={menu_search_threshold}
          interceptLinks={intercept_links}
          pendingKeysRef={pendingKeysRef}
          view={view}
        />
      ) : null}
    </>
  )
}
