from __future__ import annotations

import typing as t
from collections import defaultdict
from collections.abc import Callable, Iterable, Mapping
from functools import partial

import param
from bokeh.models import Spacer as BkSpacer
from panel._param import Margin
from panel.io.document import hold
from panel.io.resources import CDN_DIST
from panel.io.state import state
from panel.layout.base import (
    _SCROLL_MAPPING,
    ListLike,
    NamedListLike,
    SizingModeMixin,
)
from panel.pane import Markdown, panel
from panel.util import edit_readonly, escape, isIn, param_name
from panel.viewable import Child, Children, Viewable

from ..base import (
    COLORS,
    ColorType,
    HoldHeightTransform,
    LoadingTransform,
    MaterialComponent,
    ThemedTransform,
)
from ..widgets import Button, ToggleIcon

if t.TYPE_CHECKING:
    from bokeh.document import Document
    from bokeh.model import Model
    from bokeh.models.ui.ui_element import UIElement
    from pyviz_comms import Comm


def _acquire_model(obj: Viewable, doc: Document, root: Model, parent: Model, comm: Comm | None) -> Model:
    """
    Returns the model of the object in the given root, reusing an
    existing model if the object is already rendered elsewhere.

    Panel versions which share models between parents reference count
    them via `_acquire_model`, older versions only support reuse.
    """
    if hasattr(obj, "_acquire_model"):
        return obj._acquire_model(doc, root, parent, comm)
    ref = root.ref["id"]
    if ref in obj._models:
        return obj._models[ref][0]
    return obj._get_model(doc, root, parent, comm)


class MaterialLayout(MaterialComponent, SizingModeMixin):

    margin = Margin(default=0, doc="The margin of the layout.")

    __abstract = True

    _esm_transforms = [HoldHeightTransform, LoadingTransform, ThemedTransform]

    _source_transforms = {"objects": None}

    # Parameters that trigger sizing inference. An empty tuple disables inference.
    _sizing_events: t.ClassVar[tuple[str, ...]] = ("objects",)

    def __init__(self, *objects, **params):
        if objects:
            params["objects"] = objects
        super().__init__(**params)

    def _get_model(
        self, doc: Document, root: Model | None = None,
        parent: Model | None = None, comm: Comm | None = None
    ) -> Model:
        model = super()._get_model(doc, root, parent, comm)
        if self._sizing_events:
            props = dict(model.properties_with_values())
            props["sizing_mode"] = self.sizing_mode
            self._apply_sizing(model, props)
        return model

    def _apply_sizing(self, model: Model, props: dict[str, t.Any]) -> None:
        sizing = self._compute_sizing_mode(model.data.objects, props)
        changed = {k: v for k, v in sizing.items() if getattr(model, k) != v}
        if changed:
            model.update(**changed)

    def _update_model(
        self, events: dict[str, param.parameterized.Event], msg: dict[str, t.Any],
        root: Model, model: Model, doc: Document, comm: Comm | None
    ) -> None:
        # Like Panel's own layouts, re-infer the layout's sizing from its
        # children whenever they change, not only on the initial render.
        with hold(doc):
            super()._update_model(events, msg, root, model, doc, comm)
            if not any(e in events for e in self._sizing_events):
                return
            props = {
                prop: getattr(model, prop)
                for prop in ('sizing_mode', 'styles', 'width', 'min_width', 'margin')
            }
            self._apply_sizing(model, props)


class MaterialListLike(MaterialLayout, ListLike):

    scroll: t.Literal["both-auto", "y-auto", "x-auto", "both", "x", "y"] | bool = param.Selector(
        default=False,
        objects=[False, True, "both-auto", "y-auto", "x-auto", "both", "x", "y"],
        doc="""Whether to add scrollbars if the content overflows the size
        of the container. If "both-auto", will only add scrollbars if
        the content overflows in either directions. If "x-auto" or "y-auto",
        will only add scrollbars if the content overflows in the
        respective direction. If "both", will always add scrollbars.
        If "x" or "y", will always add scrollbars in the respective
        direction. If False, overflowing content will be clipped.
        If True, will only add scrollbars in the direction of the container,
        (e.g. Column: vertical, Row: horizontal).""")  # type: ignore[assignment]

    _stylesheets: t.ClassVar[list[str]] = [f'{CDN_DIST}css/listpanel.css']

    __abstract = True

    def _process_param_change(self, params: dict[str, t.Any]) -> dict[str, t.Any]:
        if (scroll := params.get('scroll')):
            css_classes = params.get('css_classes', self.css_classes)
            if scroll in _SCROLL_MAPPING:
                scroll_class = _SCROLL_MAPPING[scroll]
            elif self._direction:
                scroll_class = f'scrollable-{self._direction}'
            else:
                scroll_class = 'scrollable'
            params['css_classes'] = css_classes + [scroll_class]
        return super()._process_param_change(params)


