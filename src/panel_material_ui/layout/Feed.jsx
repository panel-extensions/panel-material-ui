import Box from "@mui/material/Box"
import Fab from "@mui/material/Fab"
import KeyboardArrowDownIcon from "@mui/icons-material/KeyboardArrowDown"
import {
  apply_flex, child_at_latest, distance_from_latest, scroll_to_child, scroll_to_latest,
  update_scroll_button, use_latest_scroll_settlement
} from "./utils"

const FEED_BASE_SX = {
  minHeight: "100%",
  display: "flex",
  position: "relative",
  alignSelf: "stretch",
  boxSizing: "border-box",
  minWidth: 0,
}

function ChatScrollButton({visible, count, onClick}) {
  const label = count ? `${count} new message${count === 1 ? "" : "s"}` : ""
  return (
    <Box sx={{position: "sticky", bottom: 0, height: 0, zIndex: 1, alignSelf: "stretch"}}>
      <Fab
        className="scroll-button"
        aria-label={label ? `Scroll to latest, ${label}` : "Scroll to latest"}
        tabIndex={visible ? 0 : -1}
        aria-hidden={!visible}
        color={count ? "primary" : "default"}
        variant={count ? "extended" : "circular"}
        size="small"
        onClick={onClick}
        sx={{
          "&&": {
            position: "absolute", left: "50%", top: "auto", bottom: 12,
            width: count ? "auto" : 40, height: 40, minWidth: 40, maxWidth: "95%",
            borderRadius: "20px", boxShadow: 3, textTransform: "none", gap: 0.5,
            ...(!count && {
              bgcolor: "background.paper", backgroundImage: "var(--mui-overlays-3, none)",
              color: "primary.text", border: "1px solid", borderColor: "divider",
            }),
            transform: `translate(-50%, ${visible ? 0 : 6}px)`,
            opacity: visible ? 1 : 0, visibility: visible ? "visible" : "hidden",
            transition: "opacity 150ms, transform 150ms, visibility 150ms",
            "@media (prefers-reduced-motion: reduce)": {transition: "none"},
            "&:focus-visible": {outline: "2px solid", outlineColor: "primary.main", outlineOffset: 3},
          },
        }}
      >
        <KeyboardArrowDownIcon />
        {label}
      </Fab>
    </Box>
  )
}

