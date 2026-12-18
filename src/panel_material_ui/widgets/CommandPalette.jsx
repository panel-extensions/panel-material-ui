import Box from "@mui/material/Box"
import ButtonBase from "@mui/material/ButtonBase"
import Dialog from "@mui/material/Dialog"
import IconButton from "@mui/material/IconButton"
import InputBase from "@mui/material/InputBase"
import Tooltip from "@mui/material/Tooltip"
import Typography from "@mui/material/Typography"
import {alpha, useTheme} from "@mui/material/styles"
import {overlay_container, render_icon} from "./utils"

const IS_MAC = typeof navigator !== "undefined" && /Mac|iPhone|iPad/.test(navigator.platform || navigator.userAgent)
const MOD_LABEL = IS_MAC ? "⌘" : "Ctrl"

// A query of this many words reads as a sentence, so the query item comes first.
const QUERY_FIRST_WORDS = 3

const KEY_ROLES = new Set([
  "combobox",
  "listbox",
  "option",
  "menu",
  "menuitem",
  "textbox",
  "spinbutton",
  "slider",
])

const KEY_ALIASES = {
  esc: "escape",
  space: " ",
  spacebar: " ",
}

const TRIGGER_SIZES = {
  small: {height: 32, px: 1.25, fontSize: "0.8125rem", iconSize: "1.125rem", iconBtn: 32},
  medium: {height: 40, px: 1.5, fontSize: "0.875rem", iconSize: "1.25rem", iconBtn: 40},
  large: {height: 48, px: 2, fontSize: "0.9375rem", iconSize: "1.375rem", iconBtn: 48},
}

function deepActiveElement() {
  let active = document.activeElement
  while (active?.shadowRoot?.activeElement) {
    active = active.shadowRoot.activeElement
  }
  return active
}

function isComposingEvent(event, composing = false) {
  const native = event.nativeEvent || event
  return Boolean(
    composing ||
    event.isComposing ||
    native.isComposing ||
    event.keyCode === 229 ||
    native.keyCode === 229 ||
    event.which === 229 ||
    native.which === 229
  )
}

function keyLabel(key) {
  if (key.toLowerCase() === "mod") {
    return MOD_LABEL
  }
  return key
}

function isTypingTarget(target) {
  const tag = target?.tagName
  return (
    tag === "INPUT" ||
    tag === "TEXTAREA" ||
    tag === "SELECT" ||
    Boolean(target?.isContentEditable) ||
    KEY_ROLES.has(target?.getAttribute?.("role"))
  )
}

function isInsideDialog(path) {
  return path.some(
    (node) =>
      node instanceof Element &&
      (node.getAttribute("role") === "dialog" || node.getAttribute("aria-modal") === "true")
  )
}

function matchesShortcut(event, keys) {
  if (!Array.isArray(keys) || !keys.length) {
    return false
  }
  let wantMod = false
  let wantCtrl = false
  let wantMeta = false
  let wantAlt = false
  let wantShift = false
  let mainKey = null

  for (const raw of keys) {
    const lower = String(raw).toLowerCase()
    if (lower === "mod") {
      wantMod = true
    } else if (lower === "ctrl" || lower === "control") {
      wantCtrl = true
    } else if (lower === "meta" || lower === "cmd" || lower === "command") {
      wantMeta = true
    } else if (lower === "alt" || lower === "option") {
      wantAlt = true
    } else if (lower === "shift") {
      wantShift = true
    } else {
      mainKey = KEY_ALIASES[lower] ?? lower
    }
  }

  if (mainKey == null) {
    return false
  }
  if (wantMod) {
    if (IS_MAC) {
      wantMeta = true
    } else {
      wantCtrl = true
    }
  }
  if (wantCtrl !== event.ctrlKey || wantMeta !== event.metaKey) {
    return false
  }
  if (wantAlt !== event.altKey) {
    return false
  }

  const eventKey = (event.key || "").toLowerCase()
  const isPunctuation = mainKey.length === 1 && !/[a-z0-9]/i.test(mainKey)
  if (!isPunctuation && wantShift !== event.shiftKey) {
    return false
  }
  if (wantShift && isPunctuation && !event.shiftKey) {
    return false
  }

  if (eventKey === mainKey) {
    return true
  }
  // On macOS, Option+letter changes event.key to a special character, so check event.code too.
  if (wantAlt && mainKey.length === 1 && /[a-z]/.test(mainKey) && event.code === `Key${mainKey.toUpperCase()}`) {
    return true
  }
  return false
}