class MaterialNamedListLike(MaterialLayout, NamedListLike):

    _names = param.List(default=[])

    _headers = Children()

    __abstract = True

    def __init__(self, *items: list[t.Any | tuple[str, t.Any]], **params: t.Any):
        if 'objects' in params:
            if items:
                raise ValueError(
                    f'{type(self).__name__} objects should be supplied either '
                    'as positional arguments or as a keyword, not both.'
                )
            items = params.pop('objects')
        MaterialLayout.__init__(self, objects=[i[1] if isinstance(i, tuple) else i for i in items], **params)
        params['objects'], headers, names = self._to_objects_and_names(items)
        self._names = names
        self._headers = headers
        self._panels: defaultdict[str, dict[int, Viewable]] = defaultdict(dict)
        self.param.watch(self._update_names, 'objects')
        # ALERT: Ensure that name update happens first, should be
        #        replaced by watch precedence support in param
        self.param.watchers['objects']['value'].reverse()

    # Panel's NamedListLike.labels returns tuple[str, ...], but a header
    # supplied as a component has no string label here, so entries may be None.
    @property  # type: ignore[override]
    def labels(self) -> tuple[str | None, ...]:
        """
        The labels (e.g. tab or section titles) of the objects, in order.

        An entry is None when its header was supplied as a component
        rather than a string. Assign a sequence with one label per object
        to relabel them in place; a None entry keeps a component header.
        """
        return tuple(self._names)

    @labels.setter
    def labels(self, labels: Iterable[str | None]) -> None:
        labels = list(labels)
        if len(labels) != len(self):
            raise ValueError(
                f'{type(self).__name__} has {len(self)} objects, but '
                f'{len(labels)} labels were supplied.'
            )
        headers = [*self._headers, *([None] * (len(self) - len(self._headers)))]
        self[:] = [
            (header if label is None and header is not None else label, obj)
            for label, header, obj in zip(labels, headers, self.objects, strict=True)
        ]

    def _update_items(self, objects, headers, names, **params) -> None:
        # Updating the names and headers in the same batch as the objects
        # ensures they are validated and synced in a single update.
        self.param.update(objects=objects, _headers=headers, _names=names, **params)

    def _update_names(self, event: param.parameterized.Event) -> None:
        if len(event.new) == len(self._names):
            return
        names, headers = [], []
        for obj in event.new:
            if obj in event.old:
                index = event.old.index(obj)
                names.append(self._names[index])
                headers.append(self._headers[index] if index < len(self._headers) else None)
            else:
                names.append(obj.name)
                headers.append(None)
        self.param.update(_names=names, _headers=headers)

    def _index_updates(self, n: int, removed: int | None = None) -> dict[str, t.Any]:
        """
        Returns parameter updates which keep index based parameters
        valid for n objects and, if an object was removed, pointing
        at the same objects.
        """
        return {}

    def _to_object_and_name(self, item):
        if isinstance(item, tuple):
            name, item = item
        else:
            name = getattr(item, 'name', None)
        if isinstance(name, Viewable):
            header = name
            name = None
            pane = panel(item)
        else:
            header = None
            pane = item if isinstance(item, Viewable) else panel(item, name=name)
            name = param_name(pane.name) if name is None else name
        return pane, header, name

    def _to_objects_and_names(self, items):
        if items:
            objs, headers, names = (list(i) for i in zip(*(self._to_object_and_name(item) for item in items), strict=False))
        else:
            objs, headers, names = [], [], []
        if self._param__private.initialized:
            return objs, headers, names
        return objs, names

    def __setitem__(self, index, panes):
        new_objects, headers, names = list(self), list(self._headers), list(self._names)
        if isinstance(index, slice):
            new_objects[index], headers[index], names[index] = self._to_objects_and_names(panes)
        else:
            new_objects[index], headers[index], names[index] = self._to_object_and_name(panes)
        self._update_items(new_objects, headers, names)

    def append(self, pane: t.Any) -> None:
        """
        Appends an object to the tabs.

        Parameters
        ----------
        obj (object): Panel component to add as a tab.
        """
        new_object, new_header, new_name = self._to_object_and_name(pane)
        self._update_items(
            [*self, new_object], [*self._headers, new_header], [*self._names, new_name]
        )

    def clear(self) -> None:
        """
        Clears the tabs.
        """
        self._update_items([], [], [], **self._index_updates(0))

    def extend(self, panes: Iterable[t.Any]) -> None:
        """
        Extends the the tabs with a list.

        Parameters
        ----------
        objects (list): List of panel components to add as tabs.
        """
        new_objects, new_headers, new_names = self._to_objects_and_names(panes)
        self._update_items(
            [*self, *new_objects], [*self._headers, *new_headers], [*self._names, *new_names]
        )

    def insert(self, index: int, pane: t.Any) -> None:
        """
        Inserts an object in the tabs at the specified index.

        Parameters
        ----------
        index (int): Index at which to insert the object.
        object (object): Panel components to insert as tabs.
        """
        new_object, new_header, new_name = self._to_object_and_name(pane)
        new_objects, headers, names = list(self), list(self._headers), list(self._names)
        new_objects.insert(index, new_object)
        headers.insert(index, new_header)
        names.insert(index, new_name)
        self._update_items(new_objects, headers, names)

    def pop(self, index: int = -1) -> Viewable:
        """
        Pops an item from the tabs by index.

        Parameters
        ----------
        index (int): The index of the item to pop from the tabs.
        """
        new_objects, headers, names = list(self), list(self._headers), list(self._names)
        obj = new_objects.pop(index)
        headers.pop(index)
        names.pop(index)
        index = index % (len(new_objects) + 1)
        self._update_items(
            new_objects, headers, names, **self._index_updates(len(new_objects), index)
        )
        return obj

    def remove(self, pane: Viewable) -> None:
        """
        Removes an object from the tabs.

        Parameters
        ----------
        obj (object): The object to remove from the tabs.
        """
        if pane not in self.objects:
            raise ValueError(f'{pane!r} is not in list')
        self.pop(self.objects.index(pane))

    def reverse(self) -> None:
        """
        Reverses the tabs.
        """
        self._update_items(self.objects[::-1], self._headers[::-1], self._names[::-1])


class Column(MaterialListLike):
    """
    The `Column` layout arranges its contents vertically.
    """

    auto_scroll_limit = param.Integer(bounds=(0, None), doc="""
        Max pixel distance from the latest object in the Column to
        activate automatic scrolling upon update. Setting to 0
        disables auto-scrolling.""")

    scroll_button_threshold = param.Integer(bounds=(0, None), doc="""
        Min pixel distance from the latest object in the Column to
        display the scroll button. Setting to 0
        disables the scroll button.""")

    scroll_position = param.Integer(default=0, doc="""
        Current scroll position of the Column. Setting this value
        will update the scroll position of the Column. Setting to
        0 will scroll to the top.""")

    scroll_index = param.Integer(default=None, allow_None=True, doc="""
        Index of the object to scroll to. Setting this value will
        scroll the Column to the object at the given index.""")

    view_latest = param.Boolean(default=False, doc="""
        Whether to scroll to the latest object on init. If not
        enabled the view will be on the first object.""")

    scroll_button_click = param.Event(doc="""
        Triggered when the scroll-to-latest button is clicked.""")

    _event = "dom_event"
    _rename: t.ClassVar[Mapping[str, str | None]] = {"scroll_button_click": None}

    _direction = "vertical"
    _esm_base = "Box.jsx"
    _constants = {"direction": "column", "loading_inset": 0}

    def __init__(self, *objects, **params):
        click_handler = params.pop("on_click", None)
        super().__init__(*objects, **params)
        if click_handler:
            self.on_click(click_handler)

    def _handle_click(self, event=None):
        self.param.trigger("scroll_button_click")

    def on_click(self, callback: Callable[[param.parameterized.Event], None | t.Awaitable[None]]) -> param.parameterized.Watcher:
        """
        Register a callback invoked when the scroll-to-latest button is clicked.
        """
        return self.param.watch(callback, "scroll_button_click", onlychanged=False)

    def scroll_to(self, index: int):
        """
        Scrolls to the child at the provided index.

        Parameters
        ----------
        index: int
            Index of the child object to scroll to.
        """
        self._send_msg({"type": "scroll_to", "index": index})


