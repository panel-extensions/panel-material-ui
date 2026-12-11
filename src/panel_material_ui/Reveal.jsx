import {useTheme} from "@mui/material/styles"

// Panel's components live in nested shadow roots, which querySelector does not reach.
function collect(root, cls, found) {
  for (const el of root.querySelectorAll("*")) {
    if (el.classList.contains(cls)) {
      found.push(el)
    }
    if (el.shadowRoot) {
      collect(el.shadowRoot, cls, found)
    }
  }
  return found
}

const SETTLE_STEP = 100
const SETTLE_STILL = 3
const STICKY_GAP = 8

// The height of sticky bars over the column of *el*, which would cover it at the top.
function covered(el, cls) {
  const box = el.getBoundingClientRect()
  let height = 0
  for (const bar of collect(document, cls, [])) {
    const rect = bar.getBoundingClientRect()
    if (rect.height > 0 && rect.left < box.right && rect.right > box.left &&
        getComputedStyle(bar).position === "sticky") {
      height = Math.max(height, rect.height)
    }
  }
  return height
}

function reducedMotion() {
  return window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ?? false
}

// The styles each outlined element had before it was first outlined, and its
// pending timer, so a repeated outline restores the original styles.
const OUTLINED = new WeakMap()

function outline(el, color, duration, reduce) {
  let state = OUTLINED.get(el)
  if (state === undefined) {
    state = {styles: [el.style.outline, el.style.outlineOffset, el.style.transition], timer: null}
    OUTLINED.set(el, state)
  }
  clearTimeout(state.timer)
  const restore = () => {
    [el.style.outline, el.style.outlineOffset, el.style.transition] = state.styles
    OUTLINED.delete(el)
  }
  el.style.transition = reduce ? "none" : "outline-color 0.6s"
  el.style.outline = `3px solid ${color}`
  el.style.outlineOffset = "2px"
  state.timer = setTimeout(() => {
    if (reduce) {
      restore()
      return
    }
    el.style.outlineColor = "transparent"
    state.timer = setTimeout(restore, 700)
  }, duration)
}

export function render({model}) {
  const [color] = model.useState("color")
  const [duration] = model.useState("duration")
  const theme = useTheme()
  const outlineColor = (theme.palette[color] ?? theme.palette.primary).main

  const settings = React.useRef({})
  settings.current = {outlineColor, duration}

  React.useEffect(() => {
    let pending = null
    const cancel = () => {
      if (pending != null) {
        clearTimeout(pending)
        pending = null
      }
    }

    const reveal = (found, msg) => {
      const reduce = reducedMotion()
      found.sort((a, b) => a.getBoundingClientRect().top - b.getBoundingClientRect().top)
      const first = found[0]
      const cover = msg.sticky_class ? covered(first, msg.sticky_class) : 0
      const prevScrollMarginTop = first.style.scrollMarginTop
      if (cover) {
        first.style.scrollMarginTop = `${cover + STICKY_GAP}px`
      }
      first.scrollIntoView({behavior: reduce ? "auto" : "smooth", block: msg.block ?? "center"})
      if (cover) {
        first.style.scrollMarginTop = prevScrollMarginTop
      }
      if (msg.focus) {
        if (!first.hasAttribute("tabindex")) {
          first.setAttribute("tabindex", "-1")
        }
        first.focus({preventScroll: true})
      }
      if (msg.highlight) {
        const {outlineColor, duration} = settings.current
        found.forEach((el) => outline(el, outlineColor, duration, reduce))
      }
    }

    const handler = (msg) => {
      cancel()
      if (msg.settled) {
        const start = performance.now()
        const timeout = msg.timeout ?? 3000
        let last = null
        let still = 0
        let el = null
        const step = () => {
          pending = null
          // Looked up across the shadow roots until found, then only measured.
          if (!el || !el.isConnected || !el.classList.contains(msg.css_class)) {
            const found = collect(document, msg.css_class, [])
            found.sort((a, b) => a.getBoundingClientRect().top - b.getBoundingClientRect().top)
            el = found[0] || null
          }
          if (el) {
            const box = el.getBoundingClientRect()
            const place = [box.left, box.top, box.width, box.height].map(Math.round).join()
            still = place === last && box.height > 0 ? still + 1 : 0
            last = place
          }
          const late = performance.now() - start >= timeout
          if (el && (still >= SETTLE_STILL || late)) {
            // Only the first match was measured, collect again to outline every one.
            const found = collect(document, msg.css_class, [])
            reveal(found.length ? found : [el], msg)
          } else if (!late) {
            pending = setTimeout(step, SETTLE_STEP)
          }
        }
        step()
        return
      }
      let attempts = 0
      // The class may arrive in the same update as the request.
      const run = () => {
        pending = null
        const found = collect(document, msg.css_class, [])
        if (!found.length) {
          if (attempts++ < 20) {
            pending = setTimeout(run, 50)
          }
          return
        }
        reveal(found, msg)
      }
      run()
    }
    model.on("msg:custom", handler)
    return () => {
      cancel()
      model.off("msg:custom", handler)
    }
  }, [])

  return <span style={{display: "none"}} />
}