function matchesAnyChord(event, chords) {
  return Array.isArray(chords) && chords.some((keys) => matchesShortcut(event, keys))
}

function matchItem(item, query) {
  const tokens = query.toLowerCase().split(/\s+/).filter(Boolean)
  const label = (item.label || "").toLowerCase()
  const description = (item.description || "").toLowerCase()
  const keywords = (item.keywords || "").toLowerCase()
  const spans = {label: [], description: []}
  let score = 0

  for (const token of tokens) {
    let index = label.indexOf(token)
    if (index >= 0) {
      const wordStart = index === 0 || /\W/.test(label[index - 1])
      score += 10 + (wordStart ? 6 : 0) + (index === 0 ? 4 : 0)
      spans.label.push([index, index + token.length])
      continue
    }
    index = description.indexOf(token)
    if (index >= 0) {
      score += 4
      spans.description.push([index, index + token.length])
      continue
    }
    if (keywords.includes(token)) {
      score += 3
      continue
    }
    if (token.length >= 2) {
      const initials = []
      let atWordStart = true
      for (let i = 0; i < label.length; i++) {
        if (/\W/.test(label[i])) {
          atWordStart = true
        } else if (atWordStart) {
          initials.push([label[i], i])
          atWordStart = false
        }
      }
      const acronymPos = []
      let fromInit = 0
      for (const char of token) {
        let found = -1
        for (let j = fromInit; j < initials.length; j++) {
          if (initials[j][0] === char) {
            found = j
            break
          }
        }
        if (found < 0) {
          acronymPos.length = 0
          break
        }
        acronymPos.push(initials[found][1])
        fromInit = found + 1
      }
      if (acronymPos.length === token.length) {
        score += 6
        for (const p of acronymPos) {
          spans.label.push([p, p + 1])
        }
        continue
      }
    }
    const positions = []
    let from = 0
    for (const char of token) {
      const found = label.indexOf(char, from)
      if (found < 0) {
        return null
      }
      positions.push(found)
      from = found + 1
    }
    const gaps = positions[positions.length - 1] - positions[0] + 1 - token.length
    if (gaps > 2) {
      return null
    }
    score += 5 - gaps
    for (const p of positions) {
      spans.label.push([p, p + 1])
    }
  }
  return {score, spans}
}

function mergeSpans(spans) {
  if (!spans.length) {
    return []
  }
  const sorted = [...spans].sort((a, b) => a[0] - b[0])
  const merged = []
  for (const span of sorted) {
    const last = merged[merged.length - 1]
    if (last && span[0] <= last[1]) {
      last[1] = Math.max(last[1], span[1])
    } else {
      merged.push([...span])
    }
  }
  return merged
}

function HighlightedText({text, spans}) {
  if (!text || !spans.length) {
    return text || null
  }
  const merged = mergeSpans(spans)
  const parts = []
  let at = 0
  merged.forEach(([start, end], i) => {
    if (start > at) {
      parts.push(text.slice(at, start))
    }
    parts.push(
      <Box component="mark" key={`m-${i}`} sx={{bgcolor: "transparent", color: "inherit", fontWeight: 700}}>
        {text.slice(start, end)}
      </Box>
    )
    at = end
  })
  if (at < text.length) {
    parts.push(text.slice(at))
  }
  return parts
}