class Feed(Column):
    """
    The `Feed` layout is a buffered `Column` optimized for long, dynamic lists.
    """

    load_buffer = param.Integer(default=10, bounds=(0, None), doc="""
        The number of objects loaded on each side of the visible objects.
        When scrolled halfway into the buffer, the feed will automatically
        load additional objects while unloading objects on the opposite side.""")

    keep_in_view = param.Boolean(default=True, doc="""
        Whether to keep the child the user last clicked or typed in visible
        when its height changes, e.g. when it switches to a taller tab. The
        feed scrolls just enough to show the whole child, or aligns its top
        when it is taller than the feed. Scrolling the feed or following the
        latest output stops it until the next interaction.""")

    scroll: t.Literal["both-auto", "y-auto", "x-auto", "both", "x", "y"] | bool = param.Selector(
        default="y",
        objects=[False, True, "both-auto", "y-auto", "x-auto", "both", "x", "y"],
        doc="""Whether to add scrollbars if the content overflows the size
        of the container. If "both-auto", will only add scrollbars if
        the content overflows in either directions. If "x-auto" or "y-auto",
        will only add scrollbars if the content overflows in the
        respective direction. If "both", will always add scrollbars.
        If "x" or "y", will always add scrollbars in the respective
        direction. If False, overflowing content will be clipped.
        If True, will only add scrollbars in the direction of the container,
        (e.g. Column: vertical, Row: horizontal).""")  # type: ignore[assignment]

    visible_children = param.List(default=[], item_type=str, doc="""
        Internal list of currently visible frontend child model ids.""")

    visible_range = param.Range(readonly=True, doc="""
        Read-only upper and lower bounds of the currently visible feed objects.
        This range is automatically updated based on scrolling.""")

    _message_count = param.Integer(default=None, allow_refs=True, doc="""
        Internal chat message total, excluding the placeholder. None for ordinary feeds.""")

    _window_start = param.Integer(default=0, doc="""
        Index of the first child in the browser's buffered window.""")

    _esm_base = "Feed.jsx"
    _rename: t.ClassVar[dict[str, str | None]] = {
        **Column._rename, "load_buffer": None, "visible_range": None,
    }

    def __init__(self, *objects, **params):
        for height_param in ("height", "min_height", "max_height"):
            if height_param in params:
                break
        else:
            # Set a default height to ensure a bounded scroll viewport.
            params["height"] = 300

        super().__init__(*objects, **params)
        self._last_synced: tuple[int, int] | None = None
        self.param.watch(self._trigger_view_latest, "objects")

    @param.depends("visible_range", "load_buffer", watch=True)
    def _trigger_get_objects(self):
        if self.visible_range is None or self._last_synced is None:
            return

        # visible start, end / synced start, end
        vs, ve = self.visible_range
        ss, se = self._last_synced
        half_buffer = self.load_buffer // 2

        top_trigger = (vs - ss) < half_buffer
        bottom_trigger = (se - ve) < half_buffer
        invalid_trigger = (
            # Prevent being trapped with too few rendered children.
            ve - vs < self.load_buffer and
            ve - vs < len(self.objects)
        )
        if top_trigger or bottom_trigger or invalid_trigger:
            self.param.trigger("objects")

    def _trigger_view_latest(self, event):
        if (
            event.type == "triggered" or not self.view_latest or self._message_count is not None or
            not event.new or event.new[-1] in event.old
        ):
            return
        self.scroll_to_latest()

    @property
    def _synced_range(self) -> tuple[int, int]:
        n = len(self.objects)
        if self.visible_range:
            return (  # type: ignore[return-value]
                max(self.visible_range[0] - self.load_buffer, 0),
                min(self.visible_range[-1] + self.load_buffer, n),
            )
        if self.view_latest:
            return (max(n - self.load_buffer * 2, 0), n)
        return (0, min(self.load_buffer, n))

    def _process_property_change(self, msg):
        if "visible_children" in msg:
            visible = msg["visible_children"]
            for model, _ in self._models.values():
                refs = [c.ref["id"] for c in getattr(model.data, "objects", [])]
                if visible and visible[0] in refs:
                    indexes = sorted(refs.index(v) for v in visible if v in refs)
                    break
            else:
                return super()._process_property_change(msg)

            offset = self._last_synced[0] if self._last_synced is not None else self._synced_range[0]
            n = len(self.objects)
            visible_range = [
                max(offset + indexes[0], 0),
                min(offset + indexes[-1] + 1, n),
            ]
            if visible_range[0] >= visible_range[1]:
                visible_range[0] = max(visible_range[1] - self.load_buffer, 0)
            with edit_readonly(self):
                self.visible_range = tuple(visible_range)
        return super()._process_property_change(msg)

    def _process_param_change(self, msg):
        msg.pop("visible_range", None)
        return super()._process_param_change(msg)

    def _get_child_model(  # type: ignore[return-value]
        self, child: Viewable, doc: Document, root: Model, parent: Model,
        comm: Comm | None
    ) -> tuple[list[UIElement] | UIElement | None, list[UIElement]]:
        if child is not self.objects:
            return super()._get_child_model(child, doc, root, parent, comm)

        # If no previously visible objects are visible now, reset the visible range.
        events = self._in_process__events.get(doc, {})
        if (
            self._last_synced and
            "visible_range" not in events and
            not any(isIn(obj, self.objects) for obj in child[slice(*self._last_synced)])
        ):
            with edit_readonly(self):
                self.visible_range = None

        from panel.pane.base import RerenderError
        new_models, old_models = [], []
        self._last_synced = self._synced_range
        if self._message_count is not None:
            parent.data._window_start = self._last_synced[0]

        current_objects = list(self.objects)  # type: ignore[call-overload]
        ref = root.ref["id"]
        for i in range(*self._last_synced):
            pane = current_objects[i]
            if ref in pane._models:
                old_models.append(pane._models[ref][0])
            try:
                model = _acquire_model(pane, doc, root, parent, comm)
            except RerenderError as e:
                if e.layout is not None and e.layout is not self:
                    raise e
                e.layout = None
                return self._get_child_model(current_objects[:i], doc, root, parent, comm)
            new_models.append(model)
        return new_models, old_models  # type: ignore[return-value]

    def _move_to_latest(self) -> None:
        """
        Moves the visible range to the latest objects.
        """
        if not self.visible_range:
            return

        # The window synced from this range ends at the latest object and keeps
        # the full load_buffer above it.
        n = len(self.objects)
        n_visible = max(self.visible_range[-1] - self.visible_range[0], 1)
        with edit_readonly(self):
            self.visible_range = (max(n - n_visible, 0), n)

    def _handle_click(self, event=None):
        self.scroll_to_latest()
        super()._handle_click(event)

    def _handle_msg(self, msg: dict[str, t.Any]) -> None:
        if msg.get("type") == "request_latest":
            self.scroll_to_latest(scroll_limit=msg.get("scroll_limit"))
        elif msg.get("type") == "at_latest" and self.objects:
            # The frontend scrolled to the newest child it has, which may be
            # behind the server, so the window follows the newest object.
            n = len(self.objects)
            with edit_readonly(self):
                self.visible_range = (n - 1, n)

    def scroll_to_latest(self, scroll_limit: float | None = None) -> None:
        """
        Scrolls the Feed to the latest entry.

        Parameters
        ----------
        scroll_limit : float, optional
            Maximum pixel distance from the latest object in the Feed to
            trigger scrolling. If the distance exceeds this limit, scrolling will not occur.
            If this is not set, it will always scroll to the latest while setting this to 0 disables scrolling.
        """
        rerender = bool(self._last_synced and self._last_synced[-1] < len(self.objects))
        # A limited request must not replace the reader's window before the
        # browser has decided whether to follow. It reports at_latest if it does.
        if rerender and (scroll_limit is None or self._message_count is None):
            self._move_to_latest()
        self._send_msg({"type": "scroll_latest", "rerender": rerender, "scroll_limit": scroll_limit})


class Row(MaterialListLike):
    """
    The `Row` layout arranges its contents horizontally.
    """

    _direction = "horizontal"
    _esm_base = "Box.jsx"
    _constants = {"direction": "row", "loading_inset": 0}


