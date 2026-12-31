from __future__ import annotations

from collections.abc import Callable

import param
from panel.viewable import Children

from ..base import ThemedTransform
from ..widgets.input import TextAreaInput, _FileUploadArea


class ChatAreaInput(TextAreaInput, _FileUploadArea):
    """
    The `ChatAreaInput` allows entering any multiline string using a text input
    box, with the ability to press enter to submit the message. Pressing the
    up arrow key in an empty input recalls previously sent messages, or
    first the `queued` messages, if any.

    Unlike TextAreaInput, the `ChatAreaInput` defaults to auto_grow=True and
    max_rows=10, and the value is not synced to the server until the enter key
    is pressed so bind on `value_input` if you need to access the existing value.

    Lines are joined with the newline character `\\n`.

    :References:

    - https://panel-material-ui.holoviz.org/reference/chat/ChatAreaInput.html
    - https://panel.holoviz.org/reference/chat/ChatAreaInput.html

    :Example:

    >>> ChatAreaInput(max_rows=10)
    """

    accept = param.String(default=None, doc="""
        A comma separated string of file extensions (with dots) or MIME types
        that should be accepted for upload. Examples: '.csv,.json,.txt' or
        'text/csv,application/json'.""")

    actions = param.Dict(default={}, doc="""
        A dictionary of actions that can be invoked via the actions menu to the
        left of input area. The actions should be defined as a dictionary indexed
        by the name of the action mapping to values that themselves are dictionaries
        containing an icon. Users can define callbacks by registering callbacks using
        the on_action method.""")

    auto_grow = param.Boolean(default=True)

    disabled_enter = param.Boolean(
        default=False,
        doc="If True, disables sending the message by pressing the `enter_sends` key.",
    )

    enable_upload = param.Boolean(
        default=True,
        doc="If True, enables uploading of files."
    )

    enter_sends = param.Boolean(
        default=True,
        doc="If True, pressing the Enter key sends the message, if False it is sent by pressing the Ctrl+Enter.",
    )

    enter_pressed = param.Event(
        default=False,
        doc="If True, pressing the Enter key sends the message, if False it is sent by pressing the Ctrl+Enter.",
    )

    loading = param.Boolean(default=False)

    max_rows = param.Integer(default=10)

    pending_uploads = param.Integer(default=0, readonly=True, doc="""
        The number of files currently queued for upload but not yet transferred.
        This is updated automatically when files are added or removed in the UI.""")

    max_length = param.Integer(default=50000, doc="""
        Max count of characters in the input field.""")

    placeholder = param.String(default="Ask anything...")

    queued = param.List(default=[], doc="""
        Messages waiting to be sent, shown above the input. Each is a dict
        with an `id` and its `text`, and optionally the number of
        `attachments`. Set by `ChatInterface` with `when_busy="queue"`,
        which also handles editing and removing them.""")

    rows = param.Integer(default=1)

    send_while_loading = param.Boolean(default=False, doc="""
        Whether messages can be sent while `loading`, with the send button
        shown next to the stop button.""")

    value_uploaded = param.Dict(default={}, doc="""
        Dictionary containing raw file data keyed by filename after user sends uploads.
        Each entry contains mime_type, value (bytes), and size.""")

    views = param.List(default=[], doc="""
        Views generated from uploaded files.""")

    footer_objects = Children(default=[], doc="""
        A list of panel objects to display in the footer area below the input.""")

    _esm_base = "ChatArea.jsx"

    _esm_transforms = [ThemedTransform]

    _busy__ignore = ["value_input"]

    _client_readonly = _FileUploadArea._client_readonly + ("enable_upload",)

    _rename = {"loading": "loading", "views": None, "value_uploaded": None, "footer_objects": "footer_objects"}

    def __init__(self, **params):
        super().__init__(**params)
        self._action_callbacks = {}
        self._queue_callback = None
        self._requeue_id = None
        self._update_actions()
        self.param.watch(self._update_actions, 'actions')

    def _update_actions(self, event=None):
        if event and event.old:
            for action, spec in event.old.items():
                if 'callback' in spec:
                    self.remove_on_action(action, spec['callback'])
        for action, spec in self.actions.items():
            if 'callback' in spec:
                self.on_action(action, spec['callback'])

    def _process_property_change(self, props):
        # _FileUploadArea comes after Syncable in the MRO, so its override
        # is not reached through super().
        props = {k: v for k, v in props.items() if k not in self._client_readonly}
        return super()._process_property_change(props)

    def _process_param_change(self, params):
        props = super()._process_param_change(params)
        if 'actions' in props:
            actions = {}
            for action, spec in props['actions'].items():
                if 'callback' in spec:
                    spec = dict(spec)
                    del spec['callback']
                actions[action] = spec
            props['actions'] = actions
        return props

    @param.depends("accept", watch=True, on_init=True)
    def _validate_accept(self):
        if self.accept is None:
            return

        extensions = [ext.strip() for ext in self.accept.split(',')]
        for ext in extensions:
            if not ext:  # Skip empty strings
                continue

            if '/' in ext:
                # This should be a MIME type (e.g., 'text/csv', 'image/png')
                parts = ext.split('/')
                if len(parts) != 2 or not parts[0] or not parts[1]:
                    raise ValueError(
                        f"Invalid MIME type '{ext}'. MIME types should be in format 'type/subtype' "
                        f"(e.g., 'text/csv', 'application/json')."
                    )
                # Check for invalid subtypes like '.csv' in 'text/.csv'
                if parts[1].startswith('.'):
                    raise ValueError(
                        f"Invalid MIME type '{ext}'. The subtype '{parts[1]}' should not start with a dot. "
                        f"Use '{parts[0]}/{parts[1][1:]}' or file extension '{parts[1]}' instead."
                    )
            elif not ext.startswith('.') and len(ext) <= 10:
                # This looks like a file extension without a dot
                raise ValueError(
                    f"File extension '{ext}' should start with a dot (e.g., '.{ext}'). "
                    f"Use file extensions like '.csv,.json' or MIME types like 'text/csv,application/json'."
                )

    @param.depends("enable_upload", watch=True)
    def _cancel_upload(self):
        if not self.enable_upload:
            self.views = []
            if self._buffer or self._file_buffer:
                self._reject_upload("File uploads are disabled.")

    def _handle_msg(self, msg) -> None:
        if msg['type'] == 'input':
            self._requeue_id = msg.get('requeue')
            try:
                if msg["value"] == "" and msg["value"] == self.value and self.enable_upload and self.value_uploaded:
                    self.param.trigger("value")
                else:
                    self.value = msg['value']
                self.param.trigger('enter_pressed')
                self._send_msg({"status": "finished"})
            except Exception as e:
                self._send_msg({"status": "error", "error": str(e)})
            finally:
                self._requeue_id = None
            with param.discard_events(self):
                self.value = ""
                self.views = []
        elif msg['type'] == 'queue':
            reply = self._queue_callback(msg['action'], msg['id']) if self._queue_callback else None
            if reply is not None:
                self._send_msg(reply)
        elif msg['type'] == 'action':
            for callback in self._action_callbacks.get(msg['action'], []):
                try:
                    callback(msg)
                except Exception:
                    pass
        elif not self.enable_upload:
            if msg["status"] == "initializing" or not self._upload_rejected:
                self._reject_upload("File uploads are disabled.")
        else:
            _FileUploadArea._handle_msg(self, msg)

    def _update_file(
        self,
        filename: str | list[str],
        mime_type: str | list[str],
        value: bytes | list[bytes],
    ):
        if not isinstance(filename, list):
            filename = [filename]
            mime_type = [mime_type]  # type: ignore[list-item]
            value = [value]  # type: ignore[list-item]

        # Store raw file data
        self.value_uploaded = {
            fname: {
                "mime_type": mtype,
                "value": fdata,
                "size": len(fdata) if fdata else 0  # type: ignore[arg-type]
            }
            for fname, mtype, fdata in zip(filename, mime_type, value, strict=False)
        }

        # Create views
        self.views = [
            self._single_view(self._single_object(fdata, fname, mtype), fname, mtype)  # type: ignore[arg-type]
            for fname, mtype, fdata in zip(filename, mime_type, value, strict=False)
        ]

    def on_action(self, name: str, callback: Callable):
        """
        Registers a callback that is invoked when an action triggered.

        Parameters
        ----------
        name: str
            The name of the action to register the callback for.
        callback: callable
            The callback to invoke when the action is triggered.
        """
        if name not in self._action_callbacks:
            self._action_callbacks[name] = []
        self._action_callbacks[name].append(callback)

    def remove_on_action(self, name: str, callback: Callable):
        """
        Removes a callback that was registered with on_action.

        Parameters
        ----------
        name: str
            The name of the action to register the callback for.
        callback: callable
            The callback to invoke when the action is triggered.
        """
        if name in self._action_callbacks:
            self._action_callbacks[name].remove(callback)

    def sync(self):
        """
        Syncs currently uploaded files to the server without requiring
        the user to press enter or click submit. This allows programmatic
        control over when file uploads are processed.

        This method is asynchronous - it sends a message to the frontend
        to initiate the sync and returns immediately. To access the
        uploaded file data, watch for changes to the `value_uploaded` parameter.

        Example
        -------
        >>> def on_files_uploaded(event):
        ...     if event.new:
        ...         print(f"Files uploaded: {list(event.new.keys())}")
        >>> chat_area.param.watch(on_files_uploaded, 'value_uploaded')
        >>> chat_area.sync()
        """
        if self.enable_upload:
            self._send_msg({"type": "sync"})

    def focus(self):
        """Focus the input element."""
        self._send_msg({"type": "focus"})

    def _update_loading(self, *_) -> None:
        """
        Loading handler handled client-side.
        """


__all__ = ["ChatAreaInput"]
