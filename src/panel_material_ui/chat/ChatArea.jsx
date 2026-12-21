import CircularProgress from "@mui/material/CircularProgress";
import Box from "@mui/material/Box";
import InputAdornment from "@mui/material/InputAdornment"
import IconButton from "@mui/material/IconButton"
import Icon from "@mui/material/Icon"
import ListItemIcon from "@mui/material/ListItemIcon"
import ListItemText from "@mui/material/ListItemText"
import Menu from "@mui/material/Menu"
import MenuItem from "@mui/material/MenuItem"
import Tooltip from "@mui/material/Tooltip"
import AddIcon from "@mui/icons-material/Add"
import EditIcon from "@mui/icons-material/Edit"
import ScheduleIcon from "@mui/icons-material/Schedule"
import SendIcon from "@mui/icons-material/Send"
import StopIcon from "@mui/icons-material/Stop"
import OutlinedInput from "@mui/material/OutlinedInput"
import {alpha, styled} from "@mui/material/styles"
import Chip from "@mui/material/Chip"
import Typography from "@mui/material/Typography"
import CloseIcon from "@mui/icons-material/Close"
import AttachFileIcon from "@mui/icons-material/AttachFile"
import TextareaAutosize from "@mui/material/TextareaAutosize"
import {isFileAccepted, processFilesChunked, apply_flex, render_icon_text, render_icon_text_as_string, waitForRef} from "./utils"

// Map MIME types to Material Icons
const mimeTypeIcons = {
  // Images
  "image/": "image",
  "image/jpeg": "image",
  "image/png": "image",
  "image/gif": "gif_box",
  "image/svg+xml": "image",
  "image/webp": "image",

  // Documents
  "application/pdf": "picture_as_pdf",
  "application/msword": "description",
  "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "description",
  "application/vnd.ms-excel": "table_chart",
  "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": "table_chart",
  "application/vnd.ms-powerpoint": "slideshow",
  "application/vnd.openxmlformats-officedocument.presentationml.presentation": "slideshow",

  // Text
  "text/": "article",
  "text/plain": "article",
  "text/html": "html",
  "text/css": "css",
  "text/javascript": "javascript",
  "text/csv": "table_chart",
  "text/markdown": "article",

  // Audio
  "audio/": "audio_file",
  "audio/mpeg": "audio_file",
  "audio/wav": "audio_file",
  "audio/ogg": "audio_file",

  // Video
  "video/": "video_file",
  "video/mp4": "video_file",
  "video/webm": "video_file",
  "video/ogg": "video_file",

  // Archives
  "application/zip": "folder_zip",
  "application/x-rar-compressed": "folder_zip",
  "application/x-7z-compressed": "folder_zip",
  "application/x-tar": "folder_zip",
  "application/gzip": "folder_zip",

  // Code
  "application/json": "code",
  "application/xml": "code",
  "text/xml": "code",

  // Default
  default: "insert_drive_file"
};

// Keyed by the Bokeh model so the history outlives re-renders of the view.
const histories = new WeakMap()

function getHistory(model) {
  let history = histories.get(model)
  if (history === undefined) {
    history = {entries: [], index: null}
    histories.set(model, history)
  }
  return history
}

const SpinningStopIcon = (props) => {
  return (
    <Box sx={{position: "relative", display: "inline-block", width: 40, height: 40}}>
      {/* Spinning Circular Arc */}
      <CircularProgress
        size={40}
        thickness={4}
        sx={{
          color: `${props.color}.main`,
          animationDuration: "1s",
          strokeLinecap: "round", // Makes the arc smoother
        }}
        value={props.progress}
        variant={props.progress == null ? "indeterminate" : "determinate"}
      />
      {/* Centered Stop Icon */}
      <Box
        sx={{
          position: "absolute",
          top: "50%",
          left: "50%",
          transform: "translate(-50%, -50%)",
          backgroundColor: "background.paper",
          borderRadius: "50%",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          width: 25,
          height: 25,
        }}
      >
        <StopIcon color={props.color} sx={{fontSize: 24}} />
      </Box>
    </Box>
  );
};

const HiddenFileInput = styled("input")({
  clip: "rect(0 0 0 0)",
  clipPath: "inset(50%)",
  height: "100%",
  overflow: "hidden",
  position: "absolute",
  bottom: 0,
  left: 0,
  whiteSpace: "nowrap",
  width: "100%",
  opacity: 0,
  cursor: "pointer",
  zIndex: 1,
})