class FlexBox(MaterialListLike):
    """
    The `FlexBox` layout arranges its contents in a flex container.
    """

    align_content: t.Literal[
        'normal', 'flex-start', 'flex-end', 'center', 'space-between',
        'space-around', 'space-evenly', 'stretch', 'start', 'end',
        'baseline', 'first baseline', 'last baseline'
    ] = param.Selector(default='flex-start', objects=[
        'normal', 'flex-start', 'flex-end', 'center', 'space-between',
        'space-around', 'space-evenly', 'stretch', 'start', 'end',
        'baseline', 'first baseline', 'last baseline'], doc="""
        Defines how a flex container's lines align when there is extra
        space in the cross-axis.""")  # type: ignore[assignment]

    align_items: t.Literal[
        'stretch', 'flex-start', 'flex-end', 'center', 'baseline',
        'first baseline', 'last baseline', 'start', 'end',
        'self-start', 'self-end'
    ] = param.Selector(default='flex-start', objects=[
        'stretch', 'flex-start', 'flex-end', 'center', 'baseline',
        'first baseline', 'last baseline', 'start', 'end',
        'self-start', 'self-end'], doc="""
        Defines the default behavior for how flex items are laid
        out along the cross axis on the current line.""")  # type: ignore[assignment]

    flex_direction: t.Literal['row', 'row-reverse', 'column', 'column-reverse'] = param.Selector(default='row', objects=[
        'row', 'row-reverse', 'column', 'column-reverse'], doc="""
        This establishes the main-axis, thus defining the direction
        flex items are placed in the flex container.""")  # type: ignore[assignment]

    flex_wrap: t.Literal['nowrap', 'wrap', 'wrap-reverse'] = param.Selector(default='wrap', objects=[
        'nowrap', 'wrap', 'wrap-reverse'], doc="""
        Whether and how to wrap items in the flex container.""")  # type: ignore[assignment]

    gap = param.String(default='', doc="""
        Defines the spacing between flex items, supporting various units (px, em, rem, %, vw/vh).""")

    justify_content: t.Literal[
        'flex-start', 'flex-end', 'center', 'space-between', 'space-around',
        'space-evenly', 'start', 'end', 'left', 'right'
    ] = param.Selector(default='flex-start', objects=[
        'flex-start', 'flex-end', 'center', 'space-between', 'space-around',
        'space-evenly', 'start', 'end', 'left', 'right'], doc="""
        Defines the alignment along the main axis.""")  # type: ignore[assignment]

    _esm_base = "Box.jsx"
    _constants = {"direction": "flex"}

    def __init__(self, *objects, **params):
        # Children with no fixed size would otherwise collapse a row to zero width.
        # Columns keep their content height: stretching them made nested columns
        # split the parent's height and, with flex_wrap='wrap', lay out side by side.
        if 'sizing_mode' not in params and params.get('flex_direction', self.flex_direction).startswith('row'):
            params['sizing_mode'] = 'stretch_width'
        super().__init__(*objects, **params)


class PaperMixin(param.Parameterized):
    """
    Baseclass adding Paper parameters to a layout.
    """

    elevation = param.Integer(default=1, bounds=(0, None), doc="Elevation of the paper surface.")

    raised = param.Boolean(default=True, doc="Whether the layout is raised visually.")

    square = param.Boolean(default=False, doc="Whether to disable rounded corners.")

    variant: t.Literal["elevation", "outlined"] = param.Selector(
        objects=["elevation", "outlined"], default="elevation",
        doc="Variant style of the paper surface.")  # type: ignore[assignment]

    _abstract = True


class Paper(MaterialListLike, PaperMixin):
    """
    Paper implements a container for displaying content on an elevated surface.

    :References:

    - https://panel-material-ui.holoviz.org/reference/layouts/Paper.html
    - https://mui.com/material-ui/react-paper/

    :Example:
    >>> Paper(name="Paper", objects=[1, 2, 3], elevation=10, width=200, height=200)
    """

    direction: t.Literal["row", "column", "column-reverse", "row-reverse"] = param.Selector(
        objects=["row", "column", "column-reverse", "row-reverse"], default="column",
        doc="Direction of content arrangement in the paper.")  # type: ignore[assignment]

    margin = Margin(default=0, doc="The margin of the layout.")

    _esm_base = "Paper.jsx"


class FloatPanel(MaterialListLike, PaperMixin):
    """A draggable, floating Paper surface for Panel and Material UI content.

    Drag the empty surface to move the panel without blocking its children.
    Position it relative to its parent or the viewport using named anchors.

    :Example:

    >>> FloatPanel("Content", position="center", contained=False)
    """

    contained = param.Boolean(default=True, doc="""
        Whether to position the panel within its parent rather than the viewport.""")

    position: t.Literal[
        "center", "left-top", "center-top", "right-top", "right-center",
        "right-bottom", "center-bottom", "left-bottom", "left-center",
    ] = param.Selector(default="right-top", objects=[
        "center", "left-top", "center-top", "right-top", "right-center",
        "right-bottom", "center-bottom", "left-bottom", "left-center",
    ], doc="Initial position within the parent or viewport.")  # type: ignore[assignment]

    offsetx = param.Integer(default=0, doc="Horizontal offset in pixels from the selected position.")

    offsety = param.Integer(default=0, doc="Vertical offset in pixels from the selected position.")

    controls = param.ListSelector(default=["minimize", "maximize", "close"],
                                  objects=["minimize", "maximize", "close"], doc="""
        Title-bar controls to display. Set to an empty list to hide all controls.""")

    status: t.Literal[
        "normalized", "maximized", "minimized", "smallified", "smallifiedmax", "closed",
    ] = param.Selector(default="normalized", objects=[
        "normalized", "maximized", "minimized", "smallified", "smallifiedmax", "closed",
    ], doc="Current window state of the floating panel.")  # type: ignore[assignment]

    _esm_base = "FloatPanel.jsx"

    # The surface floats above the page, so its height never moves the layout.
    _esm_transforms = [LoadingTransform, ThemedTransform]


class Container(MaterialListLike):
    """
    The `Container` layout centers your content horizontally. It's the most basic layout element.

    :References:

    - https://panel-material-ui.holoviz.org/reference/layouts/Container.html
    - https://mui.com/material-ui/react-container/

    :Example:

    >>> Container(some_widget, some_pane, some_python_object, title='Container')
    """

    disable_gutters = param.Boolean(default=False, doc="""
        If `True`, the container will not have gutters.""")

    fixed = param.Boolean(default=False, doc="""
        Set the max-width to match the min-width of the current breakpoint.
        This is useful if you'd prefer to design for a fixed set of sizes
        instead of trying to accommodate a fully fluid viewport.""")

    sizing_mode: str | None = param.Selector(default='stretch_width')  # type: ignore[assignment]

    width_option: t.Literal["xs", "sm", "md", "lg", "xl"] | bool = param.Selector(
        objects=["xs", "sm", "md", "lg", "xl", False], default="lg",
        doc="Width option for the container.")  # type: ignore[assignment]

    _esm_base = "Container.jsx"


class MaterialWrapper(MaterialListLike):
    """
    Provides the Material theme to a component which does not render one
    itself, e.g. a classic Panel component at the root of a notebook output,
    so it resolves the same theme variables as in a served application.
    """

    _esm_base = "MaterialWrapper.jsx"


