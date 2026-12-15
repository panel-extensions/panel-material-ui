import Dialog from "@mui/material/Dialog"
import DialogActions from "@mui/material/DialogActions"
import DialogContent from "@mui/material/DialogContent"
import DialogTitle from "@mui/material/DialogTitle"
import IconButton from "@mui/material/IconButton"
import CloseIcon from "@mui/icons-material/Close"
import Box from "@mui/material/Box"
import {apply_flex, child_model, isTextField, overlay_container, render_icon_text, useModalFocus} from "./utils"

const SMALL_SCREEN = "@media (max-width: 599.95px)"

// Title, content and actions share a 20px inset. Panel objects carry a 10px
// horizontal margin, so the content and actions add only the remaining 10px.
const INSET = "20px"
const OBJECT_INSET = "10px"

function useOverflow(el) {
  const [overflowing, setOverflowing] = React.useState(false)
  React.useEffect(() => {
    if (el == null) {
      return
    }
    const check = () => setOverflowing(el.scrollHeight - el.clientHeight > 1)
    const resize = new ResizeObserver(check)
    const observe_children = () => {
      resize.disconnect()
      resize.observe(el)
      // Each object sits in a child wrapper that does not take on its size,
      // so the views inside the wrappers are observed as well.
      for (const wrapper of el.children) {
        resize.observe(wrapper)
        for (const child of wrapper.children) {
          resize.observe(child)
        }
      }
      check()
    }
    // Objects are swapped in and out of the wrappers, so follow them.
    const mutation = new MutationObserver(observe_children)
    mutation.observe(el, {childList: true, subtree: true})
    observe_children()
    return () => {
      mutation.disconnect()
      resize.disconnect()
    }
  }, [el])
  return overflowing
}

export function render({model, view}) {
  const [close_on_click] = model.useState("close_on_click")
  const [close_on_escape] = model.useState("close_on_escape")
  const [full_screen] = model.useState("full_screen")
  const [initialFocus] = model.useState("initial_focus")
  const [label] = model.useState("label")
  const [open, setOpen] = model.useState("open")
  const [primaryAction] = model.useState("primary_action")
  const [title] = model.useState("title")
  const [scroll] = model.useState("scroll")
  const [show_close_button] = model.useState("show_close_button")
  const [sizing_mode] = model.useState("_sizing_mode")
  const [sx] = model.useState("sx")
  const [title_variant] = model.useState("title_variant")
  const [width_option] = model.useState("width_option")
  const objects = model.get_child("objects")
  const actions = model.get_child("actions")
  const primary = model.get_child("primary_action")
  const paperRef = useModalFocus(open, initialFocus)

  const [content, setContent] = React.useState(null)
  // Dividers mark the edges of the content only while it scrolls inside the paper.
  const dividers = useOverflow(content) && scroll === "paper"

  const fullWidth = sizing_mode === "stretch_width" || sizing_mode === "stretch_both"
  const has_header = Boolean(title) || show_close_button
  const has_actions = actions.length > 0 || Boolean(primaryAction)
  if (primaryAction) { apply_flex(view.get_child_view(primaryAction), "row") }

  const onKeyDown = (event) => {
    const native = event.nativeEvent
    if (event.key !== "Enter" || event.defaultPrevented || event.repeat || native.isComposing || native.keyCode === 229) { return }
    const path = native.composedPath()
    const field = path[0]
    if (!isTextField(field) || field.getAttribute("role") === "combobox") { return }
    // Enter belongs to the innermost dialog, even across a React portal.
    if (path.find((el) => el.getAttribute?.("role") === "dialog") !== paperRef.current) { return }
    const host = view.get_child_view(primaryAction)?.el
    if (!host) { return }
    const button = (host.shadowRoot ?? host).querySelector("button, a[href]")
    if (!button || button.disabled || button.getAttribute("aria-disabled") === "true") { return }
    if (!button.getClientRects().length || getComputedStyle(button).visibility !== "visible") { return }
    event.preventDefault()
    button.click()
  }

  const onClose = (event, reason) => {
    if ((reason === "backdropClick" && close_on_click) || (reason === "escapeKeyDown" && close_on_escape)) {
      setOpen(false)
    }
  }

  // MUI keeps a 32px margin around the paper; on phones that wastes a fifth of the width.
  const paperSx = full_screen ? {} : {
    minWidth: "min(360px, calc(100% - 64px))",
    [SMALL_SCREEN]: {
      margin: 2,
      minWidth: "calc(100% - 32px)",
      maxWidth: "calc(100% - 32px)",
      maxHeight: "calc(100% - 32px)",
      ...(fullWidth ? {width: "calc(100% - 32px)"} : {}),
    },
  }

  return (
    <Dialog
      container={overlay_container(view.container)}
      fullScreen={full_screen}
      fullWidth={fullWidth}
      maxWidth={width_option}
      open={open}
      onClose={onClose}
      scroll={scroll}
      disableRestoreFocus
      slotProps={{paper: {ref: paperRef, sx: paperSx, ...(!title && {"aria-labelledby": null, "aria-label": label})}}}
      sx={sx}
    >
      {has_header && (
        <Box
          sx={{
            display: "flex",
            alignItems: "center",
            justifyContent: "flex-end",
            gap: 1,
            pr: show_close_button ? 1 : 0,
            pt: title ? 0 : 1,
            borderBottom: dividers ? 1 : 0,
            borderColor: "divider",
          }}
        >
          {title && (
            <DialogTitle
              variant={title_variant}
              sx={{flex: "1 1 auto", minWidth: 0, py: 1.5, pl: INSET, pr: show_close_button ? 0 : INSET, overflowWrap: "anywhere"}}
            >
              {render_icon_text(title)}
            </DialogTitle>
          )}
          {show_close_button && (
            <IconButton
              aria-label="close"
              onClick={() => setOpen(false)}
              size="small"
              sx={{flexShrink: 0, color: "text.secondary"}}
            >
              <CloseIcon />
            </IconButton>
          )}
        </Box>
      )}
      <DialogContent
        ref={setContent}
        onKeyDown={primaryAction ? onKeyDown : undefined}
        sx={{
          display: "flex",
          flexDirection: "column",
          px: OBJECT_INSET,
          pt: (has_header && !dividers) ? 0 : 1,
          pb: has_actions ? 0 : 1.5,
        }}
      >
        {objects}
      </DialogContent>
      {has_actions && (
        <DialogActions
          sx={{
            px: OBJECT_INSET,
            pt: dividers ? 1 : 0.5,
            pb: 1,
            flexWrap: "wrap",
            "& > :not(style) ~ :not(style)": {ml: 0},
            borderTop: dividers ? 1 : 0,
            borderColor: "divider",
          }}
        >
          {actions.map((action, index) => {
            apply_flex(view.get_child_view(child_model(model.actions, action, index)), "row")
            return action
          })}
          {primaryAction && primary}
        </DialogActions>
      )}
    </Dialog>
  )
}
