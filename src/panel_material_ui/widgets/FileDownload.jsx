import Button from "@mui/material/Button"
import CircularProgress from "@mui/material/CircularProgress"
import FileDownloadIcon from "@mui/icons-material/FileDownload"
import {useTheme} from "@mui/material/styles"
import {render_icon, render_icon_text, useAria} from "./utils"

const FILE_DOWNLOAD_BUTTON_SX = {
  cursor: "var(--pmui-filedownload-cursor, pointer)",
  "&.MuiButton-sizeSmall": {py: "6px"}
}

function dataURItoBlob(dataURI) {
  const byteString = atob(dataURI.split(",")[1])
  const mimeString = dataURI.split(",")[0].split(":")[1].split(";")[0]
  const ab = new ArrayBuffer(byteString.length)
  const ia = new Uint8Array(ab)
  for (let i = 0; i < byteString.length; i++) {
    ia[i] = byteString.charCodeAt(i)
  }
  const bb = new Blob([ab], {type: mimeString})
  return bb
}

// Panel provides either a data URI or, in Pyodide, the raw bytes and MIME type.
function toBlob(data, fileBytes) {
  if (data) {
    return dataURItoBlob(data)
  }
  if (fileBytes) {
    const [bytes, type] = fileBytes
    return new Blob([bytes], {type})
  }
  return null
}

export function render(props, ref) {
  const {data, el, model, view, ...other} = props
  const aria = useAria(model)
  const [auto] = model.useState("auto")
  const [color] = model.useState("color")
  const [disabled] = model.useState("disabled")
  const [disableElevation] = model.useState("disable_elevation")
  const [embed] = model.useState("embed")
  const [end_icon] = model.useState("end_icon")
  const [filename] = model.useState("filename")
  const [file_data] = model.useState("data")
  const [file_bytes] = model.useState("_file_bytes")
  const [icon] = model.useState("icon")
  const [icon_size] = model.useState("icon_size")
  const [label] = model.useState("label")
  const [loading] = model.useState("loading")
  const [size] = model.useState("size")
  const [sx] = model.useState("sx")
  const [variant] = model.useState("variant")
  const [_syncing] = model.useState("_syncing")

  const linkClick = React.useRef(false)
  const linkRef = React.useRef(null)
  const theme = useTheme()
  const buttonSx = React.useMemo(
    () => (sx ? [FILE_DOWNLOAD_BUTTON_SX, sx] : FILE_DOWNLOAD_BUTTON_SX),
    [sx]
  )

  if (ref == null || (Object.entries(ref).length === 0 && ref.constructor === Object)) {
    ref = React.useRef(null)
  }
  React.useEffect(() => {
    const focus_cb = () => ref.current?.focus()
    model.on("msg:custom", focus_cb)
    return () => model.off("msg:custom", focus_cb)
  }, [])

  const href = React.useMemo(() => {
    const blob = toBlob(file_data, file_bytes)
    return blob ? URL.createObjectURL(blob) : null
  }, [file_data, file_bytes])
  React.useEffect(() => () => href && URL.revokeObjectURL(href), [href])

  const downloadFile = () => {
    const blob = toBlob(model.data, model._file_bytes)
    if (!blob) {
      return
    }
    const link = document.createElement("a")
    link.download = model.filename
    link.href = URL.createObjectURL(blob)
    view.container.appendChild(link)
    link.click()
    setTimeout(() => {
      URL.revokeObjectURL(link.href)
      view.container.removeChild(link)
    }, 100)
  }

  const handleClick = () => {
    if (linkRef.current && href) {
      // We temporarily allow a click to trigger a download
      // this avoids triggering two downloads since otherwise
      // button and a click events both trigger
      linkClick.current = true
      linkRef.current.click()
      linkClick.current = false
    } else if ((file_data || file_bytes) && (embed || (!auto && !linkRef.current))) {
      downloadFile()
    } else {
      model.send_event("click", {})
    }
  }

  React.useEffect(() => {
    const changeDataHandler = () => {
      if (model.data && auto) {
        downloadFile()
      }
    }
    // Each handler only acts on its own value, so that switching between the
    // two does not download twice.
    const changeBytesHandler = () => {
      if (model._file_bytes && !model.data && auto) {
        downloadFile()
      }
    }
    model.on("change:data", changeDataHandler)
    model.on("change:_file_bytes", changeBytesHandler)
    return () => {
      model.off("change:data", changeDataHandler)
      model.off("change:_file_bytes", changeBytesHandler)
    }
  }, [model, auto])

  return (
    <Button
      color={color}
      disabled={disabled}
      endIcon={end_icon && render_icon(end_icon, null, size, icon_size)}
      fullWidth
      loading={loading}
      ref={ref}
      startIcon={icon ? render_icon(icon, null, size, icon_size) : (auto || file_data != null || file_bytes != null) ? (
        <FileDownloadIcon style={{fontSize: icon_size}} />
      ) : _syncing ? (
        <CircularProgress size={icon_size} sx={{color: "var(--variant-containedColor)"}} />
      ) : ""
      }
      onClick={handleClick}
      onContextMenu={(e) => e.stopPropagation()}
      size={size}
      sx={buttonSx}
      style={{"--pmui-filedownload-cursor": _syncing ? "not-allowed" : "pointer"}}
      variant={variant}
      {...aria}
      {...other}
    >
      {auto ? render_icon_text(label) : <a
        ref={linkRef}
        href={href}
        download={filename}
        onClick={(e) => linkClick.current || e.preventDefault()}
        style={{color: theme.palette[color].contrastText}}
      >
        {render_icon_text(label)}
      </a>}
    </Button>
  )
}