class Grid(MaterialListLike):
    """
    The `Grid` layout is a two-dimensional layout that allows arranging items in a grid.

    :References:

    - https://panel-material-ui.holoviz.org/reference/layouts/Grid.html
    - https://mui.com/material-ui/react-grid/

    :Example:

    >>> Grid(some_widget, some_pane, some_python_object, title='Grid')
    """

    container = param.Boolean(default=False, doc="""
        Whether the grid should be a container.""")

    columns = param.ClassSelector(default=12, class_=(int, dict), doc="""
        The number of columns to display in the grid.""")

    column_spacing = param.Number(default=None, doc="""
        The spacing between the columns in the grid. Overrides the `spacing` parameter.""")

    direction: t.Literal["row", "column", "column-reverse", "row-reverse"] = param.Selector(
        objects=["row", "column", "column-reverse", "row-reverse"], default="row",
        doc="Direction of grid arrangement.")  # type: ignore[assignment]

    row_spacing = param.Number(default=None, doc="""
        The spacing between the rows in the grid. Overrides the `spacing` parameter.""")

    size = param.ClassSelector(default=None, class_=(int, str, dict), doc="""
        The size of the grid. Overrides the `columns` parameter.""")

    spacing = param.Number(default=0, doc="""
        The spacing between the columns and rows in the grid.""")

    _esm_base = "Grid.jsx"


class MaterialDynamicNamedListLike(MaterialNamedListLike):
    """
    Base class for named layouts which display a subset of their
    objects, determined by the `active` parameter, and can optionally
    defer rendering of inactive objects.
    """

    dynamic = param.Boolean(default=False, doc="""
        Whether the contents should be rendered dynamically,
        i.e. only when they are active.""")

    __abstract = True

    def __init__(self, *objects, **params):
        super().__init__(*objects, **params)
        # One placeholder per root and position, so that switching only
        # replaces the models of the objects that were (de)activated.
        self._placeholders: dict[str, dict[int, BkSpacer]] = {}
        self.param.watch(self._clamp_indices, 'objects')

    def _clamp_indices(self, event: param.parameterized.Event):
        # A trigger (e.g. a dynamic re-render on an active change) leaves
        # the objects unchanged, so indices are only clamped on real changes.
        if event.old is event.new:
            return
        if (updates := self._index_updates(len(event.new))):
            self.param.update(updates)

    @staticmethod
    def _shift_indices(indices: list[int], n: int, removed: int | None) -> list[int]:
        shifted = []
        for i in indices:
            if removed is not None:
                if i == removed:
                    continue
                elif i > removed:
                    i -= 1
            if 0 <= i < n:
                shifted.append(i)
        return shifted

    def _index_updates(self, n: int, removed: int | None = None) -> dict[str, t.Any]:
        disabled = self._shift_indices(self.disabled, n, removed)
        return {} if disabled == self.disabled else {'disabled': disabled}

    def _is_active(self, index: int) -> bool:
        raise NotImplementedError

    @param.depends("active", watch=True)
    def _trigger_children(self):
        if self.dynamic:
            self.param.trigger("objects")

    def _cleanup(self, root: Model | None = None) -> None:
        if root:
            self._placeholders.pop(root.ref['id'], None)
        super()._cleanup(root)

    def _get_child_model(self, child, doc, root, parent, comm):
        # Other children, e.g. the headers, are always rendered
        if child is not self.objects:
            return super()._get_child_model(child, doc, root, parent, comm)
        ref = root.ref["id"]
        placeholders = self._placeholders.setdefault(ref, {})
        for i in [i for i in placeholders if i >= len(child)]:
            del placeholders[i]
        models, old_models = [], []
        for i, sv in enumerate(child):
            if self.dynamic and not self._is_active(i):
                if i not in placeholders:
                    placeholders[i] = BkSpacer()
                model = placeholders[i]
            else:
                if ref in sv._models:
                    old_models.append(sv._models[ref][0])
                model = _acquire_model(sv, doc, root, parent, comm)
            models.append(model)
        return models, old_models


class Card(MaterialNamedListLike, PaperMixin):
    """
    A `Card` layout allows arranging multiple panel objects in a
    collapsible, vertical container with a header bar.

    :References:

    - https://panel-material-ui.holoviz.org/reference/layouts/Card.html
    - https://panel.holoviz.org/reference/layouts/Card.html
    - https://mui.com/material-ui/react-card/

    :Example:

    >>> Card(some_widget, some_pane, some_python_object, title='Card')
    """

    collapsed = param.Boolean(default=False, doc="""
        Whether the contents of the Card are collapsed.""")

    collapsible = param.Boolean(default=True, doc="""
        Whether the Card should be expandable and collapsible.""")

    header = Child(doc="""
        A Panel component to display in the header bar of the Card.
        Will override the given title if defined.""")

    header_background = param.Color(doc="""
        The background color of the Card header.""")

    header_color = param.Color(doc="""
        The text color of the Card header.""")

    header_css_classes = param.List(doc="""
        List of CSS classes to apply to CardHeader component.""")

    hide_header = param.Boolean(default=False, doc="Whether to hide the card header.")

    outlined = param.Boolean(default=True, doc="Whether the card is outlined.")

    title = param.String(doc="""
        A title to be displayed in the Card header, will be overridden
        by the header if defined.""")

    title_css_classes = param.List(doc="""
        List of CSS classes to apply to CardTitle component.""")

    title_variant = param.String(default="h3", doc="""
        The text variant of the Card header title.""")

    _direction = "vertical"
    _esm_base = "Card.jsx"

    _rename: t.ClassVar[Mapping[str, str | None]] = {"objects": "objects", "title": "title", "header": "header"}

    def select(self, selector: type | Callable[[Viewable], bool] | None = None) -> list[Viewable]:
        return ([] if self.header is None else self.header.select(selector)) + super().select(selector)


class Details(MaterialNamedListLike, PaperMixin):
    """
    A `Details` layout allows arranging multiple panel objects in a
    compact, collapsible container with three expansion states:
    collapsed, expanded (with scrollable area), and fully expanded.

    :References:

    - https://panel-material-ui.holoviz.org/reference/layouts/Details.html

    :Example:

    >>> Details(some_widget, some_pane, some_python_object, title='Details')
    """

    collapsed = param.Boolean(default=True, doc="""
        Whether the contents of the Details are collapsed.""")

    fully_expanded = param.Boolean(default=False, doc="""
        Whether the Details are fully expanded (no scrollable area).
        Only applies when collapsed is False.""")

    header = Child(doc="""
        A Panel component to display in the header bar of the Details.
        Will override the given title if defined.""")

    header_background = param.Color(doc="""
        The background color of the Details header.""")

    header_color = param.Color(doc="""
        The text color of the Details header.""")

    header_css_classes = param.List(doc="""
        List of CSS classes to apply to DetailsHeader component.""")

    hide_header = param.Boolean(default=False, doc="Whether to hide the details header.")

    outlined = param.Boolean(default=True, doc="Whether the details is outlined.")

    scrollable_height = param.Integer(default=150, allow_None=True, doc="""
        Height of the scrollable area before it is fully expanded.""")

    title = param.String(doc="""
        A title to be displayed in the Details header, will be overridden
        by the header if defined.""")

    title_css_classes = param.List(doc="""
        List of CSS classes to apply to DetailsTitle component.""")

    _direction = "vertical"
    _esm_base = "Details.jsx"

    _rename: t.ClassVar[Mapping[str, str | None]] = {"objects": "objects", "title": "title", "header": "header"}

    def select(self, selector: type | Callable[[Viewable], bool] | None = None) -> list[Viewable]:
        return ([] if self.header is None else self.header.select(selector)) + super().select(selector)


