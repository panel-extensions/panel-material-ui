```python
import panel as pn
import panel_material_ui as pmui
pn.extension()
```

The `Feed` inherits from the `Column` layout, thus allows arranging multiple panel objects in a vertical container, but limits the number of objects rendered at any given moment.

Like `Column`, it has a list-like API with methods to `append`, `extend`, `clear`, `insert`, `pop`, `remove` and `__setitem__`, which make it possible to interactively update and modify the layout.

#### Parameters:

For details on other options for customizing the component see the [layout](../../how_to/layout/index.md) and [styling](../../how_to/styling/index.md) how-to guides.

* **`objects`** (list): The list of objects to display in the Feed, should not generally be modified directly except when replaced in its entirety.
* **`load_buffer`** (int): The number of objects loaded on each side of the visible objects. When scrolled halfway into the buffer, the Feed will automatically load additional objects while unloading objects on the opposite side.
* **`keep_in_view`** (bool): Whether to keep the object the user last clicked or typed in visible when its height changes, scrolling just enough to show all of it or aligning its top when it is taller than the Feed. Scrolling the Feed or following the latest object stops it until the next interaction. Defaults to True.
* **`scroll`** (boolean): Enable scrollbars if the content overflows the size of the container.
* **`scroll_position`** (int): Current scroll position of the Feed. Setting this value will update the scroll position of the Column. Setting to 0 will scroll to the top.
* **`auto_scroll_limit`** (int): Max pixel distance from the latest object in the Feed to activate automatic scrolling upon update. Setting to 0 disables auto-scrolling
* **`scroll_button_threshold`** (int): Min pixel distance from the latest object in the Feed to display the scroll button. Setting to 0 disables the scroll button.
* **`view_latest`** (bool): Whether to scroll to the latest object on init. If not enabled the view will be on the first object.
* **`visible_range`** (list): Read-only upper and lower bounds of the currently visible Feed objects. This list is automatically updated based on scrolling.

#### Methods:

* **`scroll_to(index: int)`**: Column will scroll to the object at the specified index.

___

`Feed` is a `Column-like` layout that displays a Feed of objects. It is useful for displaying long outputs with many rows because of its ability to limit the number of entries loaded at once.

When scrolled halfway into the `load_buffer`, the Feed will automatically load additional entries while unloading entries on the opposite side.


```python
feed = pn.Feed(*list(range(1000)), load_buffer=20)
feed
```

To have the Feeds immediately initialized at the latest entry, set `view_latest=True`.


```python
view_latest_feed = pn.Feed(*list(range(1000)), view_latest=True)
view_latest_feed
```

Additionally, to allow users to scroll to the bottom interactively, set a `scroll_button_threshold` which will make the Feed display a clickable scroll button.


```python
scroll_button_feed = pmui.Feed(*list(range(1000)), scroll_button_threshold=20, width=300)
scroll_button_feed
```

When an object changes height after the user interacts with it, e.g. a card that is expanded or a tab that switches to taller content, the Feed keeps that object in view. It scrolls just enough to show the whole object, or aligns its top with the top of the Feed when the object is taller than the Feed. Objects above the visible area that change height do not move what is visible. Scrolling the Feed yourself, or the Feed following the latest object, stops this until the next interaction. Set `keep_in_view=False` to turn it off.


```python
cards = [
    pn.ui.Card(pn.ui.Typography('Details ' * 100), title=f'Card {i}', collapsed=True, sizing_mode='stretch_width')
    for i in range(20)
]
pn.ui.Feed(*cards, height=400, width=400)
```


```python

```
