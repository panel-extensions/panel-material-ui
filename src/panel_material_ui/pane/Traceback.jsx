import Alert from "@mui/material/Alert"
import AlertTitle from "@mui/material/AlertTitle"
import Box from "@mui/material/Box"
import Button from "@mui/material/Button"
import Collapse from "@mui/material/Collapse"
import IconButton from "@mui/material/IconButton"
import Tooltip from "@mui/material/Tooltip"
import CheckIcon from "@mui/icons-material/Check"
import CloseIcon from "@mui/icons-material/Close"
import ContentCopyIcon from "@mui/icons-material/ContentCopy"

function copy_text(text) {
  if (navigator.clipboard && window.isSecureContext) {
    return navigator.clipboard.writeText(text)
  }
  // navigator.clipboard only exists in secure contexts, e.g. not when
  // the app is served over plain http from another machine.
  const area = document.createElement("textarea")
  area.value = text
  area.style.position = "fixed"
  area.style.opacity = "0"
  document.body.appendChild(area)
  area.select()
  try {
    document.execCommand("copy")
  } finally {
    document.body.removeChild(area)
  }
  return Promise.resolve()
}

export function render({model}) {
  const [closeable] = model.useState("closeable")
  const [closed, setClosed] = model.useState("closed")
  const [copy_button] = model.useState("copy_button")
  const [expanded, setExpanded] = model.useState("expanded")
  const [message] = model.useState("message")
  const [severity] = model.useState("severity")
  const [summary] = model.useState("_summary")
  const [sx] = model.useState("sx")
  const [title] = model.useState("_title")
  const [traceback] = model.useState("_traceback")
  const [variant] = model.useState("variant")
  const [copied, setCopied] = React.useState(false)

  React.useEffect(() => {
    if (!copied) {
      return
    }
    const timeout = setTimeout(() => setCopied(false), 2000)
    return () => clearTimeout(timeout)
  }, [copied])

  const onCopy = () => {
    const text = [title, summary, message, traceback].filter(Boolean).join("\n\n")
    copy_text(text).then(() => setCopied(true)).catch((err) => console.error("Failed to copy to clipboard:", err))
  }

  const actions = (
    <Box sx={{display: "flex", alignItems: "center", gap: 0.5}}>
      {traceback && (
        <Button
          aria-expanded={expanded}
          color="inherit"
          onClick={() => setExpanded(!expanded)}
          size="small"
        >
          {expanded ? "Hide" : "Details"}
        </Button>
      )}
      {copy_button && (
        <Tooltip title={copied ? "Copied" : "Copy error"}>
          <IconButton aria-label="Copy error" color="inherit" onClick={onCopy} size="small">
            {copied ? <CheckIcon fontSize="small" /> : <ContentCopyIcon fontSize="small" />}
          </IconButton>
        </Tooltip>
      )}
      {closeable && (
        <IconButton aria-label="Close" color="inherit" onClick={() => setClosed(true)} size="small">
          <CloseIcon fontSize="small" />
        </IconButton>
      )}
    </Box>
  )

  const mono = {
    fontFamily: "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace",
    fontSize: "0.8125rem",
  }

  return (
    <Collapse in={!closed}>
      <Alert
        action={actions}
        severity={severity}
        variant={variant}
        sx={{
          "& .MuiAlert-message": {flexGrow: 1, minWidth: 0, overflow: "hidden"},
          "& .MuiAlert-action": {alignItems: "flex-start", paddingTop: "2px"},
          ...sx
        }}
      >
        {title && <AlertTitle sx={{overflowWrap: "anywhere"}}>{title}</AlertTitle>}
        {summary && (
          <Box className="traceback-summary" sx={{...mono, overflowWrap: "anywhere", whiteSpace: "pre-wrap"}}>
            {summary}
          </Box>
        )}
        {message && (
          <Box className="traceback-message" sx={{mt: summary ? 0.5 : 0, overflowWrap: "anywhere", whiteSpace: "pre-wrap"}}>
            {message}
          </Box>
        )}
        {traceback && (
          <Collapse in={expanded} unmountOnExit>
            <Box
              component="pre"
              className="traceback-content"
              sx={(theme) => ({
                ...mono,
                bgcolor: variant === "filled" ? "rgba(0, 0, 0, 0.16)" : theme.palette.action.hover,
                borderRadius: 1,
                lineHeight: 1.5,
                m: 0,
                mt: 1,
                maxHeight: "24em",
                overflow: "auto",
                p: 1.5,
                whiteSpace: "pre",
              })}
            >
              {traceback}
            </Box>
          </Collapse>
        )}
      </Alert>
    </Collapse>
  )
}