class Accordion(MaterialDynamicNamedListLike, PaperMixin):
    """
    The `Accordion` layout is a type of `Card` layout that allows switching
    between multiple objects by clicking on the corresponding card header.

    The labels for each card will default to the `name` parameter of the card's
    contents, but may also be defined explicitly as part of a tuple.

    `Accordion` has a list-like API that allows
    interactively updating and modifying the cards using the methods `append`,
    `extend`, `clear`, `insert`, `pop`, `remove` and `__setitem__`.

    :References:

    - https://panel-material-ui.holoviz.org/reference/layouts/Accordion.html
    - https://panel.holoviz.org/reference/layouts/Accordion.html
    - https://mui.com/material-ui/react-accordion/

    :Example:

    >>> Accordion(("Card 1", "Card 1 objects"), ("Card 2", "Card 2 objects"))
    """

    active_header_color = param.Color(doc="""
        The text color of the active Card header.""")

    active_header_background = param.Color(doc="""
        The background color of the active Card header.""")

    active = param.List(default=[], doc="""
        List of indexes of active cards.""")

    disabled = param.List(default=[], doc="""
        List of indexes of disabled cards.""")

    disable_gutters = param.Boolean(default=False, doc="""
        Whether to disable margins between expanded sections.""")

    dynamic = param.Boolean(default=False, doc="""
        Whether the card contents should be rendered dynamically,
        i.e. only when the card is expanded.""")

    header_background = param.Color(doc="""
        The background color of the Card header.""")

    header_color = param.Color(doc="""
        The text color of the Card header.""")

    title_variant = param.String(default="h3", doc="""
        The text variant of the Accordion header titles.""")

    toggle = param.Boolean(default=False, doc="""
        Whether to toggle between active cards or allow multiple cards""")

    _esm_base = "Accordion.jsx"

    def __init__(self, *objects, **params):
        if "objects" not in params:
            params["objects"] = objects
        super().__init__(**params)

    def _index_updates(self, n: int, removed: int | None = None) -> dict[str, t.Any]:
        updates = super()._index_updates(n, removed)
        active = self._shift_indices(self.active, n, removed)
        if active != self.active:
            updates['active'] = active
        return updates

    def _is_active(self, index: int) -> bool:
        return index in self.active


class Tabs(MaterialDynamicNamedListLike):
    """
    The `Tabs` layout allows switching between multiple objects by clicking
    on the corresponding tab header.

    Tab labels may be defined explicitly as part of a tuple or will be
    inferred from the `name` parameter of the tab's contents.

    Like `Accordion`, `Tabs` has a list-like API with methods to
    `append`, `extend`, `clear`, `insert`, `pop`, `remove` and `__setitem__`,
    which make it possible to interactively update and modify the tabs.

    :References:

    - https://panel-material-ui.holoviz.org/reference/layouts/Tabs.html
    - https://panel.holoviz.org/reference/layouts/Tabs.html
    - https://mui.com/material-ui/react-tabs/

    :Example:

    >>> Tabs(("Tab 1", "Tab 1 objects"), ("Tab 2", "Card 2 objects"))

    """
    active = param.Integer(default=0, bounds=(0, None), doc="""
        Index of the currently displayed objects.""")

    closable = param.Boolean(default=False, doc="""
        Whether to display an icon to allow closing and thereby
        removing a tab.""")

    centered = param.Boolean(default=False, doc="""
        Whether the tabs should be centered.""")

    color: ColorType = param.Selector(default="primary", objects=COLORS, doc="Color of the tabs component.")  # type: ignore[assignment]

    disabled = param.List(default=[], item_type=int, doc="""
        List of indexes of disabled tabs.""")

    dynamic = param.Boolean(default=False, doc="""
        Whether the tab contents should be rendered dynamically,
        i.e. only when the tab is active.""")

    tabs_location: t.Literal["above", "below", "left", "right"] = param.ObjectSelector(
        default="above",
        objects=["above", "below", "left", "right"],
        doc="""
        The location of the tabs relative to the tab contents.""",
    )  # type: ignore[assignment]

    wrapped = param.Boolean(default=False, doc="""
        Whether the tab labels should be wrapped.""")

    _direction = "vertical"
    _esm_base = "Tabs.jsx"

    def __init__(self, *objects, **params):
        if "objects" not in params:
            params["objects"] = objects
        super().__init__(**params)

    def _index_updates(self, n: int, removed: int | None = None) -> dict[str, t.Any]:
        updates = super()._index_updates(n, removed)
        active = self.active
        if removed is not None and (removed < active or active >= n):
            active -= 1
        active = max(min(active, n - 1), 0)
        if active != self.active:
            updates['active'] = active
        return updates

    def _is_active(self, index: int) -> bool:
        return index == self.active

    def _handle_msg(self, msg):
        if msg.get('type') == 'close':
            obj_id = msg['id']
            index = msg.get('index')
            for model, _ in self._models.values():
                if model is None:
                    continue
                objects = model.data.objects
                # The same object may be listed more than once, so the index
                # the frontend reports is preferred if it still matches.
                if isinstance(index, int) and 0 <= index < len(objects) and objects[index].id == obj_id:
                    self.pop(index)
                    return
                for i, obj_model in enumerate(objects):
                    if obj_model.id == obj_id:
                        self.pop(i)
                        return


class Divider(MaterialListLike):
    """
    A `Divider` separates components with a horizontal or vertical line.
    By default it spans the width of a `Column` or, for a vertical
    divider, the height of a `Row`.

    :References:

    - https://panel.holoviz.org/reference/layouts/Divider.html
    - https://mui.com/material-ui/react-divider/

    :Example:

    >>> Column("Above", Divider(), "Below")
    """

    orientation: t.Literal["horizontal", "vertical"] = param.Selector(
        objects=["horizontal", "vertical"], default="horizontal",
        doc="Orientation of the divider.")  # type: ignore[assignment]

    variant: t.Literal["fullWidth", "inset", "middle"] = param.Selector(
        objects=["fullWidth", "inset", "middle"], default="fullWidth",
        doc="Variant style of the divider.")  # type: ignore[assignment]

    _esm_base = "Divider.jsx"

    # Labels should not determine which axis stretches.
    _sizing_events = ()

    _stylesheets = [*MaterialListLike._stylesheets, '.divider { display: grid; height: 100%; align-items: start; }']

    def __init__(self, *objects, **params):
        # Ignore global sizing, but let Panel infer fixed sizing from explicit dimensions.
        if not (
            params.get('width') is not None and params.get('height') is not None and
            params.get('width_policy') is None and params.get('height_policy') is None
        ):
            params.setdefault('sizing_mode', type(self).sizing_mode)
        super().__init__(*objects, **params)

    def _process_param_change(self, params: dict[str, t.Any]) -> dict[str, t.Any]:
        props = super()._process_param_change(params)
        # Stretch the rule without making its parent layout responsive.
        if {'orientation', 'sizing_mode', 'width', 'height', 'width_policy', 'height_policy'} & params.keys():
            props.update(width_policy=self.width_policy, height_policy=self.height_policy)
            axis = 'width' if self.orientation == 'horizontal' else 'height'
            policy = f'{axis}_policy'
            if self.sizing_mode is None and getattr(self, axis) is None and props[policy] == 'auto':
                props[policy] = 'max'
        return props