// Format bytes for display
function formatBytes(bytes) {
  if (bytes === 0) { return "0 B" }
  const k = 1024
  const sizes = ["B", "KB", "MB", "GB"]
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return `${parseFloat((bytes / k**i).toFixed(2))} ${sizes[i]}`
}

const CustomInput = React.forwardRef(({filePreview, footerObjects, ...props}, ref) => {
  const inputRef = React.useRef(null);
  React.useImperativeHandle(ref, () => ({
    focus: () => inputRef?.current?.focus(),
    blur: () => inputRef?.current?.blur(),
    value: inputRef?.current?.value,
  }));

  return (
    <Box sx={{alignSelf: "center", width: "100%"}}>
      {filePreview}
      <TextareaAutosize
        ref={inputRef}
        {...props}
        style={{
          ...props.style,
          border: "none",
          outline: "none",
          resize: "none",
          background: "transparent",
          fontFamily: "inherit",
          fontSize: "inherit",
          lineHeight: "inherit",
          width: "100%",
          boxSizing: "border-box",
          paddingTop: "0.5rem",
          paddingBottom: "0.5rem",
        }}
      />
      {footerObjects && footerObjects.length > 0 && (
        <Box
          sx={{
            display: "flex",
            flexDirection: "row",
            flexWrap: "nowrap",
            gap: 1,
            pt: 0,
            pb: 0,
            mb: -1,
            alignItems: "center",
            width: "100%",
            maxWidth: "calc(100% - 16px)",
            overflowX: "auto",
            "&::-webkit-scrollbar": {
              height: "1px",
            },
            "&::-webkit-scrollbar-track": {
              backgroundColor: "transparent",
            },
            "&::-webkit-scrollbar-thumb": {
              backgroundColor: "rgba(0,0,0,0.2)",
              borderRadius: "1px",
            },
          }}
        >
          {footerObjects}
        </Box>
      )}
    </Box>
  );
});

