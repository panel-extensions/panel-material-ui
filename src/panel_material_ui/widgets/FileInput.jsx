import Button from "@mui/material/Button"
import {styled} from "@mui/material/styles"
import CircularProgress from "@mui/material/CircularProgress"
import CloudUploadIcon from "@mui/icons-material/CloudUpload"
import ErrorIcon from "@mui/icons-material/Error"
import TaskAltIcon from "@mui/icons-material/TaskAlt"
import {useTheme} from "@mui/material/styles"
import {isFileAccepted, processFilesChunked, render_icon, render_icon_text, useAria} from "./utils"

const VisuallyHiddenInput = styled("input")({
  clip: "rect(0 0 0 0)",
  clipPath: "inset(50%)",
  height: 1,
  overflow: "hidden",
  position: "absolute",
  bottom: 0,
  left: 0,
  whiteSpace: "nowrap",
  width: 1,
})

const FILE_INPUT_BUTTON_SX = {
  "--pmui-fileinput-transform": "none",
  "--pmui-fileinput-border-style": "solid",
  "--pmui-fileinput-transition": "none",
  borderStyle: "var(--pmui-fileinput-border-style)",
  transform: "var(--pmui-fileinput-transform)",
  transition: "var(--pmui-fileinput-transition)"
}

export function render(props, ref) {
  const {data, el, model, view, ...other} = props
  const aria = useAria(model)
  const [accept] = model.useState("accept")
  const [color] = model.useState("color")
  const [disabled] = model.useState("disabled")
  const [directory] = model.useState("directory")
  const [end_icon] = model.useState("end_icon")
  const [icon] = model.useState("icon")
  const [icon_size] = model.useState("icon_size")
  const [loading] = model.useState("loading")
  const [multiple] = model.useState("multiple")
  const [label] = model.useState("label")
  const [uploaded_label] = model.useState("uploaded_label")
  const [variant] = model.useState("variant")
  const [sx] = model.useState("sx")

  // Store filenames locally since Panel's filename parameter has sync issues
  const [uploadedFiles, setUploadedFiles] = React.useState([])
  const [status, setStatus] = React.useState("idle")
  const [errorMessage, setErrorMessage] = React.useState("")
  const [isDragOver, setIsDragOver] = React.useState(false)
  const fileInputRef = React.useRef(null)
  // Names of the files being uploaded, shown once the server accepts them
  const pendingFilesRef = React.useRef(null)
  const theme = useTheme()
  const buttonSx = React.useMemo(
    () => (sx ? [FILE_INPUT_BUTTON_SX, sx] : FILE_INPUT_BUTTON_SX),
    [sx]
  )

  const N = uploadedFiles.length

  if (ref == null || (Object.entries(ref).length === 0 && ref.constructor === Object)) {
    ref = undefined
  }

  const clearInputOnly = () => {
    if (fileInputRef.current) {
      fileInputRef.current.value = ""
    }
  }

  const clearFiles = () => {
    clearInputOnly()
    setUploadedFiles([])
  }

  const processFiles = async (files) => {
    try {
      setStatus("uploading")
      setErrorMessage("")

      let validFiles = files
      if (accept) {
        validFiles = Array.from(files).filter(file => isFileAccepted(file, accept))
        // Show error for invalid file type(s)
        if (!validFiles.length) {
          const invalid = Array.from(files).filter(file => !isFileAccepted(file, accept)).map(file => file.name).join(", ")
          setErrorMessage(`The file(s) ${invalid} have invalid file types. Accepted types: ${accept}`)
          setStatus("error")
          setTimeout(() => {
            setStatus("idle")
          }, 5000)
          return
        }
      }

      pendingFilesRef.current = Array.from(validFiles).map(file => file.name)
      await processFilesChunked(
        validFiles,
        model,
        model.max_file_size,
        model.max_total_file_size,
        model.chunk_size || 10 * 1024 * 1024
      )
    } catch (error) {
      console.error("Upload error:", error)
      pendingFilesRef.current = null
      clearInputOnly()
      setErrorMessage(error.message)
      setStatus("error")
      setTimeout(() => {
        setStatus("idle")
      }, 5000)
    }
  }

  const handleDragEnter = (e) => {
    e.preventDefault()
    e.stopPropagation()

    // During dragenter/dragover, we can't reliably check file types
    // So we'll show the drag state and validate on drop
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

    // Set drag effect to indicate files can be dropped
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

    const files = e.dataTransfer.files
    if (files && files.length > 0) {
      // The server rejects more than one file unless multiple or directory is set
      processFiles((multiple || directory) ? files : [files[0]])
    }
  }

  React.useEffect(() => {
    const handler = (msg) => {
      if (msg.action === "focus") {
        fileInputRef.current?.focus()
      } else if (msg.status === "finished") {
        if (pendingFilesRef.current !== null) {
          setUploadedFiles(pendingFilesRef.current)
          pendingFilesRef.current = null
        }
        setStatus("completed")
        setTimeout(() => {
          setStatus("idle")
          clearInputOnly() // Clear only the input after successful upload to enable reupload
        }, 2000)
      } else if (msg.status === "error") {
        // The server discarded the upload, keep showing the previous files
        pendingFilesRef.current = null
        clearInputOnly()
        setErrorMessage(msg.error)
        setStatus("error")
      }
    }
    model.on("msg:custom", handler)
    return () => model.off("msg:custom", handler)
  }, [])

  const dynamic_icon = (() => {
    switch (status) {
      case "error":
        return (
          <Tooltip title={errorMessage} arrow>
            <ErrorIcon color="error" />
          </Tooltip>
        );
      case "idle":
        return <CloudUploadIcon />;
      case "uploading":
        return <CircularProgress color={theme.palette[color].contrastText} size={15} />;
      case "completed":
        return <TaskAltIcon />;
      default:
        return null;
    }
  })();

  let title = ""
  let tooltipTitle = ""

  if (N > 0) {
    const verb = status === "uploading" ? "Uploading" : "Uploaded"
    if (uploaded_label != null) {
      const firstName = uploadedFiles[0]
      title = uploaded_label
        .replace("{filename}", N === 1 ? firstName : uploadedFiles.join(", "))
        .replace("{n}", N)
    } else if (N === 1) {
      title = `${verb} ${uploadedFiles[0]}`
    } else {
      title = `${verb} ${N} files`
    }
    tooltipTitle = N === 1 ? uploadedFiles[0] : uploadedFiles
  } else if (label) {
    title = label
  } else {
    title = `Upload File${multiple ? "(s)" : ""}`
  }

  const buttonElement = (
    <Button
      color={color}
      component="label"
      disabled={disabled}
      endIcon={end_icon && render_icon(end_icon, null, null, icon_size)}
      fullWidth
      loading={loading}
      loadingPosition="start"
      ref={ref}
      role={undefined}
      startIcon={icon ? render_icon(icon, null, null, icon_size) : dynamic_icon}
      sx={buttonSx}
      style={{
        "--pmui-fileinput-border-style": isDragOver ? "dashed" : "solid",
        "--pmui-fileinput-transform": isDragOver ? "scale(1.02)" : "none",
        "--pmui-fileinput-transition": isDragOver ? "all 0.2s ease-in-out" : "none",
      }}
      tabIndex={-1}
      variant={variant}
      onDragEnter={handleDragEnter}
      onDragLeave={handleDragLeave}
      onDragOver={handleDragOver}
      onDrop={handleDrop}
      {...aria}
      {...other}
    >
      {render_icon_text(title)}
      <VisuallyHiddenInput
        ref={(ref) => {
          fileInputRef.current = ref
          if (ref) {
            ref.webkitdirectory = directory
          }
        }}
        type="file"
        onChange={(event) => {
          processFiles(event.target.files)
        }}
        accept={accept}
        multiple={multiple}
      />
    </Button>
  );

  // Wrap in tooltip if we have filenames to show
  if (tooltipTitle && uploadedFiles && N > 0) {
    const tooltipContent = Array.isArray(tooltipTitle) ? (
      <div>
        {tooltipTitle.map((filename, index) => (
          <div key={index}>{filename}</div>
        ))}
      </div>
    ) : tooltipTitle;

    return (
      <Tooltip
        title={tooltipContent}
        arrow
        placement="top"
      >
        {buttonElement}
      </Tooltip>
    );
  }

  return buttonElement;
}