export function render({model, view, el}) {
  view.manages_scroll_anchor = true
  const [sx] = model.useState("sx")
  const [scroll_button_threshold] = model.useState("scroll_button_threshold")
  const [scroll_index] = model.useState("scroll_index")
  const [scroll_position, setScrollPosition] = model.useState("scroll_position")
  const [view_latest] = model.useState("view_latest")
  const [messageCount] = model.useState("_message_count")
  const isChat = messageCount != null
  const [readCount, setReadCount] = React.useState(messageCount)
  const following = React.useRef(view_latest || !messageCount)
  const jumping = React.useRef(false)
  const contentRef = React.useRef(null)
  const [visibleChildren, setVisibleChildren] = model.useState("visible_children")
  const objects = model.get_child("objects")
  const flexDirection = model.esm_constants.direction
  const boxRef = React.useRef(null)
  const syncingScrollRef = React.useRef(false)
  const [scrollbarWidth, setScrollbarWidth] = React.useState(0)
  const [showScrollButton, setShowScrollButton] = React.useState(false)
  const wrappersRef = React.useRef(new Map())
  const visibleSetRef = React.useRef(new Set(visibleChildren || []))
  const initialLatestDoneRef = React.useRef(!view_latest)
  const topAnchorRef = React.useRef(null)
  const pendingScrollLatestRef = React.useRef(false)
  const layoutUpdatedRef = React.useRef(false)
  const observerRef = React.useRef(null)
  const observedNodesRef = React.useRef(new Map())

  el.style.width = "100%"

  // The model a rendered child stands for. Older Panel versions do not pass it
  // to the child, which is keyed by its model's id instead.
  const childModelOf = (object, index) => {
    const id = object?.props?.model?.id ?? object?.props?.id ?? object?.key
    return object?.props?.model ?? model.objects.find((m) => m.id === id) ?? model.objects[index]
  }

  const updateScrollButton = React.useCallback((el) => {
    update_scroll_button(el, view.model.data.scroll_button_threshold, setShowScrollButton)
  }, [])

  const scrollToLatest = React.useCallback((scrollLimit = null) => {
    return scroll_to_latest(boxRef.current, syncingScrollRef, setScrollPosition, updateScrollButton, scrollLimit)
  }, [])

  const latestChildAtBottom = React.useCallback((el) => {
    const latest = model.objects[model.objects.length - 1]
    const node = latest ? wrappersRef.current.get(latest.id) : null
    return child_at_latest(el, node)
  }, [])

  // Reported as a message rather than as visible_children: a frontend that lags
  // behind the server would report a child that is no longer the newest, and
  // the server would move its window back to that child.
  const syncLatestVisibleChild = React.useCallback(() => {
    const latest = model.objects[model.objects.length - 1]
    visibleSetRef.current = new Set(latest ? [latest.id] : [])
    model.send_msg({type: "at_latest"})
  }, [])

  const updateScrollbarWidth = React.useCallback((el = boxRef.current) => {
    if (!el) {
      return
    }
    const width = Math.max(el.offsetWidth - el.clientWidth, 0)
    setScrollbarWidth((current) => current === width ? current : width)
  }, [])

  const setBoxRef = React.useCallback((node) => {
    contentRef.current = node
    if (!node) {
      boxRef.current = null
      return
    }
    const root = node.getRootNode()
    const host = root instanceof ShadowRoot ? root.host : null
    boxRef.current = (
      node.closest(".scroll-vertical, .scrollable-vertical, .scrollable") ??
      host?.closest(".scroll-vertical, .scrollable-vertical, .scrollable") ??
      host ??
      node
    )
    updateScrollbarWidth(boxRef.current)
  }, [])

  const {startScrollLatestSettlement, stopScrollLatestSettlement, scrollSettledCallbackRef} = use_latest_scroll_settlement({
    boxRef,
    pendingScrollLatestRef,
    topAnchorRef,
    scrollToLatest,
    latestChildAtBottom,
    onDefaultSettled: syncLatestVisibleChild,
    layoutUpdatedRef,
  })

  const armScrollLatestAfterRender = React.useCallback(() => {
    pendingScrollLatestRef.current = true
    topAnchorRef.current = null
  }, [])

  const jumpToLatest = () => {
    const log = boxRef.current
    // Keep keyboard navigation in the log when the button disappears.
    if (!log.hasAttribute("tabindex")) { log.tabIndex = 0 }
    log.focus({preventScroll: true})
    jumping.current = true
    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches
    log.scrollTo({top: log.scrollHeight, behavior: reduceMotion ? "instant" : "smooth"})
  }

  const scrollToIndex = React.useCallback((index) => {
    const el = boxRef.current
    if (!el || index === null || index < 0) {
      return
    }
    const child = wrappersRef.current.get(model.objects[index]?.id)
    if (!child) {
      return
    }
    scroll_to_child(el, child, setScrollPosition)
  }, [])

  const captureTopAnchor = React.useCallback((el) => {
    const scrollTop = el.scrollTop
    for (const childModel of model.objects) {
      const node = wrappersRef.current.get(childModel.id)
      if (!node) {
        continue
      }
      const top = node.offsetTop - el.offsetTop
      const bottom = top + node.offsetHeight
      if (bottom > scrollTop + 1) {
        topAnchorRef.current = {id: childModel.id, viewportOffset: top - scrollTop}
        return
      }
    }
    topAnchorRef.current = null
  }, [])

  React.useEffect(() => {
    const el = boxRef.current
    if (!el) {
      return
    }
    let previousTop = el.scrollTop
    const onScroll = () => {
      if (syncingScrollRef.current) {
        return
      }
      if (isChat) {
        const atBottom = distance_from_latest(el) <= 1
        if (!atBottom && el.scrollTop < previousTop) {
          // A reader can scroll up while the last append is still settling.
          jumping.current = false
          initialLatestDoneRef.current = true
          pendingScrollLatestRef.current = false
          stopScrollLatestSettlement()
        }
        if (!pendingScrollLatestRef.current || atBottom) {
          following.current = atBottom
        }
        if (atBottom) { setReadCount(view.model.data._message_count) }
        previousTop = el.scrollTop
      }
      setScrollPosition(Math.round(el.scrollTop))
      updateScrollButton(el)
      captureTopAnchor(el)
    }
    el.addEventListener("scroll", onScroll)
    updateScrollButton(el)
    updateScrollbarWidth(el)
    captureTopAnchor(el)
    return () => el.removeEventListener("scroll", onScroll)
  }, [])

  React.useEffect(() => {
    if (!isChat) { return }
    const log = boxRef.current
    // Let native smooth scrolling finish before requesting a newer window.
    const finishJump = () => {
      if (!jumping.current) { return }
      jumping.current = false
      following.current = true
      startScrollLatestSettlement()
      model.send_event("click", {})
    }
    log.addEventListener("scrollend", finishJump)
    // Observe the viewport as well as the content: the input can grow
    // without changing a single message, and tokens can do the reverse.
    const observer = new ResizeObserver(() => {
      if (following.current && !jumping.current && view.model.data.auto_scroll_limit > 0) {
        scrollToLatest()
      } else {
        updateScrollButton(log)
      }
    })
    observer.observe(log)
    observer.observe(contentRef.current)
    return () => {
      observer.disconnect()
      log.removeEventListener("scrollend", finishJump)
    }
  }, [])

  React.useEffect(() => {
    if (!isChat || messageCount === readCount) { return }
    if (following.current && !jumping.current && view.model.data.auto_scroll_limit > 0) {
      setReadCount(messageCount)
      startScrollLatestSettlement()
    } else {
      setReadCount(previous => Math.min(previous, messageCount))
    }
  }, [messageCount, readCount])

  React.useEffect(() => {
    const el = boxRef.current
    if (!el || syncingScrollRef.current) {
      return
    }
    if (Math.abs(el.scrollTop - scroll_position) <= 1) {
      return
    }
    syncingScrollRef.current = true
    el.scrollTo({top: scroll_position, behavior: "instant"})
    syncingScrollRef.current = false
    updateScrollButton(el)
  }, [])

  React.useEffect(() => {
    scrollToIndex(scroll_index)
  }, [scroll_index])

  React.useEffect(() => {
    const handler = (msg) => {
      if (msg?.type === "scroll_to") {
        scrollToIndex(msg.index)
      } else if (msg?.type === "scroll_latest") {
        if (isChat && msg.scroll_limit != null && (!following.current || jumping.current || !msg.scroll_limit)) {
          return
        }
        if (scrollToLatest(msg.scroll_limit ?? null)) {
          startScrollLatestSettlement()
        }
      }
    }
    model.on("msg:custom", handler)
    return () => model.off("msg:custom", handler)
  }, [])

  React.useEffect(() => {
    if (!view_latest) {
      initialLatestDoneRef.current = true
      return
    }
    if (initialLatestDoneRef.current) {
      return
    }
    const settleInitialLatest = () => {
      initialLatestDoneRef.current = true
      syncLatestVisibleChild()
    }
    const frameId = requestAnimationFrame(() => {
      startScrollLatestSettlement(settleInitialLatest)
    })
    return () => cancelAnimationFrame(frameId)
  }, [view_latest])

  React.useEffect(() => {
    const handler = () => {
      layoutUpdatedRef.current = true
      objects.map((object, index) => {
        apply_flex(view.get_child_view(childModelOf(object, index)), flexDirection)
      })
      // Bokeh calls this in the middle of a layout pass over the whole document, while the
      // styles of the feed's ancestors are cleared. Measuring or scrolling now lays out that
      // collapsed page, which clamps the feed's scroll position to the top and makes every
      // pass slow, so it waits until the pass has finished.
      queueMicrotask(() => {
        updateScrollbarWidth()
        if (view_latest && !initialLatestDoneRef.current) {
          startScrollLatestSettlement(() => {
            initialLatestDoneRef.current = true
            syncLatestVisibleChild()
          })
        } else if (pendingScrollLatestRef.current) {
          scrollToLatest()
        }
      })
    }
    model.on("lifecycle:update_layout", handler)
    // Children mounting clear parent_style before this passive effect registers
    handler()
    return () => model.off("lifecycle:update_layout", handler)
  }, [])

  React.useEffect(() => {
    const root = boxRef.current
    if (!root) {
      return
    }
    const observer = new IntersectionObserver((entries) => {
      // Loading an intermediate window can interrupt the smooth jump.
      if (pendingScrollLatestRef.current || jumping.current) {
        return
      }
      let changed = false
      const next = new Set(visibleSetRef.current)
      for (const entry of entries) {
        const id = entry.target.getAttribute("data-feed-child-id")
        if (!id) {
          continue
        }
        if (entry.isIntersecting) {
          if (!next.has(id)) {
            next.add(id)
            changed = true
          }
        } else if (next.has(id)) {
          next.delete(id)
          changed = true
        }
      }
      if (!changed) {
        return
      }
      visibleSetRef.current = next
      if (!initialLatestDoneRef.current) {
        return
      }
      const ordered = model.objects.map((m) => m.id).filter((id) => next.has(id))
      setVisibleChildren(ordered)
    }, {root, threshold: 0.01})
    observerRef.current = observer

    return () => {
      stopScrollLatestSettlement()
      for (const node of observedNodesRef.current.values()) {
        observer.unobserve(node)
      }
      observedNodesRef.current.clear()
      observer.disconnect()
      observerRef.current = null
    }
  }, [])

  React.useEffect(() => {
    const observer = observerRef.current
    if (!observer) {
      return
    }

    const currentNodes = wrappersRef.current
    let changedVisible = false
    const nextVisible = new Set(visibleSetRef.current)

    // Unobserve nodes that are no longer active in the current window.
    for (const [id, node] of observedNodesRef.current) {
      const currentNode = currentNodes.get(id)
      if (!currentNode || currentNode !== node) {
        observer.unobserve(node)
        observedNodesRef.current.delete(id)
        if (nextVisible.delete(id)) {
          changedVisible = true
        }
      }
    }

    // Observe any newly mounted nodes.
    for (const [id, node] of currentNodes) {
      if (observedNodesRef.current.get(id) !== node) {
        observer.observe(node)
        observedNodesRef.current.set(id, node)
      }
    }
  }, [objects])

  React.useLayoutEffect(() => {
    const el = boxRef.current
    if (!el) {
      return
    }
    updateScrollbarWidth(el)
    updateScrollButton(el)
    if (jumping.current) { return }
    if (pendingScrollLatestRef.current) {
      startScrollLatestSettlement(scrollSettledCallbackRef.current)
      return
    }
    const anchor = topAnchorRef.current
    if (!anchor) {
      return
    }
    const node = wrappersRef.current.get(anchor.id)
    if (!node) {
      return
    }
    const top = node.offsetTop - el.offsetTop
    const desired = Math.round(top - anchor.viewportOffset)
    if (Math.abs(el.scrollTop - desired) <= 1) {
      return
    }
    syncingScrollRef.current = true
    el.scrollTo({top: desired, behavior: "instant"})
    setScrollPosition(Math.round(el.scrollTop))
    syncingScrollRef.current = false
    updateScrollButton(el)
  }, [objects, scroll_button_threshold])

  const boxSx = React.useMemo(
    () => [
      FEED_BASE_SX,
      {flexDirection, width: scrollbarWidth ? `calc(100% - ${scrollbarWidth}px)` : "100%"},
      {"& > div": {flex: "0 0 auto", maxHeight: "unset"}},
      sx || {},
    ],
    [flexDirection, scrollbarWidth, sx]
  )

  return (
    <Box ref={setBoxRef} sx={boxSx}>
      {objects.map((object, index) => {
        // The rendered children can lag a render behind model.objects, so a wrapper is
        // keyed by the child it holds: keyed by index position, a window that drops
        // children at the top would move every child to another wrapper and remount it.
        const childModel = childModelOf(object, index)
        const childId = object?.key ?? childModel?.id ?? `${index}`
        apply_flex(view.get_child_view(childModel), flexDirection)
        return (
          <div
            key={childId}
            data-feed-child-id={childId}
            ref={(node) => {
              if (node) {
                wrappersRef.current.set(childId, node)
              } else {
                wrappersRef.current.delete(childId)
              }
            }}
          >
            {object}
          </div>
        )
      })}
      {scroll_button_threshold > 0 && isChat && (
        <ChatScrollButton
          visible={showScrollButton}
          count={Math.max(messageCount - readCount, 0)}
          onClick={jumpToLatest}
        />
      )}
      {scroll_button_threshold > 0 && !isChat && (
        <div
          role="button"
          tabIndex={0}
          aria-label="Scroll to latest"
          className={`scroll-button${showScrollButton ? " visible" : ""}`}
          onClick={() => {
            armScrollLatestAfterRender()
            scrollToLatest()
            model.send_event("click", {})
          }}
          onKeyDown={(event) => {
            if (event.key === "Enter" || event.key === " ") {
              event.preventDefault()
              armScrollLatestAfterRender()
              scrollToLatest()
              model.send_event("click", {})
            }
          }}
          style={{
            position: "sticky",
            top: "auto",
            bottom: "0.8rem",
            alignSelf: "flex-end",
            marginRight: "0.8rem",
            zIndex: 1,
            cursor: "pointer",
            display: showScrollButton ? "inline-flex" : "none",
          }}
        />
      )}
    </Box>
  )
}
