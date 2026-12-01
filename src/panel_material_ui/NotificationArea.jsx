import Alert from "@mui/material/Alert"
import Icon from "@mui/material/Icon"
import {SnackbarProvider, useSnackbar} from "notistack"
import {useTheme} from "@mui/material/styles"
import {parseIconName, render_icon_text} from "./utils"

function standardize_color(str) {
  const ctx = document.createElement("canvas").getContext("2d")
  ctx.fillStyle = str
  return ctx.fillStyle
}

// notistack only lays out and animates "top" and "bottom" anchors, so the
// "center" anchors Panel allows get their own container styles and slide in
// from the nearest edge (or from above when centered on both axes).
const CENTER_STYLE_ID = "pmui-notistack-center"
const CENTER_CSS = `
.notistack-SnackbarContainer.pmui-notistack-center {
  top: 50%;
  bottom: auto;
  flex-direction: column;
}
.notistack-SnackbarContainer.pmui-notistack-center-center {
  left: 50%;
  right: auto;
  transform: translate(-50%, -50%);
  align-items: center;
}
.notistack-SnackbarContainer.pmui-notistack-center-left {
  left: 20px;
  right: auto;
  transform: translateY(-50%);
  align-items: flex-start;
}
.notistack-SnackbarContainer.pmui-notistack-center-right {
  left: auto;
  right: 20px;
  transform: translateY(-50%);
  align-items: flex-end;
}
`
const CENTER_CLASSES = {
  containerAnchorOriginCenterCenter: "pmui-notistack-center pmui-notistack-center-center",
  containerAnchorOriginCenterLeft: "pmui-notistack-center pmui-notistack-center-left",
  containerAnchorOriginCenterRight: "pmui-notistack-center pmui-notistack-center-right",
}

function ensure_center_styles() {
  if (document.getElementById(CENTER_STYLE_ID) != null) {
    return
  }
  const style = document.createElement("style")
  style.id = CENTER_STYLE_ID
  style.textContent = CENTER_CSS
  document.head.appendChild(style)
}

