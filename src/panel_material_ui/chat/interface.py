from __future__ import annotations

import typing as t
from functools import partial
from weakref import WeakSet

import param
from panel.chat.interface import CallbackState
from panel.chat.interface import ChatInterface as PnChatInterface
from panel.chat.message import ChatMessage
from panel.layout import Column, Row
from panel.pane.markup import Markdown
from panel.viewable import Viewable

from .feed import ChatFeed
from .input import ChatAreaInput

if t.TYPE_CHECKING:
    pass

ICON_MAP = {
    "arrow-back": "undo",
    "trash": "delete",
}

# Panel releases without ChatFeed.when_busy have no message queue.
_HAS_QUEUE = "when_busy" in PnChatInterface.param


class ChatInterface(ChatFeed, PnChatInterface):
    """
    A chat interface that uses Material UI components.

    :References:

    - https://panel-material-ui.holoviz.org/reference/chat/ChatInterface.html
    - https://panel.holoviz.org/reference/chat/ChatInterface.html

    :Example:

    >>> ChatInterface().servable()
    """

    input_params = param.Dict(
        default={}, doc="""
        Additional parameters to pass to the ChatAreaInput widget.
        Supported keys include any ChatAreaInput param, e.g.
        ``placeholder``, ``enable_upload``, ``max_rows``, ``rows``.
        Updates are applied dynamically after initialization."""
    )

    on_submit = param.Callable(default=None, doc="""
        Callback to invoke when the send button or enter is pressed; should accept an event and instance as args.
        If unspecified, the default behavior is to send a Column containing the input text and views.
        This only affects the user-facing input, and does not affect the `send` method.""")

    widgets = param.Parameter(constant=True, doc="Not supported by panel-material-ui ChatInterface.")

    _input_type = ChatAreaInput

    _rename = {"loading": "loading"}

    def __init__(self, **params):
        self._widget = None
        self._send_watcher = None
        self._editing = {}
        self._text_uploads: WeakSet[Markdown] = WeakSet()
        super().__init__(**params)
        if _HAS_QUEUE:
            self._widget._queue_callback = self._handle_queue_msg
            self.param.watch(self._sync_queued, "queued")
            self.param.watch(self._update_widget_disabled, ["disabled", "when_busy"])
            self._update_widget_disabled()
        # Make the chat log fill available space in the Card's flex layout
        # and scroll when content overflows. Without this, the Feed grows
        # unbounded and pushes the input off-screen.
        # Note: sizing_mode alone doesn't work because _chat_log.height_policy
        # is bound to a reactive expression from _stretches_height(self) that
        # reads the ChatInterface's sizing_mode, not the Feed's. We must use
        # CSS !important to override the flex value that apply_flex computes.
        # An auto basis lets the log grow with its messages when the interface
        # has no height, while min-height 0 lets it shrink and scroll when it does.
        self._chat_log.stylesheets = [
            *self._chat_log.stylesheets,
            ":host { flex: 1 1 auto !important; min-height: 0 !important; }"
        ]
        # Panel's default auto_scroll_limit (200px) is too small — when
        # streaming replaces message content with taller text, the distance
        # from the bottom can exceed 200px and scroll_to_latest bails out.
        if 'auto_scroll_limit' not in params:
            self.auto_scroll_limit = 2000

    @param.depends("_callback_state", watch=True)
    async def _update_input_disabled(self):
        busy_states = (CallbackState.RUNNING, CallbackState.GENERATING)
        if not self.show_stop or self._callback_state not in busy_states or self._callback_future is None:
            self._widget.loading = False
            self._widget.focus()
        else:
            self._widget.loading = True

    def _init_queued_display(self):
        # Queued messages are shown by the ChatAreaInput.
        return None

    def _update_widget_disabled(self, *events):
        # The feed is disabled while its callback runs; unless that blocks
        # sending, the input follows the state from before it started.
        disabled = self.disabled
        if self.when_busy != "block" and self._disabled_stack:
            disabled = self._disabled_stack[-1]
        self._widget.param.update(
            disabled=disabled, send_while_loading=self.when_busy == "queue"
        )

    def _queue_parts(self, entry) -> tuple[str, list]:
        value = entry.value
        if not isinstance(value, Viewable) or isinstance(value, ChatMessage):
            return entry.text, []
        objects = value.objects if isinstance(value, Column) else [value]
        text, attachments = [], []
        for obj in objects:
            # Text files and typed captions both render as Markdown.
            if not isinstance(obj, Markdown) or obj in self._text_uploads:
                attachments.append(obj)
            elif isinstance(obj.object, str):
                text.append(obj.object)
        return "\n\n".join(text), attachments

    def _sync_queued(self, event):
        queued = []
        for entry in self.queued:
            text, attachments = self._queue_parts(entry)
            queued.append({"id": entry.id, "text": text, "attachments": len(attachments)})
        self._widget.queued = queued

    def _handle_queue_msg(self, action: str, id: str) -> dict | None:
        if action == "remove":
            self.remove_queued(id)
        elif action == "dequeue":
            index = next((i for i, entry in enumerate(self.queued) if entry.id == id), None)
            if index is None:
                return {"type": "dequeued", "id": id, "state": "sent"}
            self._editing[id] = (index, self.remove_queued(id))
            return {"type": "dequeued", "id": id, "state": "editing"}
        elif action == "restore" and id in self._editing:
            index, entry = self._editing.pop(id)
            self.queue(
                entry.value, user=entry.user, avatar=entry.avatar, index=index,
                trigger_post_hook=entry.trigger_post_hook, **entry.message_params
            )
        return None

    @param.depends("button_properties", watch=True)
    def _init_widgets(self):
        if self._widget is None:
            kw = {k: v for k, v in self.input_params.items() if k not in ("sizing_mode", "disabled")}
            disabled = self.disabled if _HAS_QUEUE else self.param.disabled
            self._widget = ChatAreaInput(sizing_mode="stretch_width", disabled=disabled, **kw)
            self._widget.on_action("stop", self._click_stop)
            # Matches the centered message column of the feed.
            input_container = Row(
                self._widget, sizing_mode="stretch_width", margin=0,
                max_width=self._message_type.param.max_width.default,
                styles={"margin-inline": "auto"},
            )
            self._input_container.objects = [input_container]
            self._input_layout = input_container
            self._init_button_data()
        else:
            self._widget.param.unwatch(self._send_watcher)
        actions = {}
        for name, data in self._button_data.items():
            if (
                name in ("send", "stop") or (name == "rerun" and not self.show_rerun) or
                (name == "undo" and not self.show_undo) or (name == "clear" and not self.show_clear)
            ):
                continue
            actions[name] = {'icon': ICON_MAP.get(data.icon, data.icon), 'callback': partial(data.callback, self), 'label': name.title()}
        self._widget.actions = actions
        callback = partial(self._button_data["send"].callback, instance=self)
        self._send_watcher = self._widget.param.watch(callback, "value")

    def _click_send(  # type: ignore[override]
        self,
        event: param.parameterized.Event | None = None,
        instance: ChatInterface | None = None
    ) -> None:
        if self._widget.disabled:
            return

        if self.on_submit is not None:
            self.on_submit(event, instance)
            return

        editing = self._editing.pop(self._widget._requeue_id, None)
        objects = self._widget.views
        self._text_uploads.update(obj for obj in objects if isinstance(obj, Markdown))
        if editing is not None:
            _, attachments = self._queue_parts(editing[1])
            objects = attachments + objects
        if event and event.new:
            objects.append(Markdown(event.new))
        if not objects:
            return
        value = Column(*objects) if len(objects) > 1 else objects[0]
        if editing is None:
            self.send(value=value, user=self.user, avatar=self.avatar, respond=True)
            return
        index, entry = editing
        self.queue(
            value, user=entry.user, avatar=entry.avatar, index=index,
            trigger_post_hook=entry.trigger_post_hook, **entry.message_params
        )
        self.dispatch_queued()

    _MANAGED_KEYS = frozenset(("sizing_mode", "disabled"))

    @param.depends("input_params", watch=True)
    def _update_input_params(self):
        """Sync input_params to the input widget when changed dynamically."""
        if self._widget is not None:
            for key, value in self.input_params.items():
                if key not in self._MANAGED_KEYS and key in self._widget.param:
                    setattr(self._widget, key, value)

    def _message_placement(self, user: str) -> str | None:
        return "right" if user == self.user else "left"

__all__ = ["ChatInterface"]