class Alert(MaterialListLike):
    """
    An `Alert` displays messages, such as warnings, errors, success messages,
    or informational updates. It provides a visually distinct way to inform users about
    the system's status.

    :References:

    - https://panel-material-ui.holoviz.org/reference/global/Notifications.html
    - https://mui.com/material-ui/react-alert/

    :Example:

    >>> Alert(title="This is an alert")
    """

    alert_type: ColorType = param.Selector(objects=COLORS, default="primary", doc="""
        The type of the alert.""")  # type: ignore[assignment]

    closed = param.Boolean(default=False, doc="""
        Whether the alert is closed.""")

    closeable = param.Boolean(default=False, doc="""
        Whether the alert is closeable.""")

    severity: t.Literal["error", "warning", "info", "success"] = param.Selector(objects=["error", "warning", "info", "success"], default="success", doc="""
        The severity of the alert.""")  # type: ignore[assignment]

    object = param.String(default="", doc="""
        The object to display in the alert.""")

    title = param.String(default=None, doc="""
        The title of the alert.""")

    variant: t.Literal["filled", "outlined"] = param.Selector(default="outlined", objects=["filled", "outlined"], doc="""
        The variant of the alert.""")  # type: ignore[assignment]

    _esm_base = "Alert.jsx"

    def _process_param_change(self, params):
        if 'object' in params:
            obj = params['object']
            if obj is None:
                obj = ''
            parser = Markdown._get_parser('markdown-it', ())
            html = parser.render(obj)
            params['object'] = escape(html)
        return super()._process_param_change(params)


_OVERLAY_HOST = {
    "sizing_mode": "fixed", "width": 0, "height": 0, "margin": 0, "min_width": None,
    "min_height": None, "max_width": None, "max_height": None, "aspect_ratio": None,
}


class MaterialOverlay(MaterialListLike):
    """
    Baseclass for layouts that render their objects in an overlay.

    The overlay is drawn on top of the page, so the element it is declared
    in must not take up space in the surrounding layout, nor report the
    sizes of the objects to it. The layout parameters therefore never reach
    the host model, which is kept at zero size; the sizing mode inferred
    from the objects is made available to the overlay as `_sizing_mode`.
    """

    _sizing_mode = param.String(default=None, allow_None=True, doc="""
        The sizing mode of the overlay surface.""")

    _sizing_events: t.ClassVar[tuple[str, ...]] = ("objects", "sizing_mode", "width", "height")

    _esm_transforms = [LoadingTransform, ThemedTransform]

    __abstract = True

    def _get_properties(self, doc: Document | None) -> dict[str, t.Any]:
        props = super()._get_properties(doc)
        props.update(_OVERLAY_HOST)
        return props

    def _process_param_change(self, params: dict[str, t.Any]) -> dict[str, t.Any]:
        # Layout changes are replaced rather than dropped so the update still
        # reaches _update_model, which re-infers the overlay's sizing mode.
        params = super()._process_param_change(params)
        params.update({k: v for k, v in _OVERLAY_HOST.items() if k in params})
        return params

    def _apply_sizing(self, model: Model, props: dict[str, t.Any]) -> None:
        props = dict(props, sizing_mode=self.sizing_mode, margin=self.margin)
        sizing_mode = self._compute_sizing_mode(model.data.objects, props).get("sizing_mode")
        if model.data._sizing_mode != sizing_mode:
            model.data._sizing_mode = sizing_mode


class Backdrop(MaterialOverlay):
    """
    The `Backdrop` component can be used to create a semi-transparent overlay over the application's UI.
    It is often used to focus attention on a specific part of the interface,
    such as during loading states or while a modal dialog is open.

    :References:

    - https://panel-material-ui.holoviz.org/reference/layouts/Backdrop.html
    - https://mui.com/material-ui/react-backdrop/

    :Example:
    >>> close = Button(on_click=lambda _: backdrop.param.update(open=False), label='Close')  # type: ignore
    >>> backdrop = Backdrop(LoadingIndicator(), close)
    >>> button = Button(on_click=lambda _: backdrop.param.update(open=True), label=f'Open {Backdrop.name}')
    >>> pn.Column(button, backdrop).servable()
    """

    open = param.Boolean(default=False, doc="""
        Whether the backdrop is open.""")

    _esm_base = "Backdrop.jsx"


class Dialog(MaterialOverlay):
    """
    The `Dialog` can be used to display important content in a modal-like overlay that requires
    user interaction. It is often used for tasks such as confirmations, forms, or displaying
    additional information.

    :References:

    - https://panel-material-ui.holoviz.org/reference/layouts/Dialog.html
    - https://mui.com/material-ui/react-dialog/

    :Example:
    >>> close = pn.ui.Button(on_click=lambda _: dialog.param.update(open=False), label='Close', variant='text')
    >>> dialog = pn.ui.Dialog("This is a modal", title="Dialog", actions=[close])
    >>> button = pn.ui.Button(on_click=lambda _: dialog.param.update(open=True), label='Open Dialog')
    >>> pn.ui.Column(button, dialog).servable()
    """

    actions = Children(default=[], doc="""
        Components, usually buttons, shown right-aligned in a footer below
        the content. The footer stays in view while the content scrolls.""")

    close_on_click = param.Boolean(default=False, doc="""
        Close when clicking outside the Dialog area.""")

    close_on_escape = param.Boolean(default=True, doc="""
        Close when the Escape key is pressed.""")

    full_screen = param.Boolean(default=False, doc="""
        Whether the dialog should be full screen.""")

    initial_focus = param.String(default="auto", doc="""
        Focus the first editable field on open ('auto'), a widget with the
        given CSS class, or the dialog itself ('paper'). The names 'auto'
        and 'paper' are reserved and cannot target CSS classes. Closing the
        dialog returns focus to the opener.""")

    label = param.String(default=None, doc="""
        Accessible name for a dialog without a title.""")

    open = param.Boolean(default=False, doc="""
        Whether the dialog is open.""")

    primary_action = Child(  # type: ignore[call-overload]  # Panel's overload omits class_.
        class_=Button, default=None, doc="""
        Button displayed after the other actions. Enter in a single-line
        text field clicks it when it is visible and enabled.""")

    title = param.String(default="", doc="""
        The title of the dialog.""")

    title_variant = param.String(default="h5", doc="""
        The text variant of the Dialog title.""")

    scroll: t.Literal["body", "paper"] = param.Selector(objects=["body", "paper"], default="paper", doc="""
        Whether the dialog should scroll the content or the paper.""")  # type: ignore[assignment]

    show_close_button = param.Boolean(default=False, doc="""
        Whether to show the close button.""")

    width_option: t.Literal["xs", "sm", "md", "lg", "xl"] | bool = param.Selector(objects=["xs", "sm", "md", "lg", "xl", False], default="sm", doc="""
        The width of the dialog.""")  # type: ignore[assignment]

    _esm_base = "Dialog.jsx"


