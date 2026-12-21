import Autocomplete from "@mui/material/Autocomplete"
import Avatar from "@mui/material/Avatar"
import Box from "@mui/material/Box"
import Checkbox from "@mui/material/Checkbox"
import Chip from "@mui/material/Chip"
import Icon from "@mui/material/Icon"
import IconButton from "@mui/material/IconButton"
import InputAdornment from "@mui/material/InputAdornment"
import LinearProgress from "@mui/material/LinearProgress"
import ListItemIcon from "@mui/material/ListItemIcon"
import ListItemText from "@mui/material/ListItemText"
import Menu from "@mui/material/Menu"
import MenuItem from "@mui/material/MenuItem"
import Switch from "@mui/material/Switch"
import TablePagination from "@mui/material/TablePagination"
import TableSortLabel from "@mui/material/TableSortLabel"
import TextField from "@mui/material/TextField"
import Tooltip from "@mui/material/Tooltip"
import {alpha} from "@mui/material/styles"
import {parseIconName} from "./utils"

const AVATAR_COLORS = ["primary", "secondary", "success", "info", "warning", "error"]
const MIN_FR_WIDTH = 56
const GAP = 12
const PAD_X = 12
const INTERACTIVE = new Set(["switch", "tags", "actions", "button", "link", "slot"])
const TEXT_KINDS = new Set(["text", "person", "link", "slot"])
const DENSITY = {
  compact: {row: "4px", header: "8px"},
  standard: {row: "10px", header: "14px"},
  comfortable: {row: "16px", header: "18px"},
}
const MONO = '"Roboto Mono", ui-monospace, monospace'
const WRAP = {whiteSpace: "normal", overflowWrap: "anywhere"}
const ONE_LINE = {overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap"}

// A tone's colour, darker in light mode and lighter in dark mode where the
// main shade lacks contrast against its own tint.
function toneColor(tone) {
  if (tone === "success" || tone === "warning") {
    return (theme) => theme.palette[tone][theme.palette.mode === "dark" ? "light" : "dark"]
  }
  return `${tone}.main`
}

const CHIP_TONES = {
  "": {bgcolor: (theme) => alpha(theme.palette.text.primary, 0.08), color: "text.primary"},
  outlined: {bgcolor: "transparent", borderColor: "divider", color: "text.primary"},
  success: {bgcolor: (theme) => alpha(theme.palette.success.main, 0.14), color: toneColor("success")},
  error: {bgcolor: (theme) => alpha(theme.palette.error.main, 0.12), color: toneColor("error")},
  warning: {bgcolor: (theme) => alpha(theme.palette.warning.main, 0.14), color: toneColor("warning")},
  primary: {bgcolor: (theme) => alpha(theme.palette.primary.main, 0.12), color: toneColor("primary")},
}

function fill(template, values) {
  return String(template ?? "").replace(/\{(\w+)\}/g, (match, name) => (name in values ? String(values[name]) : match))
}

function MIcon({sx, fontSize, children}) {
  const {baseClassName, iconName} = parseIconName(children)
  const size = fontSize === "small" ? 20 : undefined
  return <Icon baseClassName={baseClassName} sx={{...(size ? {fontSize: size} : {}), ...sx}}>{iconName}</Icon>
}

function cssKey(key) {
  return String(key).replace(/[^A-Za-z0-9]/g, "-").replace(/^-+|-+$/g, "").toLowerCase()
}

function isObject(value) {
  return value !== null && typeof value === "object" && !Array.isArray(value)
}

function asList(value) {
  if (value === null || value === undefined || value === "") {
    return []
  }
  return Array.isArray(value) ? value : [value]
}

function initials(name) {
  const parts = String(name).replace(/[._@]/g, " ").split(/\s+/).filter(Boolean)
  return parts.slice(0, 2).map((p) => p[0]).join("").toUpperCase() || "?"
}

function avatarColor(name) {
  let sum = 0
  for (const c of String(name)) {
    sum += c.charCodeAt(0)
  }
  return AVATAR_COLORS[sum % AVATAR_COLORS.length]
}

function chipLabel(item) {
  return isObject(item) ? (item.label ?? item.lock ?? item.text ?? "") : String(item)
}

function alignOf(column) {
  return column.align || ((column.kind || "text") === "number" ? "right" : "left")
}

function justify(align) {
  return align === "right" ? "flex-end" : (align === "center" ? "center" : "flex-start")
}

// The text a cell is searched by.
function cellText(column, value) {
  if (value === null || value === undefined) {
    return ""
  }
  const kind = column.kind || "text"
  if (kind === "chip" || kind === "icons") {
    return asList(value).map((item) => (isObject(item) ? (item.label ?? item.lock ?? item.text ?? item.title ?? "") : String(item))).join(" ")
  }
  if (kind === "tags") {
    return [...asList(value.fixed), ...asList(isObject(value) ? value.value : value)].join(" ")
  }
  if (kind === "actions" || kind === "switch" || kind === "button" || kind === "slot") {
    return ""
  }
  if (isObject(value)) {
    return [value.text ?? value.name ?? value.value ?? "", value.secondary ?? "", ...asList(value.badges).map(chipLabel)].join(" ")
  }
  return String(value)
}

// The value a cell is sorted by: a number where there is one, otherwise lower-case text.
function sortValue(column, value) {
  if (value === null || value === undefined) {
    return null
  }
  if (isObject(value) && value.sort !== undefined) {
    return value.sort
  }
  const kind = column.kind || "text"
  if (kind === "switch") {
    return isObject(value) ? Boolean(value.value) : Boolean(value)
  }
  if (kind === "number") {
    const number = isObject(value) ? value.value : value
    return typeof number === "number" ? number : Number(number)
  }
  if (kind === "date") {
    const when = isObject(value) ? value.value : value
    const time = Date.parse(when)
    return Number.isNaN(time) ? null : time
  }
  return cellText(column, value).trim().toLowerCase()
}

function compare(a, b) {
  if (a === b) {
    return 0
  }
  if (a === null || a === "" || (typeof a === "number" && Number.isNaN(a))) {
    return 1
  }
  if (b === null || b === "" || (typeof b === "number" && Number.isNaN(b))) {
    return -1
  }
  if (typeof a === "string" && typeof b === "string") {
    return a.localeCompare(b, undefined, {numeric: true})
  }
  return a < b ? -1 : 1
}

function gridTemplate(columns, selectable) {
  const tracks = columns.map((column) => {
    const width = String(column.width || "1fr")
    if (width.endsWith("fr")) {
      const share = parseFloat(width)
      return `minmax(${Math.round(share * MIN_FR_WIDTH)}px, ${share}fr)`
    }
    return width
  })
  return (selectable ? ["40px", ...tracks] : tracks).join(" ")
}

// A text column without an explicit width shows its text at most this many
// px wide, so in a table sized to its content one long value can't stretch
// the table; longer text wraps instead.
function capOf(column, cap) {
  if (column.width || !TEXT_KINDS.has(column.kind || "text")) {
    return null
  }
  const value = "max_width" in column ? column.max_width : cap
  return typeof value === "number" && value > 0 ? value : null
}

function minWidth(columns, selectable) {
  let total = 2 * PAD_X + (selectable ? 40 + GAP : 0) + GAP * Math.max(0, columns.length - 1)
  for (const column of columns) {
    const width = String(column.width || "1fr")
    const size = parseFloat(width) || 0
    total += width.endsWith("fr") ? size * MIN_FR_WIDTH : (width.endsWith("px") ? size : 0)
  }
  return Math.round(total)
}

// A header over a capped column wraps its label at the cap rather than
// clipping it, so a long label can't widen the column either.
function capped(cap, align) {
  if (!cap) {
    return {whiteSpace: "nowrap", overflow: "hidden"}
  }
  return {maxWidth: `${cap}px`, justifySelf: justify(align), textAlign: align, overflowWrap: "anywhere"}
}

function toneSx(tone) {
  if (["error", "warning", "success", "primary"].includes(tone)) {
    return {color: `${tone}.main`}
  }
  return {color: "text.secondary"}
}

function Chips({items, ctx}) {
  const {cls, text, size} = ctx
  return asList(items).map((item, index) => {
    if (isObject(item) && item.lock !== undefined) {
      return (
        <Tooltip key={index} title={item.title || text.set_in_code}>
          <Box component="span" className={cls("lock")} sx={{display: "inline-flex", alignItems: "center", gap: "3px", fontSize: "0.75rem", color: "text.secondary", whiteSpace: "nowrap", mr: 0.5, maxWidth: "100%", verticalAlign: "top"}}>
            <MIcon sx={{fontSize: 14, flex: "0 0 auto"}}>lock</MIcon>
            <Box component="span" sx={{...ONE_LINE, minWidth: 0}}>{item.lock}</Box>
          </Box>
        </Tooltip>
      )
    }
    if (isObject(item) && item.text !== undefined) {
      return <Box key={index} component="span" sx={{color: "text.secondary", mr: 0.5}}>{item.text}</Box>
    }
    const label = chipLabel(item)
    const tone = isObject(item) ? item.tone || "" : ""
    const chip = (
      <Chip
        key={index}
        label={label}
        size={size}
        variant={tone === "outlined" ? "outlined" : "filled"}
        className={`${cls("chip")}${tone ? ` ${cls(`chip-${tone}`)}` : ""}`}
        sx={{...(size === "small" ? {height: 22, fontSize: "0.75rem"} : {}), letterSpacing: "0.3px", mr: 0.5, my: "1px", maxWidth: "100%", ...(CHIP_TONES[tone] ?? CHIP_TONES[""])}}
      />
    )
    return isObject(item) && item.title ? <Tooltip key={index} title={item.title}>{chip}</Tooltip> : chip
  })
}

// A capped text block stops at the cap while its cell still fills the column,
// so bars and link targets keep the column's width.
function textSx(cap, align) {
  if (!cap) {
    return ONE_LINE
  }
  return {...WRAP, maxWidth: `${cap}px`, ...(align === "right" ? {ml: "auto"} : (align === "center" ? {mx: "auto"} : {}))}
}

function Lines({value, mono, align, cap, capAlign, ctx}) {
  const {cls} = ctx
  const main = isObject(value) ? (value.text ?? value.value ?? "") : value
  const secondary = isObject(value) ? value.secondary : null
  const style = isObject(value) && value.mono ? "mono" : (isObject(value) && value.code ? "code" : mono)
  const muted = isObject(value) && value.muted
  const badges = isObject(value) ? value.badges : null
  const title = isObject(value) ? value.title : undefined
  const content = (
    <Box sx={{minWidth: 0, flex: "1 1 auto", textAlign: align}}>
      <Box
        component="span"
        className={cls("main")}
        sx={{
          display: "block", ...textSx(cap, capAlign),
          color: isObject(value) && value.tone ? toneSx(value.tone).color : (muted ? "text.secondary" : "text.primary"),
          ...(style === "mono" || style === "code" ? {fontFamily: MONO, fontSize: "0.8125rem"} : {}),
        }}
      >
        {main === null || main === undefined || main === "" ? "-" : String(main)}
        {badges ? <Box component="span" sx={{display: "inline-block", ml: 1, maxWidth: "calc(100% - 8px)", verticalAlign: "top"}}><Chips items={badges} ctx={ctx}/></Box> : null}
      </Box>
      {isObject(value) && value.bar ? (
        <Box className={cls("bar")} sx={{height: 4, borderRadius: 2, mt: 0.5, overflow: "hidden", bgcolor: "action.selected"}}>
          <Box sx={{height: "100%", width: `${Math.round(Math.min(1, Math.max(0, value.bar.share || 0)) * 100)}%`, bgcolor: value.bar.tone === "error" ? "error.main" : (value.bar.tone === "warning" ? "warning.main" : "primary.main")}}/>
        </Box>
      ) : null}
      {secondary ? (
        <Box component="span" className={cls("secondary")} sx={{display: "block", fontSize: "0.75rem", letterSpacing: "0.4px", color: "text.secondary", ...textSx(cap, capAlign), ...(isObject(value) && value.mono_secondary ? {fontFamily: MONO} : {})}}>
          {secondary}
        </Box>
      ) : null}
    </Box>
  )
  const icon = isObject(value) ? value.icon : null
  const body = icon ? (
    <Box sx={{display: "flex", alignItems: "center", gap: 1.5, minWidth: 0, flex: "1 1 auto", opacity: muted ? 0.6 : 1}}>
      <MIcon sx={{fontSize: 20, color: "primary.main", flex: "0 0 auto"}}>{icon}</MIcon>
      {content}
    </Box>
  ) : content
  return title ? <Tooltip title={title} placement="bottom-start">{body}</Tooltip> : body
}

function ActionMenu({items, label, onAction, ctx}) {
  const {cls, size} = ctx
  const [anchor, setAnchor] = React.useState(null)
  if (!items.length) {
    return null
  }
  return (
    <>
      <IconButton
        size={size}
        aria-label={label}
        title={label}
        className={cls("table-menu")}
        onClick={(event) => { event.stopPropagation(); setAnchor(event.currentTarget) }}
        sx={{color: "text.secondary"}}
      >
        <MIcon sx={{fontSize: 20}}>more_vert</MIcon>
      </IconButton>
      <Menu
        anchorEl={anchor}
        open={Boolean(anchor)}
        onClose={() => setAnchor(null)}
        onClick={(event) => event.stopPropagation()}
        anchorOrigin={{vertical: "bottom", horizontal: "right"}}
        transformOrigin={{vertical: "top", horizontal: "right"}}
      >
        {items.map((item) => (
          <MenuItem
            key={item.action ?? item.label}
            disabled={Boolean(item.disabled)}
            className={`${cls("table-menu-item")} ${cls(`table-menu-item-${cssKey(item.action ?? item.label)}`)}`}
            onClick={() => { setAnchor(null); onAction(item.action ?? item.label) }}
          >
            {item.icon ? <ListItemIcon><MIcon fontSize="small">{item.icon}</MIcon></ListItemIcon> : null}
            <ListItemText>{item.label}</ListItemText>
          </MenuItem>
        ))}
      </Menu>
    </>
  )
}

/**
 * MUI's free-solo Autocomplete only turns typed text into a tag on an Enter
 * with its own keyCode. Phone keyboards may send Enter as keyCode 229 while
 * the typed word is still an open composition, or as an insertLineBreak
 * beforeinput, and many users leave the field without pressing Enter at all,
 * so those also commit the text. A composing Enter only marks a commit as
 * pending: the IME may still replace the pre-edit text with a converted
 * candidate, so the tag is taken from the field once the composition ends.
 * A keyCode 229 Enter outside a composition is Safari confirming an IME
 * candidate and is left alone.
 *
 * Every path goes through commit, which trims the text, skips blanks and
 * duplicates and updates valueRef synchronously, so two paths firing in the
 * same turn (a line break followed by blur) publish a tag only once.
 */
function TagsInput({value, options, disabled, size, placeholder, onChange}) {
  const [typed, setTyped] = React.useState("")
  const inputRef = React.useRef(null)
  const valueRef = React.useRef(value)
  const pendingRef = React.useRef(false)
  valueRef.current = value

  const commit = (text) => {
    pendingRef.current = false
    const tag = (text ?? "").trim()
    setTyped("")
    if (tag && !valueRef.current.includes(tag)) {
      const next = [...valueRef.current, tag]
      valueRef.current = next
      onChange(next)
    }
  }
  const commitRef = React.useRef(commit)
  commitRef.current = commit

  React.useEffect(() => {
    const input = inputRef.current
    if (!input) { return }
    const onBeforeInput = (event) => {
      if (event.inputType === "insertLineBreak" || event.inputType === "insertParagraph") {
        event.preventDefault()
        commitRef.current(input.value)
      }
    }
    const onCompositionEnd = () => {
      if (pendingRef.current) {
        commitRef.current(input.value)
      }
    }
    input.addEventListener("beforeinput", onBeforeInput)
    input.addEventListener("compositionend", onCompositionEnd)
    return () => {
      input.removeEventListener("beforeinput", onBeforeInput)
      input.removeEventListener("compositionend", onCompositionEnd)
    }
  }, [])

  return (
    <Autocomplete
      multiple
      freeSolo
      size={size}
      disableClearable
      options={options}
      value={value}
      disabled={disabled}
      inputValue={typed}
      onInputChange={(_event, next) => setTyped(next)}
      onChange={(_event, next, reason, details) => {
        if (reason === "createOption") {
          commit(details?.option)
        } else {
          valueRef.current = next
          onChange(next)
        }
      }}
      renderValue={(tags, getItemProps) => tags.map((tag, index) => {
        const {key, ...props} = getItemProps({index})
        return <Chip key={key} label={tag} size={size} {...props} sx={size === "small" ? {height: 22, fontSize: "0.75rem"} : {}}/>
      })}
      renderInput={(params) => (
        <TextField
          {...params}
          inputRef={inputRef}
          variant="standard"
          placeholder={placeholder}
          onBlur={(event) => commit(event.target.value)}
          onKeyDown={(event) => {
            const native = event.nativeEvent
            if (event.key === "Enter" && native.keyCode === 229 && native.isComposing) {
              event.preventDefault()
              pendingRef.current = true
            }
          }}
        />
      )}
    />
  )
}

function Cell({column, value, row, cap, emit, local, setLocal, ctx}) {
  const {cls, text, size, slots} = ctx
  const kind = column.kind || "text"
  const align = alignOf(column)
  const rowId = row.__key
  if (kind === "text" || kind === "number" || kind === "date") {
    if (kind === "number" && typeof value === "number") {
      value = value.toLocaleString()
    } else if (kind === "date" && typeof value === "string") {
      const time = Date.parse(value)
      // A date without a time parses as UTC midnight, so it is shown in UTC
      // too; in local time it would be the day before west of Greenwich.
      const timeZone = /^\d{4}-\d{2}-\d{2}$/.test(value) ? "UTC" : undefined
      value = Number.isNaN(time) ? value : new Date(time).toLocaleDateString(undefined, {day: "numeric", month: "short", year: "numeric", timeZone})
    }
    return <Lines value={value} align={align} mono={column.mono ? "mono" : null} cap={cap} capAlign={align} ctx={ctx}/>
  }
  if (kind === "chip") {
    return <Box sx={{display: "flex", flexWrap: "wrap", alignItems: "center", minWidth: 0}}><Chips items={value} ctx={ctx}/></Box>
  }
  if (kind === "icons") {
    return (
      <Box sx={{display: "flex", gap: "4px", alignItems: "center", justifyContent: align === "right" ? "flex-end" : "flex-start"}}>
        {asList(value).map((item, index) => {
          const spec = isObject(item) ? item : {icon: item}
          return (
            <Tooltip key={index} title={spec.title || ""}>
              <Box component="span" className={`${cls("table-icon")} ${cls(`table-icon-${cssKey(spec.icon)}`)}`} sx={{display: "inline-flex", alignItems: "center", gap: "4px", mr: spec.label !== undefined ? 1 : 0, fontSize: "0.8125rem", whiteSpace: "nowrap", ...(spec.tone ? toneSx(spec.tone) : {color: "text.secondary"}), opacity: spec.off ? 0.3 : 1}}>
                <MIcon sx={{fontSize: 18}}>{spec.icon}</MIcon>
                {spec.label !== undefined ? spec.label : null}
              </Box>
            </Tooltip>
          )
        })}
      </Box>
    )
  }
  if (kind === "person") {
    if (!value) {
      return null
    }
    const spec = isObject(value) ? value : {name: value}
    const color = spec.color || avatarColor(spec.name)
    const themed = AVATAR_COLORS.includes(color)
    return (
      <Box sx={{display: "flex", alignItems: "center", gap: 1.5, minWidth: 0}}>
        <Avatar sx={{width: 32, height: 32, fontSize: "0.8125rem", fontWeight: 500, color: themed ? `${color}.contrastText` : "common.white", bgcolor: themed ? `${color}.main` : color}}>
          {spec.initials || initials(spec.name)}
        </Avatar>
        <Lines value={{text: spec.name, secondary: spec.secondary}} cap={cap} capAlign={align} ctx={ctx}/>
      </Box>
    )
  }
  if (kind === "status") {
    const spec = isObject(value) ? value : {text: value}
    const dot = spec.tone === "error" ? "error.main" : (spec.tone === "warning" ? "warning.main" : "success.main")
    return (
      <Tooltip title={spec.title || ""}>
        <Box component="span" className={`${cls("status")}${spec.tone ? ` ${cls(`status-${spec.tone}`)}` : ""}`} sx={{display: "inline-flex", alignItems: "center", gap: "6px", fontSize: "0.875rem"}}>
          <Box component="span" sx={{width: 8, height: 8, borderRadius: "50%", bgcolor: dot, flex: "0 0 auto"}}/>
          {spec.text}
        </Box>
      </Tooltip>
    )
  }
  if (kind === "switch") {
    if (value === null || value === undefined) {
      return null
    }
    const spec = isObject(value) ? value : {value}
    const id = `${rowId}\u0000${column.key}`
    const checked = id in local ? local[id] : Boolean(spec.value)
    return (
      <Tooltip title={spec.title || ""}>
        <span>
          <Switch
            size={size}
            checked={checked}
            disabled={Boolean(spec.disabled)}
            slotProps={{input: {"aria-label": spec.label || column.label || column.key}}}
            onClick={(event) => event.stopPropagation()}
            onChange={(event) => {
              const next = event.target.checked
              setLocal({...local, [id]: next})
              emit({type: "edit", row: rowId, key: column.key, value: next})
            }}
          />
        </span>
      </Tooltip>
    )
  }
  if (kind === "tags") {
    const spec = isObject(value) ? value : {value: asList(value)}
    const id = `${rowId}\u0000${column.key}`
    const chosen = id in local ? local[id] : asList(spec.value)
    return (
      <Box sx={{minWidth: 0, width: "100%"}} onClick={(event) => event.stopPropagation()}>
        {asList(spec.fixed).length ? <Box sx={{mb: 0.5}}><Chips items={spec.fixed} ctx={ctx}/></Box> : null}
        <TagsInput
          value={chosen}
          options={asList(spec.options)}
          disabled={Boolean(spec.disabled)}
          size={size}
          placeholder={chosen.length ? "" : (spec.placeholder || text.tags_placeholder)}
          onChange={(next) => {
            setLocal({...local, [id]: next})
            emit({type: "edit", row: rowId, key: column.key, value: next})
          }}
        />
      </Box>
    )
  }
  if (kind === "button") {
    if (!value) {
      return null
    }
    const spec = isObject(value) ? value : {icon: value}
    return (
      <Tooltip title={spec.title || ""}>
        <span>
          <IconButton
            size={size}
            aria-label={spec.title || spec.action || spec.icon}
            disabled={Boolean(spec.disabled)}
            color={spec.color || "default"}
            className={`${cls("table-button")} ${cls(`table-button-${cssKey(spec.action ?? spec.icon)}`)}`}
            onClick={(event) => { event.stopPropagation(); emit({type: "action", row: rowId, action: spec.action ?? spec.icon}) }}
          >
            <MIcon sx={{fontSize: 20}}>{spec.icon}</MIcon>
          </IconButton>
        </span>
      </Tooltip>
    )
  }
  if (kind === "link") {
    const spec = isObject(value) ? value : {text: value}
    return (
      <Box
        component="button"
        type="button"
        className={cls("table-link")}
        title={spec.title}
        onClick={(event) => { event.stopPropagation(); emit({type: "action", row: rowId, action: spec.action ?? column.key}) }}
        sx={{all: "unset", cursor: "pointer", minWidth: 0, display: "block", width: "100%", borderRadius: 1, [`&:hover .${cls("main")}`]: {textDecoration: "underline"}, "&:focus-visible": {outline: "2px solid", outlineColor: "primary.main"}}}
      >
        <Lines value={{...spec, title: undefined}} mono={column.mono ? "mono" : null} cap={cap} capAlign={align} ctx={ctx}/>
      </Box>
    )
  }
  if (kind === "actions") {
    return <ActionMenu items={asList(value)} label={fill(text.row_actions, {label: row.__label})} onAction={(action) => emit({type: "action", row: rowId, action})} ctx={ctx}/>
  }
  if (kind === "slot") {
    const index = isObject(value) ? value.slot : undefined
    if (index === undefined) {
      return <Lines value={value} cap={cap} capAlign={align} ctx={ctx}/>
    }
    return (
      <Box sx={{minWidth: 0, width: "100%"}} onClick={(event) => event.stopPropagation()}>
        {slots[index] ?? null}
      </Box>
    )
  }
  return <Lines value={value} cap={cap} capAlign={align} ctx={ctx}/>
}

export function render({model}) {
  const [object] = model.useState("object")
  const rows = object || []
  const [allColumns] = model.useState("columns")
  const [rowKey] = model.useState("row_key")
  const [rowIds] = model.useState("_row_ids")
  const [labelKey] = model.useState("label_key")
  const [search, setSearch] = model.useState("search")
  const [searchable] = model.useState("searchable")
  const [sort, setSort] = model.useState("sort")
  const [page, setPage] = model.useState("page")
  const [pageSize] = model.useState("page_size")
  const [selectable] = model.useState("selectable")
  const [selection, setSelection] = model.useState("selection")
  const [clickable] = model.useState("clickable")
  const [rowClassName] = model.useState("row_class")
  const [variant] = model.useState("variant")
  const [density] = model.useState("density")
  const [size] = model.useState("size")
  const [loading] = model.useState("loading")
  const [localeText] = model.useState("locale_text")
  const [maxColumnWidth] = model.useState("max_column_width")
  const [sx] = model.useState("sx")
  const [query, setQuery] = React.useState(search)
  const root = React.useRef(null)
  const [width, setWidth] = React.useState(null)
  const [local, setLocal] = React.useState({})
  const slots = model.get_child("_slots")

  const prefix = model.esm_constants.class_prefix || "pmui"
  const cls = (name) => `${prefix}-${name}`
  const rowClass = rowClassName || cls("table-row")
  const text = localeText || {}
  const ctx = {cls, text, size, slots}
  const spacing = DENSITY[density] || DENSITY.standard

  const emit = (msg) => model.send_msg(msg)

  React.useEffect(() => {
    if (!root.current || typeof ResizeObserver === "undefined") {
      return undefined
    }
    const observer = new ResizeObserver(([entry]) => setWidth(entry.contentRect.width))
    observer.observe(root.current)
    return () => observer.disconnect()
  }, [])

  const columns = React.useMemo(() => allColumns.filter(
    (c) => !c.hide_below || width === null || width >= c.hide_below
  ).map((c) => ({...c, __cap: capOf(c, maxColumnWidth)})), [allColumns, width, maxColumnWidth])

  React.useEffect(() => setQuery(search), [search])
  // A fresh set of rows from Python replaces what was toggled here, and so
  // does a reset, which Python sends when it refuses an edit and the rows
  // stay the same.
  React.useEffect(() => setLocal({}), [rows])
  React.useEffect(() => {
    const onMsg = (msg) => {
      if (msg && msg.type === "reset") {
        setLocal({})
      }
    }
    model.on("msg:custom", onMsg)
    return () => model.off("msg:custom", onMsg)
  }, [])

  const keyed = React.useMemo(() => rows.map((row, index) => ({
    ...row,
    __key: rowIds[index],
    __label: labelKey === rowKey ? rowIds[index] : String(row[labelKey] ?? rowIds[index]),
  })), [rows, rowIds, rowKey, labelKey])

  const searchIndex = React.useMemo(() => {
    const searched = allColumns.filter((c) => c.searchable !== false)
    return keyed.map((row) => [...searched.map((c) => cellText(c, row[c.key])), row._search ?? ""].join("\u0001").toLowerCase())
  }, [keyed, allColumns])

  const visible = React.useMemo(() => {
    const terms = query.trim().toLowerCase().split(/\s+/).filter(Boolean)
    let kept = keyed.map((row, index) => ({row, index}))
    if (terms.length) {
      kept = kept.filter(({index}) => terms.every((term) => searchIndex[index].includes(term)))
    }
    if (sort && sort.length === 2) {
      const column = columns.find((c) => c.key === sort[0])
      if (column) {
        const sign = sort[1] === "desc" ? -1 : 1
        const values = new Map(kept.map(({row, index}) => [index, sortValue(column, row[column.key])]))
        kept = [...kept].sort((a, b) => {
          const va = values.get(a.index)
          const vb = values.get(b.index)
          const blankA = va === null || va === ""
          const blankB = vb === null || vb === ""
          if (blankA || blankB) {
            return blankA === blankB ? a.index - b.index : (blankA ? 1 : -1)
          }
          return sign * compare(va, vb) || a.index - b.index
        })
      }
    }
    return kept.map(({row}) => row)
  }, [keyed, searchIndex, query, sort, columns])

  // Rows the search hides, or that are gone from the rows, drop out of the
  // selection, so an action on the selection never reaches a row that can't
  // be seen.
  React.useEffect(() => {
    if (loading || !selection.length) {
      return
    }
    const kept = new Set(visible.map((row) => row.__key))
    const next = selection.filter((key) => kept.has(String(key)))
    if (next.length !== selection.length) {
      setSelection(next)
    }
  }, [visible, loading])

  const paged = Boolean(pageSize)
  const pages = paged ? Math.max(1, Math.ceil(visible.length / pageSize)) : 1
  const current = Math.min(page, pages - 1)
  const shown = paged ? visible.slice(current * pageSize, (current + 1) * pageSize) : visible
  const chosen = new Set(selection.map(String))
  const shownKeys = shown.map((row) => row.__key)
  const allShown = shownKeys.length > 0 && shownKeys.every((key) => chosen.has(key))
  const someShown = shownKeys.some((key) => chosen.has(key))

  React.useEffect(() => {
    if (current !== page) {
      setPage(current)
    }
  }, [current, page])

  const template = gridTemplate(columns, selectable)
  const rowSx = {
    display: "grid",
    gridTemplateColumns: template,
    columnGap: `${GAP}px`,
    alignItems: "center",
    px: `${PAD_X}px`,
    borderBottom: "1px solid",
    borderColor: "divider",
    minWidth: `${minWidth(columns, selectable)}px`,
    boxSizing: "border-box",
  }

  const toggleSort = (key) => {
    if (sort && sort[0] === key) {
      setSort(sort[1] === "asc" ? [key, "desc"] : [])
    } else {
      setSort([key, "asc"])
    }
  }

  const toggleRow = (key, on) => {
    const next = new Set(chosen)
    if (on) {
      next.add(key)
    } else {
      next.delete(key)
    }
    setSelection([...next])
  }

  const togglePage = (on) => {
    const next = new Set(chosen)
    for (const key of shownKeys) {
      if (on) {
        next.add(key)
      } else {
        next.delete(key)
      }
    }
    setSelection([...next])
  }

  const onQuery = (value) => {
    setQuery(value)
    setSearch(value)
    if (page !== 0) {
      setPage(0)
    }
  }

  const frame = variant === "outlined" ? {border: "1px solid", borderColor: "divider", borderRadius: 1, overflow: "hidden"} : (
    variant === "elevation" ? {bgcolor: "background.paper", boxShadow: 1, borderRadius: 1, overflow: "hidden"} : {}
  )

  let emptyText = text.empty
  if (query.trim() && keyed.length) {
    emptyText = fill(text.no_match, {query: query.trim()})
  } else if (loading && !keyed.length) {
    emptyText = text.loading
  }

  const pagerLabel = {first: text.first_page, last: text.last_page, next: text.next_page, previous: text.previous_page}

  return (
    <Box ref={root} role="table" aria-busy={loading ? "true" : undefined} className={cls("table")} sx={{width: "100%", boxSizing: "border-box", ...frame, fontSize: "0.875rem", lineHeight: 1.43, letterSpacing: "0.15px", color: "text.primary", position: "relative", ...sx}}>
      {searchable ? (
        <Box className={cls("table-search")} sx={{px: `${PAD_X}px`, py: 1, borderBottom: "1px solid", borderColor: "divider"}}>
          <TextField
            size={size}
            value={query}
            placeholder={text.search}
            onChange={(event) => onQuery(event.target.value)}
            sx={{width: "100%", maxWidth: 320}}
            slotProps={{htmlInput: {"aria-label": text.search}, input: {
              startAdornment: <InputAdornment position="start"><MIcon fontSize="small">search</MIcon></InputAdornment>,
              endAdornment: query ? (
                <InputAdornment position="end">
                  <IconButton size="small" aria-label={text.clear_search} onClick={() => onQuery("")}><MIcon fontSize="small">close</MIcon></IconButton>
                </InputAdornment>
              ) : null,
            }}}
          />
        </Box>
      ) : null}
      {model.get_child("toolbar")}
      <Box role="rowgroup" className={cls("table-body")} sx={{overflowX: "auto", overflowY: "hidden"}}>
        <Box role="row" className={cls("table-header")} sx={{...rowSx, py: selectable ? "4px" : spacing.header, fontWeight: 500, position: "relative"}}>
          {selectable ? (
            <Checkbox
              size={size}
              checked={allShown}
              indeterminate={someShown && !allShown}
              disabled={!shownKeys.length}
              slotProps={{input: {"aria-label": text.select_page}}}
              onChange={(event) => togglePage(event.target.checked)}
              sx={{p: "6px"}}
            />
          ) : null}
          {columns.map((column) => {
            const align = alignOf(column)
            const sortable = column.sortable ?? !INTERACTIVE.has(column.kind || "text")
            const active = sort && sort[0] === column.key
            return (
              <Box key={column.key} role="columnheader" aria-sort={sortable && column.label ? (active ? (sort[1] === "desc" ? "descending" : "ascending") : "none") : undefined} className={`${cls("table-head")} ${cls(`table-head-${cssKey(column.key)}`)}`} sx={{minWidth: 0, display: "flex", alignItems: "center", justifyContent: justify(align), minHeight: 24, ...capped(column.__cap, align)}}>
                {sortable && column.label ? (
                  <TableSortLabel
                    active={Boolean(active)}
                    direction={active ? sort[1] : "asc"}
                    onClick={() => toggleSort(column.key)}
                    sx={{flexDirection: align === "right" ? "row-reverse" : "row"}}
                  >
                    {column.label}
                  </TableSortLabel>
                ) : column.label}
              </Box>
            )
          })}
          {loading ? <LinearProgress className={cls("table-progress")} sx={{position: "absolute", left: 0, right: 0, bottom: 0, height: 2}}/> : null}
        </Box>
        {shown.length ? shown.map((row) => (
          <Box
            role="row"
            key={row.__key}
            className={`${rowClass} ${rowClass}-${cssKey(row.__key)}${chosen.has(row.__key) ? ` ${cls("selected")}` : ""}`}
            onClick={clickable ? () => emit({type: "click", row: row.__key}) : undefined}
            sx={{
              ...rowSx,
              py: spacing.row,
              ...(chosen.has(row.__key) ? {bgcolor: "action.selected"} : {}),
              ...(clickable ? {cursor: "pointer", "&:hover": {bgcolor: "action.hover"}} : {}),
            }}
          >
            {selectable ? (
              <Checkbox
                size={size}
                checked={chosen.has(row.__key)}
                slotProps={{input: {"aria-label": fill(text.select_row, {label: row.__label})}}}
                onClick={(event) => event.stopPropagation()}
                onChange={(event) => toggleRow(row.__key, event.target.checked)}
                sx={{p: "6px", my: "-6px"}}
              />
            ) : null}
            {columns.map((column) => {
              const value = row[column.key]
              const cap = column.kind === "slot" && isObject(value) && value.slot !== undefined ? null : column.__cap
              const align = alignOf(column)
              return (
                <Box key={column.key} role="cell" className={`${cls("cell")} ${cls(`cell-${cssKey(column.key)}`)}`} sx={{minWidth: 0, display: "flex", alignItems: "center", justifyContent: justify(align)}}>
                  <Cell column={column} value={value} row={row} cap={cap} emit={emit} local={local} setLocal={setLocal} ctx={ctx}/>
                </Box>
              )
            })}
          </Box>
        )) : (
          <Box className={cls("table-empty")} sx={{px: `${PAD_X}px`, py: "14px", color: "text.secondary"}}>
            {emptyText}
          </Box>
        )}
      </Box>
      {paged && visible.length > pageSize ? (
        <TablePagination
          component="div"
          className={cls("table-pager")}
          count={visible.length}
          page={current}
          rowsPerPage={pageSize}
          rowsPerPageOptions={[]}
          labelDisplayedRows={({from, to, count}) => fill(text.displayed_rows, {from, to, count})}
          getItemAriaLabel={(type) => pagerLabel[type]}
          onPageChange={(_event, next) => setPage(next)}
          sx={{borderBottom: "1px solid", borderColor: "divider"}}
        />
      ) : null}
      {model.get_child("footer")}
    </Box>
  )
}