function NotificationArea({model, view}) {
  const {enqueueSnackbar, closeSnackbar} = useSnackbar()
  const [position] = model.useState("position")
  const theme = useTheme()

  const enqueueNotification = (notification, uuid = null) => {
    let background, icon, type
    if (model.types.find(t => t.type === notification.notification_type)) {
      type = model.types.find(t => t.type === notification.notification_type)
      background = notification.background || type.background
      icon = notification.icon || type.icon
    } else {
      type = notification.notification_type
      background = notification.background
      icon = notification.icon
    }

    const color = background ? (
      theme.palette.augmentColor({
        color: {
          main: (background.startsWith("#") || background.includes("(")) ? background : standardize_color(background),
        }
      })) : undefined;

    const [vertical, horizontal] = position.split("-")
    enqueueSnackbar(notification.message, {
      anchorOrigin: {vertical, horizontal},
      ...(position === "center-center" ? {TransitionProps: {direction: "down"}} : {}),
      autoHideDuration: notification.duration,
      content: (
        <Alert
          icon={icon ? (() => {
            const iconData = parseIconName(icon)
            return <Icon baseClassName={iconData.baseClassName}>{iconData.iconName}</Icon>
          })() : undefined}
          onClose={() => notification._uuid && closeSnackbar(notification._uuid)}
          severity={notification.notification_type}
          id={uuid ?? notification._uuid}
          sx={background ? (
            {
              backgroundColor: color.main,
              margin: "0.5em 1em",
              color: color.contrastText
            }
          ) : {margin: "0.5em 1em"}}
        >
          {render_icon_text(notification.message)}
        </Alert>
      ),
      key: uuid ?? notification._uuid,
      onEnter: notification.onEnter,
      onClose: () => {
        if (notification._uuid == null) {
          return
        }
        // Python drops the notification on destroy; also replacing the
        // list here races with that update when several are dismissed.
        model.send_msg({
          type: "destroy",
          uuid: notification._uuid,
        })
      },
      persist: notification.duration === 0,
      preventDuplicate: true,
      style: {
        margin: "1em",
      },
      variant: notification.notification_type,
    })
  }

  // Handlers are registered once, so they call the latest enqueueNotification
  // to pick up the current position and theme.
  const enqueue_ref = React.useRef(enqueueNotification)
  enqueue_ref.current = enqueueNotification

  const timeout_ref = React.useRef(null)
  const clear_timeout = () => {
    if (timeout_ref.current != null) {
      clearInterval(timeout_ref.current)
      timeout_ref.current = null
    }
  }

  const register_reconnect = () => {
    const reconnect_id = `reconnect-notification-${view.model.id}`
    if (window.session_reconnect) {
      const config = {
        message: "Connection with server was re-established.",
        duration: 5000,
        notification_type: "success"
      }
      enqueue_ref.current(config)
      window.session_reconnect = false
    }
    const on_reconnected = (_, _event) => {
      clear_timeout()
      closeSnackbar(reconnect_id)
      window.session_reconnect = true
    }
    const update_reconnect = (msg, event) => {
      const reconnect_msg = document.getElementById(reconnect_id)?.children[1]
      if (reconnect_msg == null) {
        return
      }
      reconnect_msg.innerHTML = `<div>${msg} <span class="reconnect-button"><b>Click here</b></span> to attempt manual re-connect.<div>`
      const reconnectSpan = reconnect_msg.querySelector(".reconnect-button")
      if (reconnectSpan) {
        reconnectSpan.addEventListener("click", () => { clear_timeout(); event.reconnect() })
      }
    }
    const on_connection_lost = (_, event) => {
      clear_timeout()
      const {timeout} = event
      const msg = model.js_events.connection_lost.message
      const reconnect_msg = document.getElementById(reconnect_id)?.children[1]
      if (timeout != null || reconnect_msg == null) {
        let current_timeout = timeout
        const config = {
          message: msg,
          duration: 0,
          notification_type: model.data.js_events.connection_lost.type
        }
        if (timeout == null && view.model.tags[0] === "prompt") {
          config.onEnter = () => update_reconnect(msg, event)
        }
        if (reconnect_msg == null) {
          enqueue_ref.current(config, reconnect_id)
        }
        const set_timeout = () => {
          const reconnect_msg = document.getElementById(reconnect_id)?.children[1]
          if (reconnect_msg == null) {
            clear_timeout()
            return
          }
          const timeout = Math.max(0, Math.round(current_timeout / 1000))
          let message = msg
          if (timeout == 0) {
            message = `${msg} Reconnecting now.`
            clear_timeout()
          } else {
            message = `${msg} Attempting to reconnect in ${timeout} seconds…`
          }
          reconnect_msg.textContent = message
        }
        if (timeout != null) {
          set_timeout()
          timeout_ref.current = setInterval(() => { current_timeout -= 1000; set_timeout() }, 1000)
        }
      }
      if (timeout == null && reconnect_msg) {
        update_reconnect(msg, event)
      }
    }
    const doc = view.model.document
    doc.on_event("client_reconnected", on_reconnected)
    doc.on_event("connection_lost", on_connection_lost)
    // Bokeh documents have no API to remove event callbacks
    return () => {
      for (const [name, cb] of [["client_reconnected", on_reconnected], ["connection_lost", on_connection_lost]]) {
        const callbacks = doc._document_callbacks?.get(name)
        if (callbacks != null) {
          doc._document_callbacks.set(name, callbacks.filter(c => c !== cb))
        }
      }
    }
  }

  React.useEffect(() => {
    const unregister_reconnect = register_reconnect()
    for (const notification of model.notifications) {
      enqueueNotification(notification)
    }
    const on_msg = (msg) => {
      if (msg.type === "destroy") {
        closeSnackbar(msg.uuid)
      } else if (msg.type === "enqueue") {
        enqueue_ref.current(msg.notification)
      }
    }
    model.on("msg:custom", on_msg)
    return () => {
      model.off("msg:custom", on_msg)
      unregister_reconnect()
      clear_timeout()
    }
  }, [])
}

export function render({model, view}) {
  const [maxSnack] = model.useState("max_notifications")
  ensure_center_styles()

  return (
    <SnackbarProvider maxSnack={maxSnack} classes={CENTER_CLASSES}>
      <NotificationArea
        model={model}
        view={view}
      />
    </SnackbarProvider>
  )
}
