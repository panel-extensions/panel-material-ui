```python
import panel as pn
import panel_material_ui as pmui

pn.extension()
```

The `Traceback` component displays an error as a Material UI alert: a title, an optional short message and the traceback, collapsed behind a **Details** button and copyable with a single click. Long lines scroll horizontally instead of wrapping, and the alert follows the light or dark theme of the page.

Panel uses `Traceback` to show errors in apps that use the Material design, for example a script that fails while `panel serve --dev` reloads it, or an exception raised in a `ChatFeed` callback.

#### Parameters:

For details on other options for customizing the component see the [customization guides](https://panel-material-ui.holoviz.org/customization/index.html).

##### Core

* **`object`** (`BaseException | str | None`): The exception or formatted traceback string to display.
* **`title`** (`str | None`): The title of the alert. Defaults to the exception type and message; when a title is given, the exception line is shown below it.
* **`message`** (`str | None`): A short message displayed below the title.
* **`traceback`** (`str | None`): The traceback to display. Defaults to the traceback of the exception, or the object itself if it is a string.
* **`expanded`** (`bool`): Whether the traceback is expanded.
* **`closed`** (`bool`): Whether the alert has been dismissed.

##### Display

* **`closeable`** (`bool`): Whether the alert can be dismissed with a close button.
* **`copy_button`** (`bool`): Whether to show a button that copies the error to the clipboard.
* **`severity`** (`Literal["error", "warning", "info"]`): The severity of the alert.
* **`variant`** (`Literal["standard", "outlined", "filled"]`): The variant of the alert.

##### Styling

- **`sx`** (`dict`): Component level styling API.
- **`theme_config`** (`dict`): Theming API.

___

### Basic Usage

Pass an exception and `Traceback` titles the alert with the exception type and message. Click **Details** to see the traceback:


```python
def load(path):
    raise FileNotFoundError(f"No such file: {path!r}")

try:
    load("data.csv")
except Exception as e:
    error = e

pmui.Traceback(error)
```

A formatted traceback string works as well, for example one captured with `traceback.format_exc()` or read from a log:


```python
pmui.Traceback('''Traceback (most recent call last):
  File "app.py", line 12, in <module>
    model.fit(df[features], df[target])
ValueError: Input contains NaN in column 'price'.
''')
```

### Title and message

Give a `title` to say what failed; the exception line then moves below it. A `message` adds a short explanation:


```python
pmui.Traceback(
    error,
    title="Stage 'Load data' failed",
    message="Check that the file exists and try again.",
)
```

The parts can also be given without an exception:


```python
pmui.Traceback(title="Connection lost", message="The server stopped responding.", severity="warning")
```

### Expanded

Set `expanded=True` to show the traceback right away. The parameter follows the **Details** and **Hide** buttons:


```python
pmui.Traceback(error, expanded=True)
```

### Severity and variant

`severity` is `"error"` by default and can be `"warning"` or `"info"`. `variant` switches between the tonal `"standard"` look, `"outlined"` and `"filled"`:


```python
pmui.Column(
    pmui.Traceback(error, variant="standard"),
    pmui.Traceback(error, variant="outlined"),
    pmui.Traceback(error, variant="filled"),
    pmui.Traceback(error, severity="warning"),
)
```

### Closeable

With `closeable=True` the alert has a close button; `closed` reflects whether it was dismissed. `copy_button=False` hides the copy button:


```python
pmui.Traceback(error, closeable=True, copy_button=False)
```

### Example: Reporting callback errors

Catch errors in a callback and show them next to the widget that triggered them:


```python
errors = pmui.Column()

def run(event):
    try:
        1 / 0
    except Exception as e:
        errors[:] = [pmui.Traceback(e, title="The computation failed", closeable=True)]

pmui.Column(pmui.Button(label="Run", on_click=run), errors)
```

### API Reference

#### Parameters


```python
pmui.Traceback(error).api(jslink=True)
```

### References

**Material UI Alert:**

- [Material UI Alert Reference](https://mui.com/material-ui/react-alert/) - Documentation for the underlying Material UI component
- [Material UI Alert API](https://mui.com/material-ui/api/alert/) - Detailed API reference and configuration options