// Adds the item offering the query itself, first when nothing matches or the query reads like a sentence.
function withQueryItem(groups, query, queryLabel, queryIcon) {
  const text = query.trim()
  if (!queryLabel || !text) {
    return groups
  }
  const entry = {
    group: "",
    matches: [{item: {label: `${queryLabel}: \u201c${text}\u201d`, icon: queryIcon}, index: -1, query: text, score: 0, spans: {label: [], description: []}}],
  }
  const first = !groups.length || text.split(/\s+/).length >= QUERY_FIRST_WORDS
  return first ? [entry, ...groups] : [...groups, entry]
}

function filterItems(items, query, maxPerGroup) {
  const groupOrder = []
  const byGroup = new Map()

  ;(items || []).forEach((item, index) => {
    const group = item.group || ""
    if (!byGroup.has(group)) {
      groupOrder.push(group)
      byGroup.set(group, [])
    }
    const match = matchItem(item, query)
    if (match) {
      byGroup.get(group).push({item, index, ...match})
    }
  })

  const groups = []
  for (const group of groupOrder) {
    const matches = byGroup.get(group)
    if (!matches.length) {
      continue
    }
    if (query.trim()) {
      matches.sort((a, b) => b.score - a.score || a.index - b.index)
    }
    const sliced = maxPerGroup ? matches.slice(0, maxPerGroup) : matches
    groups.push({group, matches: sliced})
  }
  return groups
}

function Kbd({children, sx}) {
  return (
    <Box
      component="kbd"
      sx={[
        {
          fontFamily: "inherit",
          fontSize: "0.75rem",
          lineHeight: 1,
          px: 0.75,
          py: 0.375,
          borderRadius: 0.75,
          minWidth: 16,
          textAlign: "center",
          border: "1px solid",
          borderColor: "divider",
          bgcolor: "background.paper",
          color: "text.secondary",
          whiteSpace: "nowrap",
          display: "inline-flex",
          alignItems: "center",
          justifyContent: "center",
        },
        ...(Array.isArray(sx) ? sx : sx ? [sx] : []),
      ]}
    >
      {children}
    </Box>
  )
}

function ShortcutChips({chords}) {
  if (!Array.isArray(chords) || !chords.length) {
    return null
  }
  return (
    <Box component="span" sx={{display: "inline-flex", alignItems: "center", gap: 0.5, flexShrink: 0}}>
      {chords.map((keys, cIdx) => (
        <React.Fragment key={`chord-${cIdx}`}>
          {cIdx > 0 && <Box component="span" sx={{color: "text.secondary", fontSize: "0.75rem"}}>/</Box>}
          {keys.map((k, idx) => (
            <Kbd key={`${k}-${idx}`}>{keyLabel(k)}</Kbd>
          ))}
        </React.Fragment>
      ))}
    </Box>
  )
}