class Drawer(MaterialListLike):
    """
    The `Drawer` component can be used to display important content in a modal-like overlay that requires
    user interaction. It is often used for tasks such as confirmations, forms, or displaying
    additional information.

    :References:

    - https://panel-material-ui.holoviz.org/reference/layouts/Drawer.html
    - https://mui.com/material-ui/react-drawer/

    :Example:
    >>> drawer = pn.ui.Drawer("This is a drawer")
    >>> button = pn.ui.Button(on_click=lambda _: drawer.param.update(open=True), label='Open Drawer')
    >>> pn.ui.Column(button, drawer).servable()
    """

    anchor: t.Literal["left", "right", "top", "bottom"] = param.Selector(
        default="left", objects=["left", "right", "top", "bottom"],
        doc="Anchor position for the drawer.")  # type: ignore[assignment]

    dock_icon = param.String(default=None, doc="""
        Icon to display in the dock tab (only applies to 'docked' variant).
        When unset, a directional chevron is used.""")

    dock_position: t.Literal["start", "middle", "end"] = param.Selector(
        default="middle", objects=["start", "middle", "end"],
        doc="Position of the toggle tab along the drawer edge (only applies to 'docked' variant).")  # type: ignore[assignment]

    initial_focus = param.String(default="auto", doc="""
        Focus the first editable field ('auto'), a widget with the given
        CSS class, or the drawer itself ('paper') when a temporary drawer
        opens. The names 'auto' and 'paper' are reserved and cannot target
        CSS classes. Closing the drawer returns focus to the opener.""")

    inline = param.Boolean(default=False, doc="""
        Whether the drawer is positioned inline within its parent container rather than
        fixed/absolute to the page. When True, a persistent, permanent or docked drawer
        participates in normal flow layout and pushes or shrinks sibling items, while a
        temporary drawer overlays its parent container as a modal scoped to it: the
        backdrop covers only that container and closes the drawer on click, and Escape
        closes it while focus is inside it. The overlay is positioned against the
        parent container itself, so in a scrolling container it scrolls with the content.""")

    label = param.String(default=None, doc="""
        Accessible name of the drawer. A labeled persistent, permanent or
        docked drawer is a region landmark.""")

    size = param.Integer(default=250, doc="""
        The width (for left/right anchors) or height (for top/bottom anchors) of the drawer.""")

    open = param.Boolean(default=False, doc="""
        Whether the drawer is open.""")

    variant: t.Literal["docked", "permanent", "persistent", "temporary"] = param.Selector(
        default="temporary", objects=["docked", "permanent", "persistent", "temporary"],
        doc="Variant style of the drawer.")  # type: ignore[assignment]

    _esm_base = "Drawer.jsx"

    def __init__(self, *objects, **params):
        self._on_transition_callbacks: list[Callable[[bool], t.Any]] = []
        self._forced_size: tuple[int | None, int | None] | None = None
        super().__init__(*objects, **params)

    def on_transition(self, callback: Callable[[bool], t.Any]) -> None:
        """
        Register a callback to run once the drawer has finished opening or closing.

        Arguments
        ---------
        callback: (callable)
            Called with whether the drawer is now open. May be a sync or
            async function.
        """
        self._on_transition_callbacks.append(callback)

    def remove_on_transition(self, callback: Callable[[bool], t.Any]) -> None:
        """
        Remove a callback registered with ``on_transition``.

        Arguments
        ---------
        callback: (callable)
            The callback to remove.
        """
        self._on_transition_callbacks.remove(callback)

    def _handle_msg(self, msg: t.Any) -> None:
        if msg.get("type") != "transition":
            return
        for fn in list(self._on_transition_callbacks):
            state.execute(partial(fn, msg["open"]))

    @param.depends("variant", "inline", "anchor", watch=True, on_init=True)
    def _force_zero_dimensions(self):
        if not self.inline or self.variant == "temporary":
            # A scoped inline temporary drawer overlays its parent and takes no space.
            if self.variant in ("temporary", "docked"):
                if self._forced_size is None:
                    self._forced_size = (self.width, self.height)
                self.param.update(width=0, height=0, sizing_mode="fixed")
        else:
            # Restore the size the drawer had before it was forced to zero while
            # temporary or docked, in the same update so the frontend re-sizes the
            # host along with inline.
            reset = {}
            if self._forced_size is not None:
                width, height = self._forced_size
                reset = {"width": width, "height": height}
                self._forced_size = None
            if self.anchor in ("left", "right"):
                self.param.update(sizing_mode="stretch_height", **reset)
            else:
                self.param.update(sizing_mode="stretch_width", **reset)

    def create_toggle(
        self,
        icon: str = "menu",
        active_icon: str = "menu_open_icon",
        **params
    ):
        """
        Create a ToggleIcon for the drawer.

        Parameters
        ----------
        icon: str
            The icon to display when the drawer is closed.
        active_icon: str
            The icon to display when the drawer is open.

        Returns
        -------
        toggle: ToggleIcon
            A ToggleIcon component that can be used to toggle the drawer.
        """

        toggle = ToggleIcon(icon=icon, active_icon=active_icon, value=self.open, **params)
        toggle.jslink(self, value='open', bidirectional=True)
        return toggle


class Popup(MaterialOverlay):
    """
    The `Popup` component displays content in an anchored overlay that
    requires user interaction. It is commonly used for contextual
    menus, confirmations, forms, or any UI element that should appear
    relative to another component or screen position.

    Reference: https://mui.com/material-ui/react-menu/
    """

    anchor_origin = param.Dict(default={"horizontal": "right", "vertical": "bottom" })

    anchor_position = param.XYCoordinates(default=None)

    close_on_click = param.Boolean(default=True, doc="""
        Close when clicking outside the Popup area.""")

    enforce_focus = param.Boolean(default=True, doc="""
        Whether to enforce focus on the Popup while it is open.""")

    hide_backdrop = param.Boolean(default=False, doc="""
        Whether to hide the backdrop when the Popup is open.""")

    elevation = param.Integer(default=None, bounds=(0, None), allow_None=True, doc="""
        Elevation of the paper surface. Defaults to 1 for a modal Popup and
        to 8, the elevation of menus, for a non-modal one.""")

    label = param.String(default=None, doc="""
        Accessible name of the Popup. When set, the Popup is announced as a
        dialog with this name. A non-modal Popup without a label takes the
        name of its trigger.""")

    modal = param.Boolean(default=True, doc="""
        Whether the Popup is modal. A non-modal Popup behaves as a non-modal
        dialog: it is anchored to its trigger, has no backdrop and leaves the
        page usable, moves the focus to its first focusable element when it
        opens, and closes on Escape, on a click outside and when the focus
        moves elsewhere on the page, returning the focus to its trigger when
        it had it. The trigger is the button in the same layout as the Popup
        that opened it, and gets ``aria-haspopup`` and ``aria-expanded``.""")

    open = param.Boolean(default=False, doc="Whether the pop-up is open.")

    transform_origin = param.Dict(default=None)

    _esm_base = "Popup.jsx"



__all__ = [
    "Accordion",
    "Alert",
    "Backdrop",
    "Card",
    "Column",
    "Container",
    "Details",
    "Dialog",
    "Divider",
    "Drawer",
    "Feed",
    "FlexBox",
    "FloatPanel",
    "Grid",
    "MaterialWrapper",
    "Paper",
    "Popup",
    "Row",
    "Tabs",
]