export function render({model, view}) {
  const [accept] = model.useState("accept")
  const [actions] = model.useState("actions")
  const [autogrow] = model.useState("auto_grow")
  const [color] = model.useState("color")
  const [disabled] = model.useState("disabled")
  const [disabled_enter] = model.useState("disabled_enter")
  const [enable_upload] = model.useState("enable_upload")
  const [enter_key_hint] = model.useState("enter_key_hint")
  const [enter_sends] = model.useState("enter_sends")
  const [error_state] = model.useState("error_state")
  const [loading, setLoading] = model.useState("loading")
  const [max_rows] = model.useState("max_rows")
  const [label] = model.useState("label")
  const [placeholder] = model.useState("placeholder")
  const [queued] = model.useState("queued")
  const [rows] = model.useState("rows")
  const [send_while_loading] = model.useState("send_while_loading")
  const [sx] = model.useState("sx")
  const [value_input, setValueInput] = model.useState("value_input")
  const [variant] = model.useState("variant")
  const [isDragOver, setIsDragOver] = React.useState(false)
  // The queued message taken out of the queue into the input for editing
  const [editing, setEditing] = React.useState(null)
  const fileInputRef = React.useRef(null)
  const footer_objects = model.get_child("footer_objects")
  const history = getHistory(view.model)

  // placeholder is a string-only DOM attribute, so icon tokens are stripped
  const placeholder_text = render_icon_text_as_string(placeholder)

  const [progress, setProgress] = React.useState(undefined)
  const [upload_error, setUploadError] = React.useState(null)
  const [file_data, setFileData] = React.useState([])
  const [pending_uploads, setPendingUploads] = model.useState("pending_uploads")
  const upload_ref = React.useRef(null)
  const file_data_ref = React.useRef(file_data)

  // Keep ref and pending_uploads in sync with state
  React.useEffect(() => {
    file_data_ref.current = file_data
    setPendingUploads(file_data.length)
    setUploadError(null)
  }, [file_data])

  const focusInput = () => {
    // Defer focus to next frame so React re-renders (e.g. disabled state) complete first.
    setTimeout(() => {
      view.container.querySelector("textarea")?.focus({preventScroll: true})
    }, 0)
  }

  React.useEffect(() => {
    const onMsg = (msg) => {
      if (msg.status === "finished" || msg.status === "error") {
        upload_ref.current = msg
      } else if (msg.type === "sync") {
        // Programmatically trigger file sync using ref to get current file_data
        syncFilesFromRef()
      } else if (msg.type === "focus") {
        focusInput()
      } else if (msg.type === "dequeued") {
        // If the queue was sent before the message could be taken out,
        // the input keeps a copy of it to send as a new message.
        setEditing((current) => (
          current?.id !== msg.id ? current : msg.state === "editing" ? {...current, confirmed: true} : null
        ))
      }
    }
    const onUpdateLayout = () => {
      model.footer_objects.map((object) => {
        apply_flex(view.get_child_view(object), "row")
      })
    }
    // If there is an input event in progress when the component is
    // removed, release the waitForRef handlers that depend on it.
    const onRemove = () => { upload_ref.current = {status: "removed"} }
    model.on("msg:custom", onMsg)
    model.on("lifecycle:update_layout", onUpdateLayout)
    // Children mounting clear parent_style before this passive effect registers
    onUpdateLayout()
    model.on("remove", onRemove)
    return () => {
      model.off("msg:custom", onMsg)
      model.off("lifecycle:update_layout", onUpdateLayout)
      model.off("remove", onRemove)
    }
  }, [])

  const isSendEvent = (event) => {
    return (event.key === "Enter") && (
      (enter_sends && (!(event.ctrlKey || event.shiftKey))) ||
        (!enter_sends && (event.ctrlKey || event.shiftKey))
    )
  }

  let props = {sx: {width: "100%", height: "100%", ...sx}}
  if (autogrow) {
    props = {minRows: rows}
  } else {
    props = {rows}
  }

  // Version that reads from ref (for use in msg:custom handler to avoid stale closure)
  const syncFilesFromRef = async () => {
    const currentFiles = file_data_ref.current
    if (currentFiles.length) {
      let validFiles = currentFiles
      if (accept) {
        validFiles = Array.from(currentFiles).filter(file => isFileAccepted(file, accept))
      }
      try {
        await processFilesChunked(
          validFiles,
          model,
          model.max_file_size,
          model.max_total_file_size,
          model.chunk_size || 10 * 1024 * 1024,
          setProgress,
          upload_ref
        )
      } catch (error) {
        setProgress(undefined)
        setUploadError(error.message)
        return
      }
      setFileData([])
      file_data_ref.current = []
      setProgress(undefined)
    }
  }

  const send = async () => {
    if (disabled || (editing && !(value_input ?? "").trim() && !file_data.length)) {
      return
    }
    if (file_data.length) {
      let validFiles = file_data
      if (accept) {
        validFiles = Array.from(file_data).filter(file => isFileAccepted(file, accept))
      }
      setUploadError(null)
      try {
        await processFilesChunked(
          validFiles,
          model,
          model.max_file_size,
          model.max_total_file_size,
          model.chunk_size || 10 * 1024 * 1024,
          setProgress,
          upload_ref
        )
      } catch (error) {
        // Keep the text and attachments so the message can be sent again
        setProgress(undefined)
        setUploadError(error.message)
        return
      }
    }
    const previous = editing
    const requeue = editing?.id
    setEditing(null)
    const sent = value_input ?? ""
    const edited = editing ? history.entries.lastIndexOf(editing.text) : -1
    if (sent.trim() && edited !== -1) {
      history.entries[edited] = sent
    } else if (sent.trim() && sent !== history.entries.at(-1)) {
      history.entries.push(sent)
    }
    history.index = null
    upload_ref.current = null
    model.send_msg(requeue ? {type: "input", value: sent, requeue} : {type: "input", value: sent})
    const reply = await waitForRef(upload_ref)
    if (reply?.status === "error") {
      // The message was declined, keep the draft so it can be sent again
      setEditing(previous)
      setProgress(undefined)
      setUploadError(reply.error)
      return
    }
    setFileData([])
    file_data_ref.current = []
    // Only clear what was sent, text typed while waiting is the next message
    setValueInput((current) => (current ?? "").startsWith(sent) ? (current ?? "").slice(sent.length) : current)
    setProgress(undefined)
  }

  const recall = (index) => {
    history.index = index
    setValueInput(index === null ? "" : history.entries[index])
  }

  const pending = (queued ?? []).filter((entry) => entry.id !== editing?.id)

  const restoreQueued = () => {
    model.send_msg({type: "queue", action: "restore", id: editing.id})
    setEditing(null)
    setValueInput("")
  }

  const editQueued = (entry) => {
    if (editing) {
      model.send_msg({type: "queue", action: "restore", id: editing.id})
    }
    history.index = null
    setEditing({id: entry.id, text: entry.text, attachments: entry.attachments, confirmed: false})
    setValueInput(entry.text)
    model.send_msg({type: "queue", action: "dequeue", id: entry.id})
    focusInput()
  }

  const navigateHistory = (event) => {
    const up = event.key === "ArrowUp"
    if (
      (!up && event.key !== "ArrowDown") || event.nativeEvent.isComposing ||
      event.shiftKey || event.ctrlKey || event.altKey || event.metaKey
    ) {
      return
    }
    const {value, selectionStart, selectionEnd} = event.currentTarget
    if (selectionStart !== selectionEnd || editing) {
      return
    }
    // Arrows move the caret between lines unless it is on the first or last line
    if (up ? value.slice(0, selectionStart).includes("\n") : value.slice(selectionEnd).includes("\n")) {
      return
    }
    const {entries} = history
    const index = value === "" ? null : history.index
    const unchanged = index !== null && value === entries[index]
    if (up && value === "" && pending.length) {
      editQueued(pending.at(-1))
    } else if (up && value === "" && entries.length) {
      recall(entries.length - 1)
    } else if (up && unchanged && index > 0) {
      recall(index - 1)
    } else if (!up && unchanged) {
      recall(index + 1 < entries.length ? index + 1 : null)
    } else {
      return
    }
    event.preventDefault()
  }

  const stop = () => {
    model.send_msg({type: "action", action: "stop"})
  }

  const handleDragEnter = (e) => {
    e.preventDefault()
    e.stopPropagation()
    if (e.dataTransfer.types && e.dataTransfer.types.includes("Files")) {
      setIsDragOver(true)
    }
  }

  const handleDragLeave = (e) => {
    e.preventDefault()
    e.stopPropagation()
    setIsDragOver(false)
  }

  const handleDragOver = (e) => {
    e.preventDefault()
    e.stopPropagation()
    if (e.dataTransfer.types && e.dataTransfer.types.includes("Files")) {
      e.dataTransfer.dropEffect = "copy"
    } else {
      e.dataTransfer.dropEffect = "none"
    }
  }

  const handleDrop = (e) => {
    e.preventDefault()
    e.stopPropagation()
    setIsDragOver(false)

    if (disabled) { return }

    const files = Array.from(e.dataTransfer.files)
    let validFiles = files
    if (accept) {
      validFiles = files.filter(file => isFileAccepted(file, accept))
    }
    const newFiles = [...file_data, ...validFiles]
    setFileData(newFiles)
    file_data_ref.current = newFiles
  }

  const removeFile = (index) => {
    const newFiles = [...file_data]
    newFiles.splice(index, 1)
    setFileData(newFiles)
    file_data_ref.current = newFiles
  }

  const FilePreview = () => (
    <Box
      sx={{
        display: "flex",
        flexWrap: "wrap",
        gap: 0.5,
        p: 1,
        pb: 0.5,
        width: "100%",
        minHeight: "32px",
        maxHeight: "60px",
        overflowY: "auto",
        alignItems: "center",
        borderBottom: 1,
        borderColor: "divider",
        backgroundColor: "background.paper",
      }}
    >
      {file_data.map((file, index) => (
        <Chip
          key={`${file.name}-${index}`}
          icon={
            <Icon>
              {Object.entries(mimeTypeIcons).find(([type, icon]) =>
                file.type.startsWith(type))?.[1] || mimeTypeIcons.default
              }
            </Icon>
          }
          label={
            <Typography variant="caption" noWrap sx={{maxWidth: "150px"}}>
              {file.name} ({formatBytes(file.size)})
            </Typography>
          }
          onDelete={() => removeFile(index)}
          deleteIcon={<CloseIcon />}
          size="small"
          color={color}
          variant="outlined"
          sx={{height: "24px", mb: "8px"}}
        />
      ))}
    </Box>
  )

  const inputRef = React.useRef(null);

  // Auto-focus the textarea on mount unless the user already focused something else.
  React.useEffect(() => {
    if (!document.activeElement || document.activeElement === document.body) {
      focusInput()
    }
  }, [])

  // Focus the textarea when loading transitions from true → false
  // (i.e. when the callback finishes). This runs entirely on the frontend,
  // avoiding Python→JS message timing issues.
  const prevLoadingRef = React.useRef(loading);
  React.useEffect(() => {
    if (prevLoadingRef.current && !loading) {
      focusInput()
    }
    prevLoadingRef.current = loading;
  }, [loading])

  const [menuAnchor, setMenuAnchor] = React.useState(null)
  const closeMenu = () => setMenuAnchor(null)
  const action_names = Object.keys(actions)
  const busy = disabled_enter || loading || progress !== undefined
  const empty = !value_input?.trim() && file_data.length === 0
  const smallIcon = {fontSize: 16}

  const queuedMessages = (pending.length > 0 || editing) && (
    <Box sx={{display: "flex", flexDirection: "column", alignItems: "flex-end", gap: 0.5}}>
      {pending.map((entry) => (
        <Chip
          key={entry.id}
          className="queued-message"
          icon={<ScheduleIcon/>}
          size="small"
          variant="outlined"
          label={
            <Box sx={{display: "flex", alignItems: "center", gap: 0.5, minWidth: 0}}>
              <Typography variant="body2" noWrap>{entry.text}</Typography>
              {entry.attachments > 0 && <AttachFileIcon sx={smallIcon}/>}
              <IconButton
                aria-label="Edit queued message"
                disabled={disabled || (!editing && (value_input ?? "") !== "")}
                onClick={() => editQueued(entry)}
                size="small"
                sx={{p: 0.25}}
              >
                <EditIcon sx={smallIcon}/>
              </IconButton>
              <IconButton
                aria-label="Remove queued message"
                disabled={disabled}
                onClick={() => model.send_msg({type: "queue", action: "remove", id: entry.id})}
                size="small"
                sx={{p: 0.25, mr: -0.5}}
              >
                <CloseIcon sx={smallIcon}/>
              </IconButton>
            </Box>
          }
          sx={{opacity: 0.7, maxWidth: "100%", "& .MuiChip-label": {minWidth: 0}}}
        />
      ))}
      {editing && (
        <Box
          className="queued-editing"
          sx={{display: "flex", alignItems: "center", gap: 0.5, alignSelf: "flex-start", color: "text.secondary"}}
        >
          <EditIcon sx={smallIcon}/>
          <Typography variant="caption">Editing queued message</Typography>
          {editing.attachments > 0 && <AttachFileIcon sx={smallIcon}/>}
          <Tooltip title="Put it back in the queue (Esc)" disableInteractive>
            <IconButton aria-label="Cancel editing" onClick={restoreQueued} size="small" sx={{p: 0.25}}>
              <CloseIcon sx={smallIcon}/>
            </IconButton>
          </Tooltip>
        </Box>
      )}
    </Box>
  )

  let startAdornment = null
  if (action_names.length > 0) {
    startAdornment = (
      <InputAdornment position="start" sx={{mr: "4px", alignSelf: "center", height: "auto", maxHeight: "none"}}>
        <IconButton
          aria-label="Actions"
          aria-haspopup="menu"
          aria-expanded={Boolean(menuAnchor)}
          color={color}
          disabled={disabled}
          onClick={(event) => setMenuAnchor(event.currentTarget)}
        >
          <AddIcon />
        </IconButton>
        <Menu
          anchorEl={menuAnchor}
          open={Boolean(menuAnchor)}
          onClose={closeMenu}
          anchorOrigin={{vertical: "top", horizontal: "left"}}
          transformOrigin={{vertical: "bottom", horizontal: "left"}}
          slotProps={{paper: {sx: {minWidth: 180}}}}
        >
          {enable_upload && (
            <MenuItem onClick={() => { closeMenu(); fileInputRef.current?.click() }}>
              <ListItemIcon><AttachFileIcon fontSize="small" /></ListItemIcon>
              <ListItemText>Attach files</ListItemText>
            </MenuItem>
          )}
          {action_names.map((action) => (
            <MenuItem key={action} onClick={() => { closeMenu(); model.send_msg({type: "action", action}) }}>
              <ListItemIcon><Icon fontSize="small">{actions[action].icon}</Icon></ListItemIcon>
              <ListItemText>{render_icon_text(actions[action].label || action)}</ListItemText>
            </MenuItem>
          ))}
        </Menu>
      </InputAdornment>
    )
  } else if (enable_upload) {
    startAdornment = (
      <InputAdornment position="start" sx={{mr: "4px", alignSelf: "center", height: "auto", maxHeight: "none"}}>
        <Tooltip title="Attach files" disableInteractive>
          <span>
            <IconButton aria-label="Attach files" color={color} disabled={disabled} onClick={() => fileInputRef.current?.click()}>
              <AttachFileIcon />
            </IconButton>
          </span>
        </Tooltip>
      </InputAdornment>
    )
  }

  return (
    <Box
      sx={{
        display: "flex",
        flexDirection: "column",
        width: "100%",
        height: "100%",
        gap: 1,
      }}
    >
      {queuedMessages}
      <Box
        sx={{
          position: "relative",
          width: "100%",
          height: "100%",
        }}
        onDragEnter={handleDragEnter}
        onDragLeave={handleDragLeave}
        onDragOver={handleDragOver}
        onDrop={handleDrop}
      >
        {isDragOver && (
          <Box
            sx={(theme) => ({
              position: "absolute",
              inset: 0,
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              bgcolor: alpha(theme.palette.background.paper, 0.9),
              border: "2px dashed",
              borderColor: `${color}.main`,
              borderRadius: 1,
              color: `${color}.main`,
              pointerEvents: "none",
              zIndex: 2,
            })}
          >
            <Typography variant="body2" sx={{fontWeight: 500}}>Drop files to attach</Typography>
          </Box>
        )}
        {enable_upload && (
          <HiddenFileInput
            ref={fileInputRef}
            type="file"
            multiple
            accept={accept}
            onChange={(event) => {
              if (event.target.files && event.target.files.length > 0) {
                const files = Array.from(event.target.files)
                let validFiles = files
                if (accept) {
                  validFiles = files.filter(file => isFileAccepted(file, accept))
                }
                const newFiles = [...file_data, ...validFiles]
                setFileData(newFiles)
                file_data_ref.current = newFiles
              }
            }}
          />
        )}
        <OutlinedInput
          multiline
          color={color}
          disabled={disabled}
          inputComponent={CustomInput}
          value={value_input}
          slotProps={{
            root: {
              ref: inputRef,
              onChange: (event) => setValueInput(event.target.value),
              onKeyDown: (event) => {
                if (event.key === "Escape" && editing) {
                  event.preventDefault()
                  restoreQueued()
                } else if (isSendEvent(event)) {
                  event.preventDefault()
                  // While sending is disabled the text stays in the input to send later.
                  if (!disabled_enter) {
                    send()
                  }
                }
              },
              value: value_input,
            },
            input: {
              filePreview: (enable_upload && file_data.length > 0) ? <FilePreview /> : null,
              footerObjects: footer_objects.map((object, index) => {
                apply_flex(view.get_child_view(model.footer_objects[index]), "row")
                return object
              }),
              enterKeyHint: enter_key_hint ?? undefined,
              maxRows: max_rows,
              onKeyDown: navigateHistory,
              placeholder: placeholder_text,
              ...props,
            }
          }}
          placeholder={placeholder_text}
          startAdornment={startAdornment}
          endAdornment={
            <InputAdornment position="end" sx={{mb: "2px", ml: "-4px", alignSelf: "center", height: "auto", maxHeight: "none"}}>
              {loading && send_while_loading && (
                <IconButton aria-label="Queue message" color={color} disabled={disabled || empty} onClick={send}>
                  <SendIcon/>
                </IconButton>
              )}
              <IconButton
                aria-label={busy ? "Stop" : "Send message"}
                color={color}
                disabled={disabled || (!busy && empty)}
                onClick={() => (disabled_enter || loading) ? stop() : send()}
              >
                {busy ? <SpinningStopIcon color={color} progress={progress}/> : <SendIcon/>}
              </IconButton>
            </InputAdornment>
          }
          error={error_state || upload_error !== null}
          label={render_icon_text_as_string(label)}
          variant={variant}
          fullWidth
          sx={{
            ...props.sx,
            // Without a button on the left the text is inset as far as the
            // send icon is from the right edge (8px here plus the button's 8px).
            p: startAdornment ? "8px" : "8px 8px 8px 16px",
            alignItems: "end",
            position: "relative",
            zIndex: 0,
            width: "100%",
          }}
        />
      </Box>
      {upload_error !== null && (
        <Typography role="alert" variant="caption" color="error" sx={{px: 1}}>
          {upload_error}
        </Typography>
      )}
    </Box>
  )
}
