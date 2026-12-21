import Box from "@mui/material/Box"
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

// Keys whose default action scrolls the feed rather than acting on a child.
const SCROLL_KEYS = new Set(["PageUp", "PageDown", "Home", "End", "ArrowUp", "ArrowDown", " "])

// How far to scroll so a child the user is looking at is fully visible, or
// starts at the top of the view when it is taller than the view. `path` holds the
// elements between the child and what the user interacted with in it.
function keep_in_view_delta(el, node, path) {
  const viewTop = el.getBoundingClientRect().top + el.clientTop
  const view = el.clientHeight
  const span = (element) => {
    const rect = element.getBoundingClientRect()
    return [rect.top - viewTop, rect.bottom - viewTop]
  }
  const reveal = ([top, bottom]) => {
    if (bottom - top <= view) {
      return bottom > view ? bottom - view : Math.min(top, 0)
    }
    // Taller than the view: align the top
    return top
  }
  const [top, bottom] = span(node)
  if (bottom <= 0 || top >= view) {
    return 0
  }
  const delta = reveal([top, bottom])
  if (bottom - top <= view) {
    return delta
  }
  // Aligning the child's top must not cut off the largest part of it around the
  // interaction that fits the view, e.g. a card inside a padded message.
  const part = path.filter((element) => element.isConnected).map(span)
    .filter(([partTop, partBottom]) => partBottom > partTop && partBottom - partTop <= view).pop()
  if (part && (part[0] - delta < 0 || part[1] - delta > view)) {
    return reveal(part)
  }
  return delta
}