export function render({model, view}) {
  const [color] = model.useState("color")
  const [compact] = model.useState("compact")
  const [disabled] = model.useState("disabled")
  const [empty_text] = model.useState("empty_text")
  const [help_shortcut] = model.useState("help_shortcut")
  const [items] = model.useState("items")
  const [locale_text] = model.useState("locale_text")
  const [max_results_per_group] = model.useState("max_results_per_group")
  const [open, setOpen] = model.useState("open")
  const [placeholder] = model.useState("placeholder")
  const [query_icon] = model.useState("query_icon")
  const [query_label] = model.useState("query_label")
  const [shortcut] = model.useState("shortcut")
  const [shortcuts] = model.useState("shortcuts")
  const [show_shortcuts] = model.useState("show_shortcuts")
  const [show_trigger] = model.useState("show_trigger")
  const [size] = model.useState("size")
  const [sx] = model.useState("sx")

  const [query, setQuery] = React.useState("")
  const [helpMode, setHelpMode] = React.useState(false)
  const [activeIndex, setActiveIndex] = React.useState(-1)

  const theme = useTheme()
  const text = (key) => locale_text?.[key] ?? key
  const baseId = React.useId()
  const listboxId = `${baseId}-results`
  const inputRef = React.useRef(null)
  const dialogContentRef = React.useRef(null)
  const itemRefs = React.useRef([])
  const returnFocusRef = React.useRef(null)
  const openedFromClientRef = React.useRef(false)
  const prevOpenRef = React.useRef(open)
  const composingRef = React.useRef(false)

  const accent = theme.palette[color]?.main || theme.palette.primary.main
  const triggerSize = TRIGGER_SIZES[size] || TRIGGER_SIZES.medium
  const shortcutList = Array.isArray(shortcuts) ? shortcuts : []
  const hasShortcuts = shortcutList.length > 0
  const openKeys = Array.isArray(shortcut) ? shortcut : []
  const openShortcutLabel = openKeys.map(keyLabel).join(" ")

  const groups = React.useMemo(
    () => withQueryItem(filterItems(items, query, max_results_per_group), query, query_label, query_icon),
    [items, query, max_results_per_group, query_label, query_icon]
  )

  const flatMatches = React.useMemo(() => {
    const flat = []
    for (const g of groups) {
      for (const m of g.matches) {
        flat.push(m)
      }
    }
    return flat
  }, [groups])

  const enabledFlatIndices = React.useMemo(
    () => flatMatches.map((m, i) => (m.item.disabled ? -1 : i)).filter((i) => i >= 0),
    [flatMatches]
  )

  React.useEffect(() => {
    if (!open || helpMode) {
      return
    }
    setActiveIndex(enabledFlatIndices.length ? enabledFlatIndices[0] : -1)
  }, [open, helpMode, query, items, max_results_per_group, query_label])

  const openPalette = React.useCallback((help = false) => {
    if (disabled) {
      return
    }
    if (open) {
      if (help !== helpMode) {
        setHelpMode(help)
        if (!help) {
          setQuery("")
          model.send_msg({type: "open"})
        }
      } else if (!help) {
        inputRef.current?.focus()
      }
      return
    }
    returnFocusRef.current = deepActiveElement()
    openedFromClientRef.current = true
    setHelpMode(help)
    setQuery("")
    setOpen(true)
  }, [disabled, open, helpMode, model, setOpen])

  const closePalette = React.useCallback(() => {
    composingRef.current = false
    setOpen(false)
    setHelpMode(false)
    setQuery("")
    const target = returnFocusRef.current
    returnFocusRef.current = null
    if (target?.isConnected && typeof target.focus === "function") {
      requestAnimationFrame(() => target.focus())
    }
  }, [setOpen])

  // Sync programmatic open/close changes from Python. Python runs on_open itself when `open` turns true.
  React.useEffect(() => {
    const wasOpen = prevOpenRef.current
    prevOpenRef.current = open
    if (open && !wasOpen) {
      if (openedFromClientRef.current) {
        openedFromClientRef.current = false
      } else {
        returnFocusRef.current = deepActiveElement()
        setHelpMode(false)
        setQuery("")
      }
    } else if (!open && wasOpen) {
      composingRef.current = false
      setHelpMode(false)
      setQuery("")
    }
  }, [open, model])

  React.useEffect(() => {
    if (!open || helpMode) {
      composingRef.current = false
    }
    if (!open) {
      return
    }
    const frame = requestAnimationFrame(() => {
      if (helpMode) {
        dialogContentRef.current?.focus()
      } else {
        inputRef.current?.focus()
      }
    })
    return () => cancelAnimationFrame(frame)
  }, [open, helpMode])

  const selectMatch = React.useCallback((flatIdx) => {
    const match = flatMatches[flatIdx]
    if (!match || match.item.disabled) {
      return
    }
    closePalette()
    if (match.query != null) {
      model.send_msg({type: "query", query: match.query})
      return
    }
    // The label lets Python check that the item at this index is still the one shown.
    const msg = {type: "select", index: match.index, label: match.item.label}
    if (match.item.id != null) {
      msg.id = match.item.id
    }
    model.send_msg(msg)
  }, [flatMatches, closePalette, model])

  const moveSelection = React.useCallback((delta) => {
    if (!enabledFlatIndices.length) {
      return
    }
    const pos = enabledFlatIndices.indexOf(activeIndex)
    const nextPos = pos < 0
      ? (delta > 0 ? 0 : enabledFlatIndices.length - 1)
      : (pos + delta + enabledFlatIndices.length) % enabledFlatIndices.length
    const nextIdx = enabledFlatIndices[nextPos]
    setActiveIndex(nextIdx)
    itemRefs.current[nextIdx]?.scrollIntoView({block: "nearest"})
  }, [enabledFlatIndices, activeIndex])

  const handleDialogKeyDown = (event) => {
    if (isComposingEvent(event, composingRef.current)) {
      if (event.key === "Escape") {
        event.stopPropagation()
      }
      return
    }
    if (event.key === "Escape") {
      event.preventDefault()
      event.stopPropagation()
      closePalette()
      return
    }
    if (helpMode) {
      return
    }
    if (event.key === "ArrowDown") {
      event.preventDefault()
      event.stopPropagation()
      moveSelection(1)
    } else if (event.key === "ArrowUp") {
      event.preventDefault()
      event.stopPropagation()
      moveSelection(-1)
    } else if (event.key === "Enter") {
      event.preventDefault()
      event.stopPropagation()
      if (activeIndex >= 0) {
        selectMatch(activeIndex)
      }
    } else if (help_shortcut && event.key === help_shortcut && !query && hasShortcuts) {
      event.preventDefault()
      event.stopPropagation()
      setHelpMode(true)
    }
  }

  // Document-level keyboard shortcuts (open palette, help, and registered shortcuts).
  React.useEffect(() => {
    if (disabled) {
      return
    }
    const onDocumentKey = (event) => {
      if (isComposingEvent(event, composingRef.current)) {
        return
      }
      if (openKeys.length && matchesShortcut(event, openKeys)) {
        event.preventDefault()
        if (open && !helpMode) {
          closePalette()
        } else {
          openPalette(false)
        }
        return
      }
      if (open || event.defaultPrevented) {
        return
      }
      const path = event.composedPath()
      const target = path[0]
      const inInput = isTypingTarget(target)
      const inDlg = isInsideDialog(path)
      if (inDlg) {
        return
      }
      if (
        !inInput &&
        help_shortcut &&
        hasShortcuts &&
        matchesShortcut(event, [help_shortcut])
      ) {
        event.preventDefault()
        openPalette(true)
        return
      }
      for (const entry of shortcutList) {
        if (!entry.id || entry.disabled || !entry.keys?.length) {
          continue
        }
        if (inInput && !entry.allow_in_input) {
          continue
        }
        if (matchesAnyChord(event, entry.keys)) {
          if (entry.prevent_default !== false) {
            event.preventDefault()
          }
          model.send_msg({type: "shortcut", id: entry.id})
          return
        }
      }
    }
    document.addEventListener("keydown", onDocumentKey)
    return () => document.removeEventListener("keydown", onDocumentKey)
  }, [disabled, open, helpMode, openKeys, help_shortcut, hasShortcuts, shortcutList, openPalette, closePalette, model])

  const groupedShortcuts = React.useMemo(() => {
    const order = []
    const map = new Map()
    for (const s of shortcutList) {
      const group = s.group || ""
      if (!map.has(group)) {
        order.push(group)
        map.set(group, [])
      }
      map.get(group).push(s)
    }
    return order.map((group) => ({group, entries: map.get(group)}))
  }, [shortcutList])

  const shortcutPanel = hasShortcuts && (show_shortcuts || helpMode) ? (
    <Box
      aria-label={text("keyboard_shortcuts")}
      sx={{
        width: helpMode ? "100%" : 280,
        flexShrink: 0,
        overflowY: "auto",
        p: 2,
        borderLeft: helpMode ? 0 : "1px solid",
        borderColor: "divider",
        bgcolor: helpMode ? "transparent" : "action.hover",
        display: helpMode ? "block" : {xs: "none", md: "block"},
      }}
    >
      {groupedShortcuts.map(({group, entries}, gIdx) => (
        <Box key={`sg-${gIdx}-${group}`} sx={{mt: gIdx > 0 ? 2 : 0}}>
          {group && (
            <Typography variant="caption" sx={{display: "block", fontWeight: 600, color: "text.secondary", mb: 1}}>
              {group}
            </Typography>
          )}
          {entries.map((entry, eIdx) => (
            <Box
              key={`sc-${gIdx}-${eIdx}-${entry.label}`}
              sx={{
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                gap: 1,
                py: 0.5,
                opacity: entry.disabled ? theme.palette.action.disabledOpacity : 1,
              }}
            >
              <Typography variant="body2" sx={{color: "text.primary", minWidth: 0}}>
                {entry.label}
              </Typography>
              <ShortcutChips chords={entry.keys} />
            </Box>
          ))}
        </Box>
      ))}
    </Box>
  ) : null

  const triggerTitle = openShortcutLabel ? `${placeholder} (${openShortcutLabel})` : placeholder
  const showGroupHeaders = groups.length > 1 || (groups.length === 1 && Boolean(groups[0].group))
  let runningIdx = 0

  return (
    <>
      {show_trigger && (
        compact ? (
          <Tooltip title={triggerTitle}>
            <span>
              <IconButton
                className="pmui-command-palette-trigger"
                aria-label={placeholder}
                disabled={disabled}
                onClick={() => openPalette(false)}
                size={size === "large" ? "large" : size === "small" ? "small" : "medium"}
                sx={[
                  {
                    width: triggerSize.iconBtn,
                    height: triggerSize.iconBtn,
                    color: "text.secondary",
                  },
                  ...(Array.isArray(sx) ? sx : sx ? [sx] : []),
                ]}
              >
                {render_icon("search", null, null, triggerSize.iconSize)}
              </IconButton>
            </span>
          </Tooltip>
        ) : (
          <ButtonBase
            className="pmui-command-palette-trigger"
            type="button"
            disabled={disabled}
            aria-label={placeholder}
            aria-haspopup="dialog"
            aria-expanded={open ? "true" : "false"}
            title={triggerTitle}
            onClick={() => openPalette(false)}
            sx={[
              {
                display: "inline-flex",
                alignItems: "center",
                gap: 1,
                width: "100%",
                minWidth: 160,
                height: triggerSize.height,
                px: triggerSize.px,
                borderRadius: 999,
                border: "1px solid",
                borderColor: "transparent",
                bgcolor: "action.hover",
                color: "text.secondary",
                fontSize: triggerSize.fontSize,
                textAlign: "left",
                cursor: disabled ? "default" : "text",
                opacity: disabled ? theme.palette.action.disabledOpacity : 1,
                transition: theme.transitions.create(["border-color", "background-color"], {
                  duration: theme.transitions.duration.shortest,
                }),
                "&:hover": disabled ? undefined : {borderColor: "divider"},
                "&:focus-visible": {
                  outline: `2px solid ${accent}`,
                  outlineOffset: "1px",
                },
              },
              ...(Array.isArray(sx) ? sx : sx ? [sx] : []),
            ]}
          >
            <Box component="span" aria-hidden="true" sx={{display: "inline-flex", alignItems: "center", flexShrink: 0}}>
              {render_icon("search", null, null, triggerSize.iconSize)}
            </Box>
            <Typography
              component="span"
              noWrap
              sx={{flex: 1, minWidth: 0, fontSize: "inherit", color: "inherit"}}
            >
              {placeholder}
            </Typography>
            {openShortcutLabel && (
              <Kbd aria-hidden="true">{openShortcutLabel}</Kbd>
            )}
          </ButtonBase>
        )
      )}

      <Dialog
        container={overlay_container(view.container)}
        open={open}
        onClose={closePalette}
        maxWidth={false}
        slotProps={{
          backdrop: {sx: {bgcolor: "rgba(0, 0, 0, 0.4)"}},
          paper: {
            className: "pmui-command-palette-dialog",
            "aria-label": helpMode ? text("keyboard_shortcuts") : text("command_palette"),
            onKeyDown: handleDialogKeyDown,
            sx: {
              width: helpMode
                ? "min(520px, calc(100vw - 32px))"
                : (hasShortcuts && show_shortcuts ? "min(840px, calc(100vw - 32px))" : "min(600px, calc(100vw - 32px))"),
              maxHeight: "min(600px, calc(100vh - 64px))",
              m: 0,
              mt: {xs: 2, sm: 6},
              alignSelf: "flex-start",
              borderRadius: 2,
              overflow: "hidden",
              border: "1px solid",
              borderColor: "divider",
              display: "flex",
              flexDirection: "column",
            },
          },
        }}
        sx={{
          "& .MuiDialog-container": {
            alignItems: "flex-start",
          },
        }}
      >
        <Box
          sx={{
            display: "flex",
            alignItems: "center",
            gap: 1.5,
            px: 2,
            py: 1.5,
            borderBottom: "1px solid",
            borderColor: "divider",
            flexShrink: 0,
          }}
        >
          <Box component="span" aria-hidden="true" sx={{display: "inline-flex", alignItems: "center", color: "text.secondary"}}>
            {render_icon(helpMode ? "keyboard" : "search", null, null, "1.25rem")}
          </Box>
          {helpMode ? (
            <Typography variant="subtitle1" sx={{flex: 1, fontWeight: 500}}>
              {text("keyboard_shortcuts")}
            </Typography>
          ) : (
            <InputBase
              inputRef={inputRef}
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onCompositionStart={() => { composingRef.current = true }}
              onCompositionEnd={() => { composingRef.current = false }}
              placeholder={placeholder}
              fullWidth
              autoComplete="off"
              inputProps={{
                "aria-label": placeholder,
                role: "combobox",
                "aria-expanded": "true",
                "aria-controls": listboxId,
                "aria-activedescendant": activeIndex >= 0 ? `${baseId}-item-${activeIndex}` : undefined,
                spellCheck: false,
              }}
              sx={{fontSize: "1rem", "& input": {p: 0}}}
            />
          )}
          <Kbd>{text("escape")}</Kbd>
        </Box>

        <Box
          ref={dialogContentRef}
          tabIndex={helpMode ? -1 : undefined}
          sx={{display: "flex", flex: 1, minHeight: 0, outline: "none"}}
        >
          {!helpMode && (
            <Box
              id={listboxId}
              role="listbox"
              aria-label={text("commands")}
              sx={{flex: 1, minWidth: 0, overflowY: "auto", p: 1}}
            >
              {groups.map(({group, matches}, gIdx) => {
                const groupId = `${baseId}-group-${gIdx}`
                return (
                  <Box key={groupId} role="group" aria-labelledby={showGroupHeaders && group ? groupId : undefined}>
                    {showGroupHeaders && group && (
                      <Typography
                        id={groupId}
                        variant="caption"
                        sx={{
                          display: "block",
                          fontWeight: 600,
                          color: "text.secondary",
                          px: 1.5,
                          pt: gIdx === 0 ? 0.5 : 1.5,
                          pb: 0.5,
                        }}
                      >
                        {group}
                      </Typography>
                    )}
                    {matches.map((match) => {
                      const flatIdx = runningIdx++
                      const {item, spans} = match
                      const selected = flatIdx === activeIndex
                      const isDisabled = Boolean(item.disabled)
                      return (
                        <Box
                          key={`${baseId}-item-${flatIdx}`}
                          id={`${baseId}-item-${flatIdx}`}
                          ref={(node) => {
                            itemRefs.current[flatIdx] = node
                          }}
                          role="option"
                          aria-selected={selected ? "true" : "false"}
                          aria-disabled={isDisabled ? "true" : undefined}
                          className={`pmui-command-palette-item${selected ? " Mui-selected" : ""}${isDisabled ? " Mui-disabled" : ""}`}
                          onMouseMove={() => {
                            if (!isDisabled && activeIndex !== flatIdx) {
                              setActiveIndex(flatIdx)
                            }
                          }}
                          onClick={() => {
                            if (!isDisabled) {
                              selectMatch(flatIdx)
                            }
                          }}
                          sx={{
                            display: "flex",
                            alignItems: "center",
                            gap: 1.5,
                            px: 1.5,
                            py: 1,
                            minHeight: 40,
                            borderRadius: 1,
                            cursor: isDisabled ? "default" : "pointer",
                            opacity: isDisabled ? theme.palette.action.disabledOpacity : 1,
                            bgcolor: selected
                              ? alpha(accent, theme.palette.mode === "dark" ? 0.2 : 0.12)
                              : "transparent",
                            color: "text.primary",
                          }}
                        >
                          {item.icon && (
                            <Box
                              component="span"
                              aria-hidden="true"
                              sx={{
                                display: "inline-flex",
                                alignItems: "center",
                                flexShrink: 0,
                                color: selected ? accent : "text.secondary",
                              }}
                            >
                              {render_icon(item.icon, null, null, "1.25rem")}
                            </Box>
                          )}
                          <Box sx={{flex: 1, minWidth: 0}}>
                            <Typography variant="body2" noWrap sx={{color: "inherit"}}>
                              <HighlightedText text={item.label} spans={spans.label} />
                            </Typography>
                            {item.description && (
                              <Typography variant="caption" noWrap sx={{display: "block", color: "text.secondary"}}>
                                <HighlightedText text={item.description} spans={spans.description} />
                              </Typography>
                            )}
                          </Box>
                          {item.shortcut?.length ? (
                            <ShortcutChips chords={item.shortcut} />
                          ) : item.hint ? (
                            <Typography variant="caption" sx={{color: "text.secondary", flexShrink: 0}}>
                              {item.hint}
                            </Typography>
                          ) : null}
                        </Box>
                      )
                    })}
                  </Box>
                )
              })}
              {!flatMatches.length && (
                <Typography variant="body2" sx={{px: 1.5, py: 3, color: "text.secondary"}}>
                  {empty_text}
                </Typography>
              )}
            </Box>
          )}
          {shortcutPanel}
        </Box>

        {!helpMode && (
          <Box
            sx={{
              display: "flex",
              alignItems: "center",
              flexWrap: "wrap",
              gap: 2,
              px: 2,
              py: 1,
              borderTop: "1px solid",
              borderColor: "divider",
              fontSize: "0.75rem",
              color: "text.secondary",
              flexShrink: 0,
            }}
          >
            <Box component="span" sx={{display: "inline-flex", alignItems: "center", gap: 0.5}}>
              <Kbd>↑</Kbd><Kbd>↓</Kbd> {text("navigate")}
            </Box>
            <Box component="span" sx={{display: "inline-flex", alignItems: "center", gap: 0.5}}>
              <Kbd>{text("enter")}</Kbd> {text("select")}
            </Box>
            <Box component="span" sx={{display: "inline-flex", alignItems: "center", gap: 0.5}}>
              <Kbd>{text("escape")}</Kbd> {text("close")}
            </Box>
            {help_shortcut && hasShortcuts && (
              <Box component="span" sx={{display: "inline-flex", alignItems: "center", gap: 0.5}}>
                <Kbd>{help_shortcut}</Kbd> {text("show_shortcuts")}
              </Box>
            )}
          </Box>
        )}
      </Dialog>
    </>
  )
}