export function render({model, view, el}) {
  view.manages_scroll_anchor = true
  const [sx] = model.useState("sx")
  const [scroll_button_threshold] = model.useState("scroll_button_threshold")
  const [scroll_index] = model.useState("scroll_index")
  const [scroll_position, setScrollPosition] = model.useState("scroll_position")
  const [view_latest] = model.useState("view_latest")
  const [keep_in_view] = model.useState("keep_in_view")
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
  const resizeObserverRef = React.useRef(null)
  const childSizesRef = React.useRef(new Map())
  // The child the user last interacted with, kept in view while it resizes until
  // the user scrolls or the feed follows the latest output.
  const keepInViewRef = React.useRef(null)
  const keepInViewEnabledRef = React.useRef(keep_in_view)
  keepInViewEnabledRef.current = keep_in_view
  const distanceFromLatestRef = React.useRef(0)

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
    keepInViewRef.current = null
    pendingScrollLatestRef.current = true
    topAnchorRef.current = null
  }, [])

  const scrollToIndex = React.useCallback((index) => {
    const el = boxRef.current
    if (!el || index === null || index < 0) {
      return
    }
    const child = wrappersRef.current.get(model.objects[index]?.id)
    if (!child) {
      return
    }
    keepInViewRef.current = null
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
    const onScroll = () => {
      distanceFromLatestRef.current = distance_from_latest(el)
      if (syncingScrollRef.current) {
        return
      }
      setScrollPosition(Math.round(el.scrollTop))
      updateScrollButton(el)
      captureTopAnchor(el)
    }
    const childOf = (event) => {
      if (!keepInViewEnabledRef.current) {
        return null
      }
      const path = []
      for (const node of event.composedPath()) {
        const id = node.getAttribute?.("data-feed-child-id")
        if (id != null && wrappersRef.current.get(id) === node) {
          return {id, path, shift: 0}
        }
        if (node instanceof Element) {
          path.push(node)
        }
      }
      return null
    }
    const release = () => {
      keepInViewRef.current = null
    }
    const onPointerDown = (event) => {
      keepInViewRef.current = childOf(event)
    }
    const onKeyDown = (event) => {
      const child = childOf(event)
      const target = event.composedPath()[0]
      const editable = target?.isContentEditable || target?.matches?.("input, textarea, select")
      const scrolls = (
        SCROLL_KEYS.has(event.key) && !event.defaultPrevented && !editable &&
        (event.key !== " " || child === null)
      )
      keepInViewRef.current = scrolls ? null : child
    }
    el.addEventListener("scroll", onScroll)
    el.addEventListener("pointerdown", onPointerDown, true)
    el.addEventListener("keydown", onKeyDown)
    el.addEventListener("wheel", release, {passive: true})
    el.addEventListener("touchmove", release, {passive: true})
    distanceFromLatestRef.current = distance_from_latest(el)
    updateScrollButton(el)
    updateScrollbarWidth(el)
    captureTopAnchor(el)
    return () => {
      el.removeEventListener("scroll", onScroll)
      el.removeEventListener("pointerdown", onPointerDown, true)
      el.removeEventListener("keydown", onKeyDown)
      el.removeEventListener("wheel", release)
      el.removeEventListener("touchmove", release)
    }
  }, [])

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
        // Following the latest output wins over keeping a child in view. The limit applies
        // to the distance the feed would have from the latest output had keeping the child
        // in view not scrolled it, so streaming resumes following while an explicit limit
        // still holds back a scroll after the content grew by more than the limit.
        const limit = msg.scroll_limit ?? null
        const shift = keepInViewRef.current?.shift ?? 0
        const within = limit !== null && boxRef.current && distance_from_latest(boxRef.current) + shift <= limit
        if (scrollToLatest(within ? null : limit)) {
          keepInViewRef.current = null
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
      if (pendingScrollLatestRef.current) {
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

    // A child above the anchor changed height. Browsers with scroll anchoring have
    // already moved the view by then, leaving no residual, otherwise this does it.
    const compensateAbove = (root, order, changedIds) => {
      const anchor = topAnchorRef.current
      const anchorNode = anchor ? wrappersRef.current.get(anchor.id) : null
      if (!anchorNode) {
        return
      }
      const anchorIndex = order.indexOf(anchor.id)
      if (!changedIds.some((id) => order.indexOf(id) < anchorIndex)) {
        return
      }
      const residual = (anchorNode.offsetTop - root.offsetTop - root.scrollTop) - anchor.viewportOffset
      if (Math.abs(residual) >= 1) {
        root.scrollTo({top: root.scrollTop + residual, behavior: "instant"})
        setScrollPosition(Math.round(root.scrollTop))
        updateScrollButton(root)
      }
    }

    const resizeObserver = new ResizeObserver((entries) => {
      const wasAtLatest = distanceFromLatestRef.current <= 1
      const order = model.objects.map((m) => m.id)
      let resized = false
      const changedIds = []
      for (const entry of entries) {
        const node = entry.target
        const {width, height} = entry.contentRect
        const previous = childSizesRef.current.get(node)
        childSizesRef.current.set(node, {width, height})
        if (!previous || Math.abs(previous.height - height) < 1) {
          continue
        }
        const id = node.getAttribute("data-feed-child-id")
        changedIds.push(id)
        const target = keepInViewRef.current
        if (!target) {
          continue
        }
        if (id === target.id) {
          resized = true
        } else if (wasAtLatest && Math.abs(previous.width - width) < 1 && order.indexOf(id) > order.indexOf(target.id)) {
          // The feed follows output below the child (e.g. a new answer streams in), so
          // the user's attention moves on with it.
          keepInViewRef.current = null
        }
      }
      if (keepInViewEnabledRef.current && !pendingScrollLatestRef.current) {
        compensateAbove(root, order, changedIds)
      }
      const target = keepInViewRef.current
      const node = target ? wrappersRef.current.get(target.id) : null
      if (resized && node && keepInViewEnabledRef.current && !pendingScrollLatestRef.current) {
        const delta = keep_in_view_delta(root, node, target.path)
        if (Math.abs(delta) >= 1) {
          const before = root.scrollTop
          root.scrollTo({top: before + delta, behavior: "instant"})
          target.shift += root.scrollTop - before
          setScrollPosition(Math.round(root.scrollTop))
          updateScrollButton(root)
          captureTopAnchor(root)
        }
      }
      distanceFromLatestRef.current = distance_from_latest(root)
    })
    resizeObserverRef.current = resizeObserver

    return () => {
      stopScrollLatestSettlement()
      for (const node of observedNodesRef.current.values()) {
        observer.unobserve(node)
      }
      observedNodesRef.current.clear()
      observer.disconnect()
      observerRef.current = null
      resizeObserver.disconnect()
      resizeObserverRef.current = null
      childSizesRef.current.clear()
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
        resizeObserverRef.current?.unobserve(node)
        childSizesRef.current.delete(node)
        observedNodesRef.current.delete(id)
        if (nextVisible.delete(id)) {
          changedVisible = true
        }
      }
    }

    const target = keepInViewRef.current
    if (target && !currentNodes.has(target.id)) {
      keepInViewRef.current = null
    }

    // Observe any newly mounted nodes.
    const order = model.objects.map((m) => m.id)
    for (const [id, node] of currentNodes) {
      if (observedNodesRef.current.get(id) !== node) {
        if (keepInViewRef.current && order.indexOf(id) > order.indexOf(keepInViewRef.current.id)) {
          // A new child below the one in view takes over the user's attention.
          keepInViewRef.current = null
        }
        observer.observe(node)
        resizeObserverRef.current?.observe(node)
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
  }, [objects])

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
      {scroll_button_threshold > 0 && (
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
