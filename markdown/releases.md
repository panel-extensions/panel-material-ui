# Release Notes

## Version 0.18.0

Panel Material UI 0.18.0 adds [`NavigationRail`](https://panel-material-ui.holoviz.org/reference/menus/NavigationRail.html), a Material 3 navigation rail with labelled destinations, badges, sections and per-destination menus, designed for `Page(rail=...)`. It also makes layouts behave more predictably: `align` on children is respected on first render, `Dialog`, `Popup` and `Backdrop` no longer take up space in the layout they are declared in, a column `FlexBox` keeps the height of its contents, and floating outlined labels no longer overlap whatever sits above a widget. Notifications can be positioned in the center of the screen, plots in a `Page` keep explicit Bokeh styles, and dark mode buttons hover correctly. `ChatFeed` and `Feed` keep what you are reading in place as content streams or resizes, dividers stretch by default, and file upload limits are enforced on the server. A few of these changes alter layouts or defaults you may notice, so they are listed first.

Many thanks to @TheoMathurin and @MarcSkovMadsen for reporting the issues fixed in this release, and to the contributors to this release: @philippjfr, @YashAnand69 and @prabhushreyas.

### 📦 Compatibility & Dependency Updates

* `Drawer(inline=True, variant="temporary")` now overlays its siblings instead of pushing them aside. Its backdrop covers only the parent container. Use `variant="persistent"` to keep the drawer in the layout ([#897](https://github.com/panel-extensions/panel-material-ui/pull/897))
* `Dialog` and temporary `Drawer` now focus the first editable field when they open, which can bring up the keyboard on touch screens. Set `initial_focus="paper"` to focus the dialog or drawer itself ([#901](https://github.com/panel-extensions/panel-material-ui/pull/901))
* `LinearProgress` and `CircularProgress` now derive `variant` from `value` on each update. Setting `value=25` now shows determinate progress by default. To keep the animation, set `variant="indeterminate"` explicitly. `LinearProgress` accepts `value=None` as well as `-1` for indeterminate progress and stops animating with `active=False`. `CircularProgress` spins for `True` and idles for `False` ([#907](https://github.com/panel-extensions/panel-material-ui/pull/907))
* Labelled outlined widgets such as [`Select`](https://panel-material-ui.holoviz.org/reference/widgets/Select.html), [`TextInput`](https://panel-material-ui.holoviz.org/reference/widgets/TextInput.html), [`DatePicker`](https://panel-material-ui.holoviz.org/reference/widgets/DatePicker.html) and [`AutocompleteInput`](https://panel-material-ui.holoviz.org/reference/widgets/AutocompleteInput.html) reserve room for their floating label, which floats 9px above the input box, so it no longer runs into the Page header or a tab bar above them. The widget's top margin counts towards that room, so with the default `(5, 10)` margin they are 4px taller, and with a top margin of 9px or more their size is unchanged ([#859](https://github.com/panel-extensions/panel-material-ui/pull/859), [#863](https://github.com/panel-extensions/panel-material-ui/pull/863))
* [`Dialog`](https://panel-material-ui.holoviz.org/reference/layouts/Dialog.html) (and so `pn.ui.Modal`), [`Popup`](https://panel-material-ui.holoviz.org/reference/layouts/Popup.html) and `Backdrop` no longer take part in the layout they are declared in. They used to take a share of a stretching `Row` and pass their contents' minimum width on to the parent, so a closed modal could widen a sidebar ([#860](https://github.com/panel-extensions/panel-material-ui/pull/860))
* With Panel 1.11.3 or later, the Material notification area is chosen through `MaterialDesign` instead of replacing Panel's global notification area class on import, so classic apps served in the same process keep Panel's own notifications ([#857](https://github.com/panel-extensions/panel-material-ui/pull/857))
* A [`FlexBox`](https://panel-material-ui.holoviz.org/reference/layouts/FlexBox.html) with `flex_direction="column"` no longer defaults to `sizing_mode="stretch_height"`. As before 0.16.6, it takes its sizing from its children and is as tall as its contents instead of filling its container, which made nested column `FlexBox`es split the height of a `Page` and, with the default `flex_wrap="wrap"`, sit side by side. Pass `sizing_mode="stretch_height"` to fill the container again ([#877](https://github.com/panel-extensions/panel-material-ui/pull/877))
* `ChatInterface` now follows new messages only while you are within 200 px of the bottom, the `auto_scroll_limit` default of `ChatFeed`, instead of 2000 px. A tall reply or a resizing input no longer needs the larger limit to stay in view. Set `auto_scroll_limit` explicitly to restore the old behaviour, or to 0 to disable following ([#919](https://github.com/panel-extensions/panel-material-ui/pull/919))
* Dividers now stretch by default: a horizontal `pn.ui.Divider` spans its column and a vertical one spans its row, where an empty divider used to have zero width or height. A label or a global `sizing_mode` no longer stretches a divider across the other axis, and an explicit size still takes precedence ([#915](https://github.com/panel-extensions/panel-material-ui/pull/915))
* `FileInput` and `ChatAreaInput` now enforce `max_file_size` and `max_total_file_size` on the server, and a batch that breaks a limit is discarded as a whole with an error in the browser. The upload settings (`max_file_size`, `max_total_file_size`, `chunk_size`, `multiple`, `directory`) and `FileInput`'s `value`, `filename` and `mime_type` are now one-way from Python and are ignored when synced from the browser ([#916](https://github.com/panel-extensions/panel-material-ui/pull/916))

### 🆕 New Components

* [`CommandPalette`](https://panel-material-ui.holoviz.org/reference/menus/CommandPalette.html) renders a search trigger (full pill, compact icon button, or headless) that opens a `⌘K` / `Ctrl+K` command palette dialog with client-side fuzzy search, grouped commands (label, description, icon, shortcut chips, hint, disabled), lazy `on_open` loading, and standalone application keyboard shortcuts (`shortcuts` / `register_shortcut`) dispatched to Python via `on_click` and `on_shortcut`, with an optional item offering the typed query to `on_query` ([#895](https://github.com/panel-extensions/panel-material-ui/pull/895))
* [`Table`](https://panel-material-ui.holoviz.org/reference/panes/Table.html) is a pane that shows rows of records, a list of dicts or any data frame narwhals supports (pandas, polars, pyarrow...) passed as its `object`, with search, sorting, paging and selection in the browser and rich cells: chips, icons, avatars, status dots, switches, editable tags, links, buttons, a per-row action menu and any Panel component. It follows the theme, has `size`, `density` and `variant` options and translatable text; see [Build Admin Tables](https://panel-material-ui.holoviz.org/how_to/build_admin_tables.html). Python checks every action, click, edit and selection from the browser against the current rows and columns, and `pn.panel` leaves lazy frames such as a polars `LazyFrame` or a DuckDB relation to other panes instead of collecting them ([#873](https://github.com/panel-extensions/panel-material-ui/pull/873), [#886](https://github.com/panel-extensions/panel-material-ui/pull/886))
* [`Traceback`](https://panel-material-ui.holoviz.org/reference/panes/Traceback.html) displays an exception or a formatted traceback as an error alert, titled with the exception or a title of your own, with an optional message and the traceback collapsed behind a Details button, scrolling horizontally and copyable to the clipboard. With Panel releases that support design roles, Panel shows its own errors with it under the Material design: the error page of a failed app, the autoreload error and `ChatFeed` and `ChatStep` exceptions ([#878](https://github.com/panel-extensions/panel-material-ui/pull/878))
* [`NavigationRail`](https://panel-material-ui.holoviz.org/reference/menus/NavigationRail.html) renders destinations as Material 3 rail buttons, with the icon in a pill above the label, an active state, badges that update with the items, dividers and a spacer. It is designed for `Page(rail=...)` and switches to a wide layout in the `Page` drawer on small screens. A top-level item with `items` is a labelled section grouping its destinations, and a destination with a `menu` opens a menu of sub-destinations that the app can fill as it opens ([#852](https://github.com/panel-extensions/panel-material-ui/pull/852), [#861](https://github.com/panel-extensions/panel-material-ui/pull/861), [#862](https://github.com/panel-extensions/panel-material-ui/pull/862))

### 🔧 Enhancements

* Changing `title`, `favicon` or `apple_touch_icon` on a served `Page` updates the browser tab or icons immediately. Set `leave_confirmation=True` to ask before leaving or reloading. Watch `Page.breakpoint` to respond to changes in viewport width ([#894](https://github.com/panel-extensions/panel-material-ui/pull/894))
* Set `pending="main"` on a `Page` to show navigation progress in place of the main content while keeping the new `main_sidebar` interactive. Use `"section"` to hide both, and `None` to show them again. Add a message or retry button to `pending_slow` for slow loads ([#904](https://github.com/panel-extensions/panel-material-ui/pull/904))
* `Reveal.scroll_to` can wait for the target to stop moving or resizing (`settled=True`) and leave room for sticky headers with the CSS class given by `sticky_class` ([#894](https://github.com/panel-extensions/panel-material-ui/pull/894))
* `NestedBreadcrumbs` supports a compact parent/current trail (`compact` or `compact_below`) and can fold middle segments into a menu when space runs out (`overflow="collapse"`). Set `menu_search_threshold` to make long menus searchable and `intercept_links=True` to handle plain clicks in Python while keeping Ctrl/Cmd-click for new tabs. Navigate with the arrow keys, Enter and Escape ([#896](https://github.com/panel-extensions/panel-material-ui/pull/896))
* Give an untitled `Dialog` or a `Drawer` an accessible name with `label`. In a `Dialog`, pressing Enter in a single-line text field clicks the `primary_action` button if it is visible and enabled ([#901](https://github.com/panel-extensions/panel-material-ui/pull/901))
* `MenuButton` supports per-item colors and right-aligned shortcut hints (`hint`). `MenuButton` and `SplitButton` align labels across rows with and without icons, and icons follow the row color ([#902](https://github.com/panel-extensions/panel-material-ui/pull/902), [#906](https://github.com/panel-extensions/panel-material-ui/pull/906))
* On buttons with icons, `compact_below` hides the label when the parent CSS size container gets too narrow. On outlined fields, `always_notched=True` keeps the label in the outline so the placeholder stays visible ([#902](https://github.com/panel-extensions/panel-material-ui/pull/902))
* Set `enter_key_hint` on text, password, text area, numeric spinner and chat inputs to suggest a label such as `"search"` or `"send"` for the on-screen Enter key ([#906](https://github.com/panel-extensions/panel-material-ui/pull/906))
* Set `theme_config={"code": "solarized"}` on a `Page` or component to theme highlighted code inside it. Pass a pair of styles such as `("friendly", "monokai")` to choose separate light and dark colors ([#888](https://github.com/panel-extensions/panel-material-ui/pull/888))
* [`RadioBoxGroup`](https://panel-material-ui.holoviz.org/reference/widgets/RadioBoxGroup.html) and [`CheckBoxGroup`](https://panel-material-ui.holoviz.org/reference/widgets/CheckBoxGroup.html) gain `variant="card"` for selectable option cards with ARIA keyboard navigation, plus `descriptions`, `icons`, and `disabled_options` in both standard and card variants ([#895](https://github.com/panel-extensions/panel-material-ui/pull/895))
* Panel's [`Tabulator`](https://panel.holoviz.org/reference/widgets/Tabulator.html) looks like a Material UI data grid: an outlined table without zebra stripes, `body2` text with medium-weight headers, 40px rows with dividers, a tinted selection, Material checkboxes, inputs and menus for filters and editors, a chevron for groups and row content, and an icon pager. It follows the theme's palette and dark mode, applies with or without a `Page`, and leaves a table alone when you pass another `theme`, with Panel 1.11 and 1.12. `theme_classes` adds `pmui-compact` and `pmui-comfortable` densities, `pmui-borderless`, `pmui-wrap` and `pmui-numbered-pages`; see [Style Tabulator Tables](https://panel-material-ui.holoviz.org/how_to/style_tabulator.html) ([#871](https://github.com/panel-extensions/panel-material-ui/pull/871), [#885](https://github.com/panel-extensions/panel-material-ui/pull/885))
* Collapse a `Page`'s docked navigation rail: the rail ends with a « button that hides it and gives its width back to the page, a » button at the left of the header brings it back, and Ctrl/Cmd+\ toggles it from anywhere in a served page, or while focus is inside a `Page` rendered inline, such as in a notebook. `Page.rail_open` holds the state so apps can persist it, and `rail_collapse_button=False` removes the bottom button. Below the `sm` breakpoint the rail stays in the menu drawer as before ([#866](https://github.com/panel-extensions/panel-material-ui/pull/866))
* Add a `labels` property to [`Tabs`](https://panel-material-ui.holoviz.org/reference/layouts/Tabs.html) and [`Accordion`](https://panel-material-ui.holoviz.org/reference/layouts/Accordion.html) that returns the tab or section titles in order, with `None` for headers given as components, and can be assigned to relabel them ([#864](https://github.com/panel-extensions/panel-material-ui/pull/864))
* Compile your own `MaterialUIComponent` against the bundle of panel-material-ui: React, emotion, Material UI, dayjs and the parts of the icons, date pickers and tree view that panel-material-ui ships are shared through the import map, so the compiled bundle holds only your code and follows the page's theme. The shared modules are listed in [Write and Compile Your Own MaterialUIComponent](https://panel-material-ui.holoviz.org/how_to/compile_custom_components.html) and are a public API ([#870](https://github.com/panel-extensions/panel-material-ui/pull/870))
* Panel's [`JSON`](https://panel.holoviz.org/reference/panes/JSON.html) pane switches between its light and dark theme and [`Perspective`](https://panel.holoviz.org/reference/panes/Perspective.html) between `pro` and `pro-dark` with dark mode, as the `CodeEditor` does; other Perspective themes are left alone ([#884](https://github.com/panel-extensions/panel-material-ui/pull/884))
* Support the `center-left`, `center-center` and `center-right` [notification](https://panel-material-ui.holoviz.org/reference/global/Notifications.html) positions, which used to shoot across the screen and vanish ([#856](https://github.com/panel-extensions/panel-material-ui/pull/856))
* Recall previously sent messages in [`ChatAreaInput`](https://panel-material-ui.holoviz.org/reference/chat/ChatAreaInput.html) and [`ChatInterface`](https://panel-material-ui.holoviz.org/reference/chat/ChatInterface.html) with the up arrow key in an empty input, stepping further back while the recalled message is unchanged, and forward again with the down arrow key. Messages sent with Enter and with the send button are remembered in the browser until the page is reloaded ([#890](https://github.com/panel-extensions/panel-material-ui/pull/890))
* Keep typing while a [`ChatInterface`](https://panel-material-ui.holoviz.org/reference/chat/ChatInterface.html) responds with `when_busy="queue"`, on Panel releases that support it: messages sent in the meantime wait above the input with edit and remove buttons and are sent once the response finishes, merged into one message unless `merge_queued=False`. The up arrow key takes the newest queued message back into the input for editing before it recalls sent messages, and the stop button sits next to the send button. With `when_busy="interrupt"` the input also stays enabled, so a new message restarts the response ([#891](https://github.com/panel-extensions/panel-material-ui/pull/891))
* A [`Feed`](https://panel-material-ui.holoviz.org/reference/layouts/Feed.html) keeps the child you last clicked or typed in visible when it changes height, for example when a card is expanded or a chat answer switches to a taller tab, and children resizing above the view no longer move what you are reading. A wheel, touch or scroll-key gesture pauses the adjustment, and `keep_in_view=False` turns it off ([#918](https://github.com/panel-extensions/panel-material-ui/pull/918))
* Scrolling up even one pixel in a `ChatFeed` or `ChatInterface` pauses automatic scrolling while a reply streams, which also fixes clipping in fixed-height feeds. The scroll-to-latest arrow counts the messages that arrive while you read, a subtle fade marks the bottom of the visible text, and clicking the arrow or scrolling to the end resumes following ([#919](https://github.com/panel-extensions/panel-material-ui/pull/919))
* [`Table`](https://panel-material-ui.holoviz.org/reference/panes/Table.html) caps text columns without a `width` at `max_column_width` (320px by default) and wraps longer text, so a long note or URL no longer stretches the table or gets cut off. A column's `max_width` overrides the cap, and `max_column_width=None` keeps text on one line ([#917](https://github.com/panel-extensions/panel-material-ui/pull/917))

### 🐛 Bug Fixes

* Center the `Tabulator` pager icons in their buttons and place the row counter between the page size selector and the buttons ([#898](https://github.com/panel-extensions/panel-material-ui/pull/898))
* Keep content-sized layouts such as `Column` and `Tabs` from briefly collapsing while replacement children render ([#899](https://github.com/panel-extensions/panel-material-ui/pull/899))
* Stop a scrolled `Feed` or `ChatFeed` from jumping to the top when a dialog opens beside it ([#900](https://github.com/panel-extensions/panel-material-ui/pull/900))
* Commit the current text to `value` when `enter_pressed` fires (Enter in `TextInput` and `PasswordInput`, Shift+Enter in `TextAreaInput`). Enter now submits even when a phone keyboard still has the last word underlined, unless the input method uses Enter to confirm a candidate ([#903](https://github.com/panel-extensions/panel-material-ui/pull/903), [#905](https://github.com/panel-extensions/panel-material-ui/pull/905))
* Commit a typed tag in a `Table` cell when the field loses focus or a phone keyboard sends Enter while composing a word ([#906](https://github.com/panel-extensions/panel-material-ui/pull/906))
* Show the error message `ChatFeed` sends when a callback raises, and messages with custom `renderers`, which failed to reach the browser ([#878](https://github.com/panel-extensions/panel-material-ui/pull/878))
* Render `MaterialUIComponent` subclasses again with current Panel, and load them from the bundle the page already uses instead of a second copy from the CDN, so they follow the page's theme and dark mode ([#870](https://github.com/panel-extensions/panel-material-ui/pull/870))
* Apply hex, rgb and named CSS colors set as the `color` of [`Typography`](https://panel-material-ui.holoviz.org/reference/panes/Typography.html), which Material UI 9 dropped, leaving the text black; palette colors work as before ([#880](https://github.com/panel-extensions/panel-material-ui/pull/880))
* Keep a [`Typography`](https://panel-material-ui.holoviz.org/reference/panes/Typography.html) whose object is updated from a callback from sometimes showing its own markup, such as `<p>General</p>`, and keep a [`Table`](https://panel-material-ui.holoviz.org/reference/panes/Table.html) from replacing its data frame with records ([#889](https://github.com/panel-extensions/panel-material-ui/pull/889))
* Keep the thumbs of vertical sliders below the label: at the end value a thumb covered the label, and at the start value it overhung the bottom of the widget ([#881](https://github.com/panel-extensions/panel-material-ui/pull/881))
* Open the description tooltip of an empty widget such as [`MultiChoice`](https://panel-material-ui.holoviz.org/reference/widgets/MultiChoice.html), [`TextInput`](https://panel-material-ui.holoviz.org/reference/widgets/TextInput.html) or a date picker, whose icon ignored the pointer, and keep the newlines in descriptions and helper text ([#882](https://github.com/panel-extensions/panel-material-ui/pull/882))
* Respect `align` on the children of `Row`, `Column` and the other Material layouts on first render instead of only after a later relayout ([#851](https://github.com/panel-extensions/panel-material-ui/pull/851))
* Keep explicit Bokeh styles and the styles set in a custom `doc.theme` when a [`Page`](https://panel-material-ui.holoviz.org/reference/page/Page.html) themes a plot, match theme entries by subclass, and stop the themed values from being synced back to the figure, which froze a re-rendered plot in the theme it last had ([#858](https://github.com/panel-extensions/panel-material-ui/pull/858))
* Keep the temporary drawers of an inline [`Page`](https://panel-material-ui.holoviz.org/reference/page/Page.html) inside it, which made pages embedding one, such as the `Page` reference page, scroll to the bottom on load and on every click ([#846](https://github.com/panel-extensions/panel-material-ui/pull/846))
* Apply the `sx` of a served [`Page`](https://panel-material-ui.holoviz.org/reference/page/Page.html) to its temporary sidebar and contextbar, which were mounted outside its root, so rules such as `& .contextbar` had no effect on them ([#883](https://github.com/panel-extensions/panel-material-ui/pull/883))
* Stop default-colored text and outlined buttons from hovering as a near-white square in dark mode ([#853](https://github.com/panel-extensions/panel-material-ui/pull/853), [#854](https://github.com/panel-extensions/panel-material-ui/pull/854))
* Start the sidebar of a [`Page`](https://panel-material-ui.holoviz.org/reference/page/Page.html) with the default `sidebar_variant="auto"` closed below the `sm` breakpoint, where it is a temporary drawer that used to cover the page on load; wider screens are unchanged ([#869](https://github.com/panel-extensions/panel-material-ui/pull/869))
* Restore the size of a [`Drawer`](https://panel-material-ui.holoviz.org/reference/layouts/Drawer.html) switched back from `temporary` to an inline variant, which left a blank strip ([#853](https://github.com/panel-extensions/panel-material-ui/pull/853))
* Keep the image or file when a queued chat message is edited and a caption is added to it ([#908](https://github.com/panel-extensions/panel-material-ui/pull/908))
* Keep [`Table`](https://panel-material-ui.holoviz.org/reference/panes/Table.html) row IDs exact, so a click on one of two rows with IDs such as `2**53` and `2**53 + 1` no longer acts on the other, and validate events against the rows that were sent. `Table` raises a `ValueError` if two IDs are equal as strings, and changing `columns` on a rendered data frame works without resending the rows ([#909](https://github.com/panel-extensions/panel-material-ui/pull/909))
* Keep the scroll position of a layout through nested renders, and make `enter_pressed` watchers on text inputs see the submitted text, with a delayed clear no longer erasing a newer draft ([#910](https://github.com/panel-extensions/panel-material-ui/pull/910))
* Stop IME candidate selection in a `CommandPalette` from triggering actions and closing the dialog, keep early key presses in the `NestedBreadcrumbs` menus, and keep the `active` destination of a `NavigationRail` through badge updates and items with duplicate sub-destination labels ([#911](https://github.com/panel-extensions/panel-material-ui/pull/911))
* Keep code themes and palette overrides when only `light` or `dark` is configured, so a button no longer stays blue instead of red or shows the default code colors after switching to dark mode ([#912](https://github.com/panel-extensions/panel-material-ui/pull/912))
* Redact `PasswordInput` values from Panel's logs on Panel versions that support log redaction ([#916](https://github.com/panel-extensions/panel-material-ui/pull/916))
* Keep a `Divider` in place when its orientation or size changes, and leave equal space at both ends of a vertical divider with `variant="middle"` ([#915](https://github.com/panel-extensions/panel-material-ui/pull/915))
* Let subclasses of Panel-based components exclude a parameter with `None` or define a transform with a string in the mapping class variables under mypy 2.5 ([#914](https://github.com/panel-extensions/panel-material-ui/pull/914))

### 📚 Documentation

* Document the compact heading scale `Typography` uses and how to restore Material UI's heading sizes ([#869](https://github.com/panel-extensions/panel-material-ui/pull/869))
* Explain where the logo, site name and title of a [`Page`](https://panel-material-ui.holoviz.org/reference/page/Page.html) link to and how to use `site_url` ([#850](https://github.com/panel-extensions/panel-material-ui/pull/850))

## Version 0.17.0

Panel Material UI 0.17.0 makes the components faster and sturdier under load. Streaming into a chat, constructing and updating widgets, large option lists, dynamic tabs and dark mode switches cost a fraction of what they did, `Page` and `NotificationArea` no longer leak, the theme is tracked per session, `Select` supports an integer `size` for a scrollable list like `pn.widgets.Select`, classic `DataFrame` and Markdown tables match MUI tables, and the new `Fullscreen` wrapper and `Reveal` utility let any component take over the screen and point users at elements on the page. Many edge cases in inputs, sliders, pickers, uploads, chat and layouts are fixed as well. Several of these changes alter behaviour you may notice, so they are listed first.

Many thanks to @philippjfr and @YashAnand69 for their contributions to this release.

### 📦 Compatibility & Dependency Updates

* panel-material-ui now requires Panel 1.10, Bokeh 3.10 and Python 3.12 or later ([#839](https://github.com/panel-extensions/panel-material-ui/pull/839))
* Load MUI 9.6 and MUI X 9.18 instead of 9.0, which fixes stuck exit transitions, a "Maximum update depth exceeded" error in `AutocompleteInput` and the menus, sliders committing a stale value or drifting on keyboard steps, and input event handlers being dropped. MUI also changes some keyboard and ARIA behavior: [`RadioButtonGroup`](https://panel-material-ui.holoviz.org/reference/widgets/RadioButtonGroup.html) and [`CheckButtonGroup`](https://panel-material-ui.holoviz.org/reference/widgets/CheckButtonGroup.html) use a roving tabindex, so Tab enters the group once and the arrow keys move between the buttons, [`AutocompleteInput`](https://panel-material-ui.holoviz.org/reference/widgets/AutocompleteInput.html) completes an automatically highlighted option inline, and [`Tree`](https://panel-material-ui.holoviz.org/reference/menus/Tree.html) reports `aria-selected` instead of `aria-checked` when checkboxes are off ([#841](https://github.com/panel-extensions/panel-material-ui/pull/841))
* While a [`TextInput`](https://panel-material-ui.holoviz.org/reference/widgets/TextInput.html), [`PasswordInput`](https://panel-material-ui.holoviz.org/reference/widgets/PasswordInput.html) or [`TextAreaInput`](https://panel-material-ui.holoviz.org/reference/widgets/TextAreaInput.html) has focus, `value_input` updates sent from Python are applied once the user pauses typing for 300 ms or finishes an IME composition, so a callback that transforms the text no longer drops keystrokes. A change made from Python while the user is typing therefore appears after that pause ([#799](https://github.com/panel-extensions/panel-material-ui/pull/799))
* [`IntInput`](https://panel-material-ui.holoviz.org/reference/widgets/IntInput.html) and [`FloatInput`](https://panel-material-ui.holoviz.org/reference/widgets/FloatInput.html) clamp typed values to `start` and `end`, update `value_throttled` when a typed value is committed and once stepping with the arrow buttons or keys pauses for `wheel_wait` ms, step from the typed text with the arrow keys, and no longer commit on Enter or blur when the value was not edited ([#799](https://github.com/panel-extensions/panel-material-ui/pull/799))
* Searchable [`Select`](https://panel-material-ui.holoviz.org/reference/widgets/Select.html) and [`MultiChoice`](https://panel-material-ui.holoviz.org/reference/widgets/MultiChoice.html) menus render options in pages of 200, followed by an "N more options" row that shows the next page when clicked, and always show the selected and bookmarked options. `MultiChoice.option_limit` and `search_option_limit`, which were previously ignored, now set this page size without and with a search string, also for menus that are not searchable. [`AutocompleteInput`](https://panel-material-ui.holoviz.org/reference/widgets/AutocompleteInput.html) renders at most 200 matches, with a note to keep typing ([#800](https://github.com/panel-extensions/panel-material-ui/pull/800))
* [`Accordion`](https://panel-material-ui.holoviz.org/reference/layouts/Accordion.html) now unmounts the contents of collapsed sections, like `Card` and `Details` already did, so state that only lives in the browser (an embedded iframe, media playback, the scroll position inside a section) resets when a section collapses. State synced to Python, such as widget values, is kept ([#802](https://github.com/panel-extensions/panel-material-ui/pull/802))
* [`Tabs`](https://panel-material-ui.holoviz.org/reference/layouts/Tabs.html) and [`Accordion`](https://panel-material-ui.holoviz.org/reference/layouts/Accordion.html) shift `active` and `disabled` along with the objects when one is removed with `pop`, `remove`, `clear` or the tab close button, so the same items stay selected and disabled, and clamp them when a shorter list is assigned to `objects` ([#802](https://github.com/panel-extensions/panel-material-ui/pull/802))
* Sliders and [`ColorPicker`](https://panel-material-ui.holoviz.org/reference/widgets/ColorPicker.html) send `value` to Python at most every 50 ms while dragging instead of on every pointer move, so `value` watchers fire less often during a drag. The final value is always sent, before `value_throttled`, even when the component is removed mid-drag. Float and range sliders now reject a `step` of zero or less, which used to produce `NaN` or fail to render ([#804](https://github.com/panel-extensions/panel-material-ui/pull/804), [#807](https://github.com/panel-extensions/panel-material-ui/pull/807))
* The theme is now tracked per session. A component's `dark_theme` only sets `config.theme` inside a session, so constructing `Button(dark_theme=True)`, `Page(dark_theme=True)` or `ThemeToggle(value=True)` at import time, in `pn.cache` or in a thread no longer makes every later session dark, and in a notebook it no longer changes the theme of later cells. Once the theme of a session was switched with a [`ThemeToggle`](https://panel-material-ui.holoviz.org/reference/page/ThemeToggle.html), the [`Page`](https://panel-material-ui.holoviz.org/reference/page/Page.html) toggle or from Python, components created later follow it instead of switching the page back. In a notebook, changing `dark_theme` from Python on one component now also switches the other components in the same output ([#806](https://github.com/panel-extensions/panel-material-ui/pull/806))
* [`FileInput`](https://panel-material-ui.holoviz.org/reference/widgets/FileInput.html) counts each file once against `max_total_file_size` (a single 60 byte file used to exceed a 100 byte limit), uploads empty files instead of silently dropping them, keeps files with the same name from different folders of a directory upload apart and shows one progress bar for the whole batch. An upload rejected by the size limits no longer raises `ValueError: Unknown status: error` on the server and discards the partial upload. `ChatAreaInput` uploads share these fixes ([#805](https://github.com/panel-extensions/panel-material-ui/pull/805))
* [`Select`](https://panel-material-ui.holoviz.org/reference/widgets/Select.html) now takes an integer `size`, the number of visible options, like `pn.widgets.Select`, and renders a scrollable list box when it is greater than 1. The visual size moves to a new `visual_size` parameter, as on `MultiSelect` and `MultiChoice`; `size='small'`, `'medium'` and `'large'` still work and are forwarded to `visual_size` ([#814](https://github.com/panel-extensions/panel-material-ui/pull/814))
* [`DiscreteSlider`](https://panel-material-ui.holoviz.org/reference/widgets/DiscreteSlider.html) `value` and `value_throttled` default to `None`, as in `pn.widgets.DiscreteSlider`, so the slider renders with empty `options` (disabled, with a `-` label) and starts on the first option instead of `0`. When `options` change, a value that is no longer valid resets to the first option ([#812](https://github.com/panel-extensions/panel-material-ui/pull/812))
* Small [`Select`](https://panel-material-ui.holoviz.org/reference/widgets/Select.html) and [`MultiSelect`](https://panel-material-ui.holoviz.org/reference/widgets/MultiSelect.html) widgets use MUI's own small styling, so their labels line up with `TextInput` and they are 40px tall like the other small inputs instead of 35px ([#797](https://github.com/panel-extensions/panel-material-ui/pull/797))
* [`Dialog`](https://panel-material-ui.holoviz.org/reference/layouts/Dialog.html) now closes when Escape is pressed, controlled by the new `close_on_escape` parameter (default `True`). Previously Escape only closed it when `close_on_click` was set. Set `close_on_escape=False` on dialogs the user must answer ([#826](https://github.com/panel-extensions/panel-material-ui/pull/826))
* The default [`Dialog`](https://panel-material-ui.holoviz.org/reference/layouts/Dialog.html) `title_variant` changes from `h3` to `h5`, a smaller title in line with Material's dialog title; pass `title_variant='h3'` to keep the old size ([#826](https://github.com/panel-extensions/panel-material-ui/pull/826))

### 🆕 New Components

* [`Fullscreen`](https://panel-material-ui.holoviz.org/reference/wrappers/Fullscreen.html) wraps a component and lets it take over the screen, from its toggle button, its `active` parameter, a toggle class anywhere on the page or a document event for shortcuts. Where the browser refuses full screen it covers the window instead; while active the rest of the page is inert, focus moves into the component and returns to the trigger on exit, and an optional `toolbar` sits beside the exit button ([#830](https://github.com/panel-extensions/panel-material-ui/pull/830), [#831](https://github.com/panel-extensions/panel-material-ui/pull/831), [#834](https://github.com/panel-extensions/panel-material-ui/pull/834), [#835](https://github.com/panel-extensions/panel-material-ui/pull/835))
* [`Reveal`](https://panel-material-ui.holoviz.org/reference/global/Reveal.html) scrolls to the elements carrying a CSS class, searching through shadow roots, and briefly outlines them in a theme color ([#830](https://github.com/panel-extensions/panel-material-ui/pull/830))

### 🔧 Enhancements

* A [`Popup`](https://panel-material-ui.holoviz.org/reference/layouts/Popup.html) with the new `modal=False` behaves as a non-modal dialog: no backdrop, the page stays usable, the focus moves in when it opens, Escape closes it and returns the focus to its trigger, Tab moves between the trigger and the popup without trapping, and the trigger reports `aria-haspopup` and `aria-expanded`. A new `label` names the popup for screen readers ([#829](https://github.com/panel-extensions/panel-material-ui/pull/829), [#832](https://github.com/panel-extensions/panel-material-ui/pull/832))
* Buttons (`Button`, `IconButton`, `Fab`, `Toggle`, `MenuButton`, `SplitButton`, `MenuToggle`, `FileDownload`, `FileInput`) and `ToggleIcon` accept `aria_label`, `aria_expanded` and an `aria` dict of further ARIA attributes, `Button`, `Fab` and `IconButton` show a count or short text with the new `badge`, `badge_color` and `badge_max`, and `MenuButton`, `MenuToggle` and `SplitButton` report `aria-haspopup`, `aria-expanded` and `aria-controls` for their menu ([#829](https://github.com/panel-extensions/panel-material-ui/pull/829), [#832](https://github.com/panel-extensions/panel-material-ui/pull/832))
* [`Drawer`](https://panel-material-ui.holoviz.org/reference/layouts/Drawer.html) runs callbacks registered with the new `on_transition` once it has finished opening or closing, e.g. to update content that depends on the room it leaves ([#829](https://github.com/panel-extensions/panel-material-ui/pull/829))
* In dark mode, primary colored text (text and outlined buttons, links, selected tabs and toggle buttons, outlined chips, focused input labels and outlines, primary `Typography` and icon buttons) uses a new `palette.primary.text`, a tint of the primary that reaches 4.5:1 contrast on the page background and on elevated surfaces, while fills keep `primary.main`. Set `primary.text` in `theme_config` to choose your own tint; light mode is unchanged ([#828](https://github.com/panel-extensions/panel-material-ui/pull/828))
* Add an `actions` parameter to [`Dialog`](https://panel-material-ui.holoviz.org/reference/layouts/Dialog.html) that renders buttons in a right-aligned footer which stays in view while the content scrolls, align the close button with the title, show dividers while the content scrolls, give dialogs a minimum width and use smaller margins on phones ([#826](https://github.com/panel-extensions/panel-material-ui/pull/826))
* Style the tables of classic `DataFrame` and `Markdown` panes to match MUI tables, with a rounded outline, row dividers, a themed header and row hover that follow the dark theme ([#795](https://github.com/panel-extensions/panel-material-ui/pull/795))
* Stream into [`ChatMessage`](https://panel-material-ui.holoviz.org/reference/chat/ChatMessage.html) and [`ChatFeed`](https://panel-material-ui.holoviz.org/reference/chat/ChatFeed.html) without re-syncing the whole page on every token. Streaming 500 tokens into the last message of a 500 message feed went from about 20 s to 0.2 s, the same as Panel's own `ChatFeed` ([#798](https://github.com/panel-extensions/panel-material-ui/pull/798))
* Construct widgets up to twice as fast and set `TextInput.value` on a rendered widget twice as fast, by unlocking only the readonly parameters that are being synced, not creating per-instance parameter copies for constructor arguments and aligning the `button_type`/`button_style` aliases up front, and keep that speed with the per-session theme by following `dark_theme` changes through the existing synced-parameter watcher ([#803](https://github.com/panel-extensions/panel-material-ui/pull/803), [#808](https://github.com/panel-extensions/panel-material-ui/pull/808))
* Process the options of [`Select`](https://panel-material-ui.holoviz.org/reference/widgets/Select.html), [`MultiChoice`](https://panel-material-ui.holoviz.org/reference/widgets/MultiChoice.html), [`CrossSelector`](https://panel-material-ui.holoviz.org/reference/widgets/CrossSelector.html) and [`AutocompleteInput`](https://panel-material-ui.holoviz.org/reference/widgets/AutocompleteInput.html) in linear time. Re-rendering a `Select` with 50,000 options went from about 2.7 s to 30 ms, and opening a searchable `Select` with 10,000 options from 2 s to 0.2 s ([#800](https://github.com/panel-extensions/panel-material-ui/pull/800))
* Switch the active tab or section of a `dynamic=True` [`Tabs`](https://panel-material-ui.holoviz.org/reference/layouts/Tabs.html) or [`Accordion`](https://panel-material-ui.holoviz.org/reference/layouts/Accordion.html) with a single `objects` update and reused placeholders, four to five times faster and with a third to a quarter of the traffic per switch ([#802](https://github.com/panel-extensions/panel-material-ui/pull/802))
* Switch dark mode with a single message from the browser and one batched update from Python instead of one round trip per component, and build each theme once per switch ([#806](https://github.com/panel-extensions/panel-material-ui/pull/806))
* Stop range sliders from echoing `value_start` and `value_end` back to the browser on every drag update, and reassemble [`FileInput`](https://panel-material-ui.holoviz.org/reference/widgets/FileInput.html) chunks in linear time, which takes a 1 GB upload in 10 MB chunks from about 7 s to under 0.1 s ([#804](https://github.com/panel-extensions/panel-material-ui/pull/804), [#805](https://github.com/panel-extensions/panel-material-ui/pull/805))
* Cache the synced parameters of each component class, which cuts the time to render large layouts, e.g. a `pn.ui.Column` of 200 widgets from 534 to 335 ms together with holoviz/panel#9067 ([#796](https://github.com/panel-extensions/panel-material-ui/pull/796))

### 🐛 Bug Fixes

* Stop every [`Page`](https://panel-material-ui.holoviz.org/reference/page/Page.html) from being kept alive by its `pn.state.busy` link, which also made each callback slower the more pages had been created. A `Page` only follows `pn.state.busy` while it is rendered and keeps following it after `busy` was overwritten ([#801](https://github.com/panel-extensions/panel-material-ui/pull/801), [#807](https://github.com/panel-extensions/panel-material-ui/pull/807))
* Stop the [notification area](https://panel-material-ui.holoviz.org/reference/global/Notifications.html) from leaking a notification and a watcher on every sync and every dismissed notification, make `clear()` work for notifications assigned directly and stop its browser event handlers from piling up when it is re-rendered ([#801](https://github.com/panel-extensions/panel-material-ui/pull/801))
* Build the [`ChatMessage`](https://panel-material-ui.holoviz.org/reference/chat/ChatMessage.html) layout once instead of twice, which registered every watcher twice and created a second, discarded input area per message ([#798](https://github.com/panel-extensions/panel-material-ui/pull/798))
* Send a date picked again in [`DatePicker`](https://panel-material-ui.holoviz.org/reference/widgets/DatePicker.html) after Python reset the value, keep partial edits in [`TimePicker`](https://panel-material-ui.holoviz.org/reference/widgets/TimePicker.html) local until they form a valid time instead of sending `None`, and ignore malformed time strings instead of raising ([#799](https://github.com/panel-extensions/panel-material-ui/pull/799))
* Accept exponent notation like `1e-3` when typing into [`FloatInput`](https://panel-material-ui.holoviz.org/reference/widgets/FloatInput.html) and the editable sliders, and keep stepping a `FloatInput` correctly through values like `2e-7` ([#799](https://github.com/panel-extensions/panel-material-ui/pull/799), [#807](https://github.com/panel-extensions/panel-material-ui/pull/807))
* Stop pressing Enter in a searchable [`Select`](https://panel-material-ui.holoviz.org/reference/widgets/Select.html) without a match from crashing the component ([#800](https://github.com/panel-extensions/panel-material-ui/pull/800))
* Render an object listed more than once in [`Tabs`](https://panel-material-ui.holoviz.org/reference/layouts/Tabs.html), [`Accordion`](https://panel-material-ui.holoviz.org/reference/layouts/Accordion.html) and the other layouts in the right place with the right label, close the right tab when a repeated tab is closed, and keep custom `Accordion` headers with their section when `objects` is replaced ([#802](https://github.com/panel-extensions/panel-material-ui/pull/802))
* Keep the `value_input` parameter of text inputs readonly after the first `value` change ([#803](https://github.com/panel-extensions/panel-material-ui/pull/803))
* Let Python own the `toggled` state of [`MenuToggle`](https://panel-material-ui.holoviz.org/reference/menus/MenuToggle.html) items, so a click toggles an item exactly once regardless of when the browser writes the model back ([#810](https://github.com/panel-extensions/panel-material-ui/pull/810))
* Render [`Rating`](https://panel-material-ui.holoviz.org/reference/widgets/Rating.html) with a `description` instead of failing, stop `Rating(end=...)` from changing the bounds of every later `Rating`, and clamp `value` when `end` is lowered below it ([#804](https://github.com/panel-extensions/panel-material-ui/pull/804))
* Respect `fixed_start` and `fixed_end` when changing [`EditableIntSlider`](https://panel-material-ui.holoviz.org/reference/widgets/EditableIntSlider.html) and the other editable sliders with the keyboard, extend `start` and `end` like typed values do, revert empty or invalid input instead of committing `0`, and commit edits made after pressing Enter ([#804](https://github.com/panel-extensions/panel-material-ui/pull/804))
* Create one download URL per file in [`FileDownload`](https://panel-material-ui.holoviz.org/reference/widgets/FileDownload.html) instead of one per re-render, release it when the data changes, and stop clearing the data from raising an error ([#805](https://github.com/panel-extensions/panel-material-ui/pull/805))
* Stop Bokeh toolbar, tooltip, Ace, Tabulator and Split stylesheets from growing on every theme change, fix the `Page` header contrast for a custom primary color and keep the global CSS variables in sync with the theme in unmanaged documents ([#806](https://github.com/panel-extensions/panel-material-ui/pull/806))
* Contain render errors in production builds, including errors raised while building the theme: the failing component renders nothing and recovers once its parameters change, and an invalid `theme_config` falls back to the default theme ([#806](https://github.com/panel-extensions/panel-material-ui/pull/806))
* Stop [`ChatMessage`](https://panel-material-ui.holoviz.org/reference/chat/ChatMessage.html) from forcing a `Viewer` to a height of 500px, from restyling HTML and Markdown nested inside a `Card` or `ChatStep`, and from wrapping short messages early with `margin=0`, and give panes that start empty the message style once content arrives ([#794](https://github.com/panel-extensions/panel-material-ui/pull/794))
* Keep text typed into [`ChatAreaInput`](https://panel-material-ui.holoviz.org/reference/chat/ChatAreaInput.html) while the previous message is being sent, instead of clearing it once the server acknowledges the message ([#815](https://github.com/panel-extensions/panel-material-ui/pull/815))
* Fix the label placement of [`Select`](https://panel-material-ui.holoviz.org/reference/widgets/Select.html) and [`MultiSelect`](https://panel-material-ui.holoviz.org/reference/widgets/MultiSelect.html) at `size='small'`, make `MultiChoice` respect `visual_size` and size the outlined notch to the label at `size='large'` ([#797](https://github.com/panel-extensions/panel-material-ui/pull/797))
* Let [`DatePicker`](https://panel-material-ui.holoviz.org/reference/widgets/DatePicker.html), [`DatetimePicker`](https://panel-material-ui.holoviz.org/reference/widgets/DatetimePicker.html) and [`TimePicker`](https://panel-material-ui.holoviz.org/reference/widgets/TimePicker.html) stretch with `sizing_mode='stretch_width'` and apply a user `sx` ([#813](https://github.com/panel-extensions/panel-material-ui/pull/813))
* Make the default [`IconButton`](https://panel-material-ui.holoviz.org/reference/widgets/IconButton.html) color legible in dark mode, which left e.g. the [`Card`](https://panel-material-ui.holoviz.org/reference/layouts/Card.html) collapse chevron, the `Dialog` close button and the `PasswordInput` reveal toggle nearly invisible ([#811](https://github.com/panel-extensions/panel-material-ui/pull/811))
* Stop an empty [`Page`](https://panel-material-ui.holoviz.org/reference/page/Page.html) sidebar or contextbar from shifting the main area, which could hide the left 320px of the content or push it past the right edge of the window ([#817](https://github.com/panel-extensions/panel-material-ui/pull/817))
* Inset [`ChatAreaInput`](https://panel-material-ui.holoviz.org/reference/chat/ChatAreaInput.html)'s text from the left edge when it has no attach or actions button, and stop Enter from sending the text while `disabled_enter` is set ([#819](https://github.com/panel-extensions/panel-material-ui/pull/819), [#820](https://github.com/panel-extensions/panel-material-ui/pull/820))
* Keep the children of a [`Feed`](https://panel-material-ui.holoviz.org/reference/layouts/Feed.html) mounted, and keep following the newest message, once it holds more objects than its window, also when the browser lags behind the server ([#821](https://github.com/panel-extensions/panel-material-ui/pull/821), [#824](https://github.com/panel-extensions/panel-material-ui/pull/824))
* Open [`Select`](https://panel-material-ui.holoviz.org/reference/widgets/Select.html), [`MultiChoice`](https://panel-material-ui.holoviz.org/reference/widgets/MultiChoice.html) and `DateRangePicker` from the keyboard, focus a searchable menu's search field when it opens, return focus to the widget when it closes and announce the options and selection to screen readers ([#836](https://github.com/panel-extensions/panel-material-ui/pull/836))
* Re-infer a layout's sizing when its children change, so a responsive child added after the first render, e.g. to an initially empty `Column`, makes the layout stretch as Panel's own layouts do ([#837](https://github.com/panel-extensions/panel-material-ui/pull/837))
* Keep the `width` and `height` given to a vertical slider instead of swapping them, so `FloatSlider(orientation='vertical', width=123, height=321)` renders 123 px wide and 321 px high ([#840](https://github.com/panel-extensions/panel-material-ui/pull/840))
* Read component sources as UTF-8 when compiling the bundle, so non-ASCII text such as the [`Tabs`](https://panel-material-ui.holoviz.org/reference/layouts/Tabs.html) close button and the [`NestedBreadcrumbs`](https://panel-material-ui.holoviz.org/reference/menus/NestedBreadcrumbs.html) placeholder is no longer garbled on Windows when the bundle is compiled with Panel 1.11 or components are loaded from source, e.g. with `--dev` ([#842](https://github.com/panel-extensions/panel-material-ui/pull/842))

## Version 0.16.7

Panel Material UI 0.16.7 adds a `site` parameter to the [`Page`](https://panel-material-ui.holoviz.org/reference/page/Page.html) header for multi-page deployments, keeps the header full width and places the main scrollbar at the edge of the page when `main_width` is set, and fixes `DiscreteSlider` with throttling enabled.

Many thanks to @philippjfr, @hoxbro and @AaryanRS for their contributions to this release.

### 🔧 Enhancements

* Add a `site` parameter to [`Page`](https://panel-material-ui.holoviz.org/reference/page/Page.html), which shows the header as `site / title`, with the site name and logo linking to `site_url` and the title linking to the current app, as in the classic Panel templates ([#783](https://github.com/panel-extensions/panel-material-ui/pull/783))

### 🐛 Bug Fixes

* Keep the [`Page`](https://panel-material-ui.holoviz.org/reference/page/Page.html) header full width when `main_width` is set, and rename `app_bar_width` to `header_width`. `app_bar_width` still works as a deprecated alias ([#781](https://github.com/panel-extensions/panel-material-ui/pull/781))
* Place the main scrollbar of the [`Page`](https://panel-material-ui.holoviz.org/reference/page/Page.html) at the right edge of the page instead of next to the centered content when `main_width` is set, so mouse-wheel scrolling in the gutters also scrolls the main area ([#788](https://github.com/panel-extensions/panel-material-ui/pull/788))
* Only link the [`Page`](https://panel-material-ui.holoviz.org/reference/page/Page.html) logo and title to the default `site_url` of `"/"` in served applications, so clicking them in a notebook output or an exported HTML file no longer navigates away. Pass `site_url="/"` explicitly to keep the link, e.g. in an app converted with `panel convert` ([#782](https://github.com/panel-extensions/panel-material-ui/pull/782))
* Map the `value_throttled` index of [`DiscreteSlider`](https://panel-material-ui.holoviz.org/reference/widgets/DiscreteSlider.html) to the option value, which raised a `ValueError` with `pn.extension(throttled=True)` ([#784](https://github.com/panel-extensions/panel-material-ui/pull/784))
* Give `Row` and `Column` a layout direction, so `scroll=True` scrolls along the layout's own axis and a HoloViews pane with `widget_layout=pmui.Row` sizes its widgets horizontally ([#785](https://github.com/panel-extensions/panel-material-ui/pull/785))

### 🧪 Infrastructure & Developer Experience

* Add a `jsconfig.json` for the TypeScript language server and update ESLint ([#773](https://github.com/panel-extensions/panel-material-ui/pull/773))
* Stop `compile-dev` from picking up the editor `jsconfig.json` paths, which bundled duplicate copies of MUI and Emotion and rendered components unstyled ([#789](https://github.com/panel-extensions/panel-material-ui/pull/789))

## Version 0.16.6

Panel Material UI 0.16.6 fixes custom `MaterialUIComponent`s failing to load in served applications, sizes [`FlexBox`](https://panel-material-ui.holoviz.org/reference/layouts/FlexBox.html) children along the flex direction, and corrects a number of examples and claims in the how-to guides.

Many thanks to @philippjfr for their contributions to this release.

### 🐛 Bug Fixes

* Restore the import map of a custom `MaterialUIComponent` in served applications, which failed with `Unable to resolve specifier 'react'`, and support a file-based `_esm`, including a `pathlib.Path` ([#778](https://github.com/panel-extensions/panel-material-ui/pull/778))
* Size the children of [`FlexBox`](https://panel-material-ui.holoviz.org/reference/layouts/FlexBox.html) along the `flex_direction` instead of always treating it as a column, and stretch it along that direction by default, as the classic `pn.FlexBox` does, instead of collapsing to zero width ([#777](https://github.com/panel-extensions/panel-material-ui/pull/777))

### 📚 Documentation

* Fix incorrect claims and broken examples in the how-to guides on theming, dark mode, typography, branding, icons, plotting and custom components ([#779](https://github.com/panel-extensions/panel-material-ui/pull/779))

## Version 0.16.5

Panel Material UI 0.16.5 adds a `"standard"` Bokeh chart style with a soft frame, axis lines and a legend box, which is now the default for plots displayed on their own, e.g. in a notebook output, and loads the bundle from Panel's Jupyter server extension endpoint in notebooks so it no longer depends on the CDN.

Many thanks to @philippjfr for their contributions to this release.

### 🔧 Enhancements

* Add a `"standard"` value for `theme_config["chart_style"]`, between `"minimal"` and `"classic"`, with a soft plot frame, axis lines and major ticks, a legend box and a bold title. Plots displayed on their own default to it, while a [`Page`](https://panel-material-ui.holoviz.org/reference/page/Page.html) and served applications keep the `"minimal"` style ([#774](https://github.com/panel-extensions/panel-material-ui/pull/774))

### 🐛 Bug Fixes

* Load the bundle JS, bundle CSS and Material icons from Panel's Jupyter server extension endpoint in notebooks when it is available, instead of always forcing the CDN ([#775](https://github.com/panel-extensions/panel-material-ui/pull/775))

## Version 0.16.4

Panel Material UI 0.16.4 themes classic components displayed on their own in a notebook, so a `pn.ui.Tabulator` or Bokeh plot in a notebook output looks the same as in a served application without restyling the rest of the notebook, and keeps slider thumbs within the bounds of the widget.

Many thanks to @philippjfr for their contributions to this release.

### 🔧 Enhancements

* Theme classic components at the root of a notebook output, giving them the same Material theme variables and Bokeh theme as in a served application, scoped to the output and following the notebook theme ([#770](https://github.com/panel-extensions/panel-material-ui/pull/770))

### 🐛 Bug Fixes

* Keep the thumbs of [`IntSlider`](https://panel-material-ui.holoviz.org/reference/widgets/IntSlider.html), [`RangeSlider`](https://panel-material-ui.holoviz.org/reference/widgets/RangeSlider.html) and the other sliders within the widget at their start and end values instead of overhanging the container edge ([#771](https://github.com/panel-extensions/panel-material-ui/pull/771))

## Version 0.16.3

Panel Material UI 0.16.3 makes components follow the notebook theme in nteract, including nteract embedded in Kilo Desktop, and on pages built with the pydata-sphinx-theme, switching between light and dark whenever the theme changes.

Many thanks to @philippjfr for their contributions to this release.

### 🔧 Enhancements

* Follow the theme advertised through `data-theme` on the root element, as set by nteract output frames and the pydata-sphinx-theme, and track it live alongside the VSCode and JupyterLab themes ([#768](https://github.com/panel-extensions/panel-material-ui/pull/768))

## Version 0.16.2

Panel Material UI 0.16.2 makes components follow the editor theme when they are displayed in VSCode and JupyterLab notebooks, adds a `dynamic` option to [`Accordion`](https://panel-material-ui.holoviz.org/reference/layouts/Accordion.html) that only renders expanded cards, and fixes `Switch` and `ToggleIcon` rejecting an integer `width`.

Many thanks to @philippjfr and @ghostiee-11 for their contributions to this release.

### 🔧 Enhancements

* Follow the editor theme in VSCode and JupyterLab notebooks, switching components between light and dark whenever the editor theme changes ([#764](https://github.com/panel-extensions/panel-material-ui/pull/764))
* Add a `dynamic` option to [`Accordion`](https://panel-material-ui.holoviz.org/reference/layouts/Accordion.html), matching [`Tabs`](https://panel-material-ui.holoviz.org/reference/layouts/Tabs.html), so the contents of a card are only rendered while it is expanded ([#757](https://github.com/panel-extensions/panel-material-ui/pull/757))
* Support `focus()` on [`Player`](https://panel-material-ui.holoviz.org/reference/widgets/Player.html) and [`DiscretePlayer`](https://panel-material-ui.holoviz.org/reference/widgets/DiscretePlayer.html), focusing the slider so the arrow keys step through frames ([#758](https://github.com/panel-extensions/panel-material-ui/pull/758))

### 🐛 Bug Fixes

* Accept an integer `width` on [`Switch`](https://panel-material-ui.holoviz.org/reference/widgets/Switch.html) and [`ToggleIcon`](https://panel-material-ui.holoviz.org/reference/widgets/ToggleIcon.html), as on their classic Panel counterparts ([#766](https://github.com/panel-extensions/panel-material-ui/pull/766))
* Stop the tooltip wrapper from remounting buttons and other widgets with a `description`, which lost their focus, state and open popovers on re-render ([#760](https://github.com/panel-extensions/panel-material-ui/pull/760))
* Keep a component's `dark_theme` change instead of reverting it to the global dark mode store's value when the store was empty on first render ([#764](https://github.com/panel-extensions/panel-material-ui/pull/764))
* Stop number inputs from dropping keystrokes when typing quickly ([#763](https://github.com/panel-extensions/panel-material-ui/pull/763))
* Render the headers of inactive tabs when [`Tabs`](https://panel-material-ui.holoviz.org/reference/layouts/Tabs.html) is `dynamic` ([#762](https://github.com/panel-extensions/panel-material-ui/pull/762))
* Register `Tabs` and `Feed` as users of child models shared with other layouts, so removing a component from one layout no longer breaks it in the other ([#759](https://github.com/panel-extensions/panel-material-ui/pull/759))

## Version 0.16.1

Panel Material UI 0.16.1 renders menus, dropdowns, pickers, tooltips, popups and dialogs in the browser top layer, so they no longer end up behind or clipped by other components, and renders a [`Page`](https://panel-material-ui.holoviz.org/reference/page/Page.html) inline when it is displayed in a notebook.

Many thanks to @philippjfr for their contributions to this release.

### 🐛 Bug Fixes

* Render overlays such as [`Select`](https://panel-material-ui.holoviz.org/reference/widgets/Select.html) and [`AutocompleteInput`](https://panel-material-ui.holoviz.org/reference/widgets/AutocompleteInput.html) dropdowns, menus, pickers, tooltips, [`Popup`](https://panel-material-ui.holoviz.org/reference/layouts/Popup.html) and [`Dialog`](https://panel-material-ui.holoviz.org/reference/layouts/Dialog.html) in the browser top layer, above other components' stacking contexts and outside scrolling or transformed containers ([#749](https://github.com/panel-extensions/panel-material-ui/pull/749))
* Render a [`Page`](https://panel-material-ui.holoviz.org/reference/page/Page.html) inline in notebooks and nested layouts, scope its theme styles to the page, and make components follow its `dark_theme` ([#750](https://github.com/panel-extensions/panel-material-ui/pull/750))

### 📚 Documentation

* Drop layout heights from reference examples that only made room for overlays ([#751](https://github.com/panel-extensions/panel-material-ui/pull/751))

## Version 0.16.0

Panel Material UI 0.16.0 prepares the components for integration into Panel 1.10, where they become available under the `pn.ui` namespace. Material widgets now match the parameters and defaults of their classic Panel counterparts, the package hooks into Panel's design system instead of patching Panel's templates, and new [`StaticText`](https://panel-material-ui.holoviz.org/reference/widgets/StaticText.html), `ToggleGroup`, `ArrayInput` and `DatetimeRangeInput` widgets fill the remaining gaps. The release also adds a draggable [`FloatPanel`](https://panel-material-ui.holoviz.org/reference/layouts/FloatPanel.html) layout and draggable [`MenuList`](https://panel-material-ui.holoviz.org/reference/menus/MenuList.html) items, and themes classic `Terminal`, `Gauge` and indicator figures.

Many thanks to @philippjfr for their contributions to this release.

### 🆕 New Components

* Add draggable [`FloatPanel`](https://panel-material-ui.holoviz.org/reference/layouts/FloatPanel.html) layout ([#739](https://github.com/panel-extensions/panel-material-ui/pull/739))
* Add [`StaticText`](https://panel-material-ui.holoviz.org/reference/widgets/StaticText.html) and `ToggleGroup` widgets ([#742](https://github.com/panel-extensions/panel-material-ui/pull/742), [#745](https://github.com/panel-extensions/panel-material-ui/pull/745))
* Add `ArrayInput` and `DatetimeRangeInput` widgets ([#735](https://github.com/panel-extensions/panel-material-ui/pull/735))

### 🔧 Enhancements

* Add draggable [`MenuList`](https://panel-material-ui.holoviz.org/reference/menus/MenuList.html) items via the `draggable` and `drag_type` parameters ([#746](https://github.com/panel-extensions/panel-material-ui/pull/746))
* Align Material widgets with classic Panel APIs, adding `LinearProgress.max`, `DiscreteSlider.formatter`, `CrossSelector.definition_order` and `CrossSelector.filter_fn`, a `variant` for button groups, and support for the classic `solid` and `outline` button styles ([#735](https://github.com/panel-extensions/panel-material-ui/pull/735))
* Theme classic `Terminal`, `Gauge` and indicator figures, and render subclasses defined outside the package ([#743](https://github.com/panel-extensions/panel-material-ui/pull/743))
* Support `:material/...:` icon tokens in [`AutocompleteInput`](https://panel-material-ui.holoviz.org/reference/widgets/AutocompleteInput.html) options ([#741](https://github.com/panel-extensions/panel-material-ui/pull/741))

### 📦 Compatibility & Dependency Updates

* Use Panel 1.10 design hooks instead of replacing Panel's base templates at import time ([#740](https://github.com/panel-extensions/panel-material-ui/pull/740))
* Slider defaults now match Panel: continuous and range sliders default to `end=1` instead of `100`, and `IntSlider` defaults to `start=0` instead of `1` ([#735](https://github.com/panel-extensions/panel-material-ui/pull/735))

### 🐛 Bug Fixes

* Preserve reactive range slider bounds ([#736](https://github.com/panel-extensions/panel-material-ui/pull/736))
* Expose [`RadioButtonGroup`](https://panel-material-ui.holoviz.org/reference/widgets/RadioButtonGroup.html) and [`CheckButtonGroup`](https://panel-material-ui.holoviz.org/reference/widgets/CheckButtonGroup.html) active indices to `jslink` ([#737](https://github.com/panel-extensions/panel-material-ui/pull/737))
* Align [`ChatMessage`](https://panel-material-ui.holoviz.org/reference/chat/ChatMessage.html) header and footer layout with Panel ([#738](https://github.com/panel-extensions/panel-material-ui/pull/738))
* Render labels, search and disabled options for dict [`Select`](https://panel-material-ui.holoviz.org/reference/widgets/Select.html) options ([#744](https://github.com/panel-extensions/panel-material-ui/pull/744))

### 📚 Documentation

* Explain the `panel.ui` integration in the banner on reference pages that replace a classic Panel component ([#747](https://github.com/panel-extensions/panel-material-ui/pull/747))

## Version 0.15.0

Panel Material UI 0.15.0 introduces Material UI implementations of the [`Player`](https://panel-material-ui.holoviz.org/reference/widgets/Player.html), [`DiscretePlayer`](https://panel-material-ui.holoviz.org/reference/widgets/DiscretePlayer.html), [`FileSelector`](https://panel-material-ui.holoviz.org/reference/widgets/FileSelector.html), and [`ColorMap`](https://panel-material-ui.holoviz.org/reference/widgets/ColorMap.html) widgets. The release also adds universal support for Material UI icon tokens in text, exposes consistent size controls and aligned margins across widgets, ensures [`DatePicker`](https://panel-material-ui.holoviz.org/reference/widgets/DatePicker.html) and [`DatetimePicker`](https://panel-material-ui.holoviz.org/reference/widgets/DatetimePicker.html) preserve partial entries, and adds conda packaging to the `pyviz` channel.

Many thanks to @philippjfr for their contributions to this release.

### 🆕 New Widgets

* Add [`Player`](https://panel-material-ui.holoviz.org/reference/widgets/Player.html) and [`DiscretePlayer`](https://panel-material-ui.holoviz.org/reference/widgets/DiscretePlayer.html) widgets ([#721](https://github.com/panel-extensions/panel-material-ui/pull/721))
* Add [`FileSelector`](https://panel-material-ui.holoviz.org/reference/widgets/FileSelector.html) widget ([#722](https://github.com/panel-extensions/panel-material-ui/pull/722))
* Add [`ColorMap`](https://panel-material-ui.holoviz.org/reference/widgets/ColorMap.html) widget ([#725](https://github.com/panel-extensions/panel-material-ui/pull/725))

### 🔧 Enhancements

* Add universal support for `:material/...:` icons in text ([#723](https://github.com/panel-extensions/panel-material-ui/pull/723))
* Expose size controls and align margins across widgets ([#727](https://github.com/panel-extensions/panel-material-ui/pull/727))

### 🐛 Bug Fixes

* Ensure [`DatePicker`](https://panel-material-ui.holoviz.org/reference/widgets/DatePicker.html) and [`DatetimePicker`](https://panel-material-ui.holoviz.org/reference/widgets/DatetimePicker.html) do not clear on partial entry ([#720](https://github.com/panel-extensions/panel-material-ui/pull/720))
* Ensure [`ColorMap`](https://panel-material-ui.holoviz.org/reference/widgets/ColorMap.html) widget menu closes ([#729](https://github.com/panel-extensions/panel-material-ui/pull/729))
* Respect global Material design if it's a subclass ([#730](https://github.com/panel-extensions/panel-material-ui/pull/730))

### 🧪 Infrastructure & Developer Experience

* Configure conda build to upload to the `pyviz` channel ([#728](https://github.com/panel-extensions/panel-material-ui/pull/728))

## Version 0.14.2

Panel Material UI 0.14.2 improves [`MenuBar`](https://panel-material-ui.holoviz.org/reference/menus/MenuBar.html) submenu behavior, opening submenus on hover and propagating close events.

Many thanks to @philippjfr for their contributions to this release.

### 🐛 Bug Fixes

* Ensure [`MenuBar`](https://panel-material-ui.holoviz.org/reference/menus/MenuBar.html) opens submenus on hover and propagates close ([#717](https://github.com/panel-extensions/panel-material-ui/pull/717))

## Version 0.14.1

Panel Material UI 0.14.1 is a micro-release focused on performance and correctness when serving components from a server. Resources served from the server now include a version hash so that stale assets are no longer cached across releases, and the ESM file watcher is skipped entirely when the package is installed rather than in development mode. The release also fixes sizing and positioning issues with the docked `Drawer` variant.

Many thanks to @hoxbro and @philippjfr for their contributions to this release.

### 🔧 Enhancements

* Add version hash when serving resources from server ([#712](https://github.com/panel-extensions/panel-material-ui/pull/712))
* Do not watch ESM files when the package is installed ([#713](https://github.com/panel-extensions/panel-material-ui/pull/713))

### 🐛 Bug Fixes

* Various fixes for docked [`Drawer`](https://panel-material-ui.holoviz.org/reference/layouts/Drawer.html) variant sizing/positioning ([#709](https://github.com/panel-extensions/panel-material-ui/pull/709))

### 📚 Documentation

* Fix wrong url ([#711](https://github.com/panel-extensions/panel-material-ui/pull/711))


## Version 0.14.0

Panel Material UI 0.14.0 introduces a new [`Clickable`](https://panel-material-ui.holoviz.org/reference/wrappers/Clickable.html) wrapper component and a docked variant for [`Drawer`](https://panel-material-ui.holoviz.org/reference/layouts/Drawer.html), along with several enhancements to the `Drawer` API including `inline` mode and a configurable dock icon. The release also brings a fix for failed connection error display and several smaller fixes and improvements.

Many thanks to @philippjfr for their contributions to this release.

### 🧩 New Components

* Add [`Clickable`](https://panel-material-ui.holoviz.org/reference/wrappers/Clickable.html) wrapper component ([#698](https://github.com/panel-extensions/panel-material-ui/pull/698))

### 🔧 Enhancements

* Implement docked variant for [`Drawer`](https://panel-material-ui.holoviz.org/reference/layouts/Drawer.html) ([#696](https://github.com/panel-extensions/panel-material-ui/pull/696))
* Expose dock icon for docked [`Drawer`](https://panel-material-ui.holoviz.org/reference/layouts/Drawer.html) ([#700](https://github.com/panel-extensions/panel-material-ui/pull/700))
* Add `inline` parameter to [`Drawer`](https://panel-material-ui.holoviz.org/reference/layouts/Drawer.html) ([#703](https://github.com/panel-extensions/panel-material-ui/pull/703))
* Expose [`FileInput`](https://panel-material-ui.holoviz.org/reference/widgets/FileInput.html).`uploaded_label` ([#708](https://github.com/panel-extensions/panel-material-ui/pull/708))
* Ensure [`EditableSlider`](https://panel-material-ui.holoviz.org/reference/widgets/EditableSlider.html) updates in throttled mode ([#702](https://github.com/panel-extensions/panel-material-ui/pull/702))
* Display errors on failed connection ([#694](https://github.com/panel-extensions/panel-material-ui/pull/694))

### 🐛 Bug Fixes

* Guard against undefined forward refs ([#699](https://github.com/panel-extensions/panel-material-ui/pull/699))
* Ensure [`MultiChoice`](https://panel-material-ui.holoviz.org/reference/widgets/MultiChoice.html) does not overflow in height ([#707](https://github.com/panel-extensions/panel-material-ui/pull/707))


## Version 0.13.0

Panel Material UI 0.13.0 introduces the [`AppBar`](https://panel-material-ui.holoviz.org/reference/page/AppBar.html) and [`MenuBar`](https://panel-material-ui.holoviz.org/reference/menus/MenuBar.html) components, adds `error_state` and `helper_text` support across all input widgets, and brings several Page layout improvements including configurable `main_width` and `app_bar_width`. The release also includes fixes for contextbar variants, skeleton sizing, and various UI polish.

Many thanks to @ahuang11, @ghostiee-11, and @philippjfr for their contributions to this release.

### 🆕 New Components

* Add [`AppBar`](https://panel-material-ui.holoviz.org/reference/layouts/AppBar.html) component ([#680](https://github.com/panel-extensions/panel-material-ui/pull/680))
* Add [`MenuBar`](https://panel-material-ui.holoviz.org/reference/menus/MenuBar.html) component ([#671](https://github.com/panel-extensions/panel-material-ui/pull/671))

### 🔧 Enhancements

* Add `error_state` and `helper_text` for all input widgets ([#670](https://github.com/panel-extensions/panel-material-ui/pull/670))
* Add `main_width` and `app_bar_width` to [`Page`](https://panel-material-ui.holoviz.org/reference/page/Page.html) ([#684](https://github.com/panel-extensions/panel-material-ui/pull/684))
* Disable +/- buttons when [`FloatInput`](https://panel-material-ui.holoviz.org/reference/widgets/FloatInput.html)/[`IntInput`](https://panel-material-ui.holoviz.org/reference/widgets/IntInput.html) are disabled ([#691](https://github.com/panel-extensions/panel-material-ui/pull/691))

### 🐛 Bug Fixes

* Fix [`Chip`](https://panel-material-ui.holoviz.org/reference/widgets/Chip.html) rendering bug ([#693](https://github.com/panel-extensions/panel-material-ui/pull/693))
* Fix [`NestedSelect`](https://panel-material-ui.holoviz.org/reference/widgets/NestedSelect.html) `stretch_width` ([#681](https://github.com/panel-extensions/panel-material-ui/pull/681))
* Fix [`Skeleton`](https://panel-material-ui.holoviz.org/reference/wrappers/Skeleton.html) stretch sizing ([#668](https://github.com/panel-extensions/panel-material-ui/pull/668))
* Various fixes for persistent contextbar variants ([#676](https://github.com/panel-extensions/panel-material-ui/pull/676))
* Only show the slider label colon when the value is shown ([#690](https://github.com/panel-extensions/panel-material-ui/pull/690))

### 🎨 UI Improvements

* Do not use outlined [`ToggleIcon`](https://panel-material-ui.holoviz.org/reference/widgets/ToggleIcon.html) variant when `active_icon` is provided ([#682](https://github.com/panel-extensions/panel-material-ui/pull/682))
* Add `row_spacing` to [`Grid`](https://panel-material-ui.holoviz.org/reference/layouts/Grid.html) documentation example ([#683](https://github.com/panel-extensions/panel-material-ui/pull/683))

### 📚 Documentation

* Add missing section to documentation ([#667](https://github.com/panel-extensions/panel-material-ui/pull/667))


## Version 0.12.0

Panel Material UI 0.12.0 introduces a new class of Wrapper components that wrap child components to add visual effects or overlays, including [`Transition`](https://panel-material-ui.holoviz.org/reference/wrappers/Transition.html) for animated reveals, [`Badge`](https://panel-material-ui.holoviz.org/reference/wrappers/Badge.html) for notification indicators, and [`Tooltip`](https://panel-material-ui.holoviz.org/reference/wrappers/Tooltip.html) for contextual hints on hover. The release also adds the [`StepperMenu`](https://panel-material-ui.holoviz.org/reference/menus/StepperMenu.html) widget, [`DateRangePicker`](https://panel-material-ui.holoviz.org/reference/widgets/DateRangePicker.html) and [`DatetimeRangePicker`](https://panel-material-ui.holoviz.org/reference/widgets/DatetimeRangePicker.html), converts [`Avatar`](https://panel-material-ui.holoviz.org/reference/widgets/Avatar.html) and [`Chip`](https://panel-material-ui.holoviz.org/reference/widgets/Chip.html) to proper widgets, makes the [`Page`](https://panel-material-ui.holoviz.org/reference/page/Page.html) contextbar resizable and configurable, adds configurable chart styling for Bokeh/Vizzu plots, markdown rendering for the [`Alert`](https://panel-material-ui.holoviz.org/reference/layouts/Alert.html) layout, and static type checking with a `py.typed` marker.

Many thanks to @ahuang11, @senlinyang98-crypto and @philippjfr for their contributions to this release.

### 🧩 New Wrapper Components

This release introduces wrapper components, a new category of components that wrap a child component to add visual effects, overlays, or interactive behaviors.

* Add [`Transition`](https://panel-material-ui.holoviz.org/reference/wrappers/Transition.html) wrapper for animated transitions (collapse, fade, grow, slide, zoom) ([#652](https://github.com/panel-extensions/panel-material-ui/pull/652))
* Add [`Badge`](https://panel-material-ui.holoviz.org/reference/wrappers/Badge.html) wrapper to display notification badges on child components ([#634](https://github.com/panel-extensions/panel-material-ui/pull/634))
* Add [`Tooltip`](https://panel-material-ui.holoviz.org/reference/wrappers/Tooltip.html) wrapper to show tooltips on hover ([#633](https://github.com/panel-extensions/panel-material-ui/pull/633))
* Reimplement [`Skeleton`](https://panel-material-ui.holoviz.org/reference/wrappers/Skeleton.html) as a Wrapper component ([#654](https://github.com/panel-extensions/panel-material-ui/pull/654))

### 🆕 New Widgets

* Add [`StepperMenu`](https://panel-material-ui.holoviz.org/reference/menus/StepperMenu.html) widget ([#631](https://github.com/panel-extensions/panel-material-ui/pull/631))
* Implement [`DateRangePicker`](https://panel-material-ui.holoviz.org/reference/widgets/DateRangePicker.html) and [`DatetimeRangePicker`](https://panel-material-ui.holoviz.org/reference/widgets/DatetimeRangePicker.html) ([#641](https://github.com/panel-extensions/panel-material-ui/pull/641))

### 🔧 Enhancements

* Convert [`Avatar`](https://panel-material-ui.holoviz.org/reference/widgets/Avatar.html) and [`Chip`](https://panel-material-ui.holoviz.org/reference/widgets/Chip.html) from a Pane to a Widget ([#653](https://github.com/panel-extensions/panel-material-ui/pull/653))
* Add `contextbar_resizable` and `contextbar_variant` parameters to [`Page`](https://panel-material-ui.holoviz.org/reference/page/Page.html) ([#657](https://github.com/panel-extensions/panel-material-ui/pull/657))
* Make `chart_style` configurable for Bokeh and Vizzu theming ([#660](https://github.com/panel-extensions/panel-material-ui/pull/660))
* Add markdown rendering support to [`Alert`](https://panel-material-ui.holoviz.org/reference/layouts/Alert.html) layout ([#661](https://github.com/panel-extensions/panel-material-ui/pull/661))
* Enable type checking with mypy and add `py.typed` marker ([#655](https://github.com/panel-extensions/panel-material-ui/pull/655))

### 🐛 Bug Fixes

* Ensure [`Button`](https://panel-material-ui.holoviz.org/reference/widgets/Button.html)-like components respect `variant` ([#642](https://github.com/panel-extensions/panel-material-ui/pull/642))
* Set a default icon for [`Rating`](https://panel-material-ui.holoviz.org/reference/widgets/Rating.html) so it is visible ([#643](https://github.com/panel-extensions/panel-material-ui/pull/643))
* Use `label` instead of `name` to fix deprecation warning ([#632](https://github.com/panel-extensions/panel-material-ui/pull/632))
* Fix closable handling for last tab in [`Tabs`](https://panel-material-ui.holoviz.org/reference/layouts/Tabs.html) ([#662](https://github.com/panel-extensions/panel-material-ui/pull/662))
* Support `size` on [`MultiSelect`](https://panel-material-ui.holoviz.org/reference/widgets/MultiSelect.html) to control visible rows ([#663](https://github.com/panel-extensions/panel-material-ui/pull/663))


## Version 0.11.2

The `panel-material-ui` 0.11.2 release primarily fixes a few bugs and regressions related to the MUI v9 and panel 1.9.0 updates. Many thanks to @philippjfr for his contributions to this release.

### 🐛 Bug Fixes

* Fix regression in [`FileInput`](https://panel-material-ui.holoviz.org/reference/widgets/FileInput.html).view related to name/label rename in panel
* Align and fix handling of custom menus in notebook and other non-standard environments ([#636](https://github.com/panel-extensions/panel-material-ui/pull/636))
* Ensure [`ChatAreaInput`](https://panel-material-ui.holoviz.org/reference/chat/ChatAreaInput.html) clears on submit ([#638](https://github.com/panel-extensions/panel-material-ui/pull/638))
* Improve handling of loading spinner in default template ([#639](https://github.com/panel-extensions/panel-material-ui/pull/639))


## Version 0.11.1

The `panel-material-ui` 0.11.1 aligns `ChatFeed` and `ChatInterface` with the API of other `MaterialComponent` classes in the library. Many thanks to @philippjfr for his contributions to this release.

### ✨ Enhancements

* Expose `dark_theme`, `sx` and `theme_config` on [`ChatFeed`](https://panel-material-ui.holoviz.org/reference/chat/ChatFeed.html) and [`ChatInterface`](https://panel-material-ui.holoviz.org/reference/chat/ChatInterface.html) ([#635](https://github.com/panel-extensions/panel-material-ui/pull/635))


## Version 0.11.0

Panel Material UI 0.11.0 is headlined by an upgrade to MUI v9, bringing the library up to date with the latest Material UI ecosystem.  The release also delivers improved Vizzu theming and a new minimal Bokeh theme that integrates more cleanly with Material UI layouts.

Many thanks to the contributors to this release including: @philippjfr and @hoxbro.

### ✨ Enhancements
* Bump MUI to v9 ([#629](https://github.com/panel-extensions/panel-material-ui/pull/629))
* Allow providing `sx` to control [`Tabs`](https://panel-material-ui.holoviz.org/reference/layouts/Tabs.html) content area styling

### 🎨 UI Improvements
* Improve Bokeh and Vizzu theming ([#626](https://github.com/panel-extensions/panel-material-ui/pull/626))

### 📚 Documentation
* Align [`DatePicker`](https://panel-material-ui.holoviz.org/reference/widgets/DatePicker.html) documentation with actual behavior ([#628](https://github.com/panel-extensions/panel-material-ui/pull/628))

## Version 0.10.0

Panel Material UI 0.10.0 introduces new layout and chat capabilities, including a `Feed` layout component, "mention" support in `ChatInterface`, and scroll behaviors for `Column`. The release also brings several menu and navigation improvements, compatibility with the upcoming Panel 1.9.0 release, and a range of bug fixes and UI polish.

Many thanks to the contributors to this release including: @philippjfr, @hoxbro, @ghostiee-11, @ahuang11, and @AtharvaJaiswal005.

### ✨ Enhancements

* Implement [`Feed`](https://panel-material-ui.holoviz.org/reference/layouts/Feed.html) layout component ([#608](https://github.com/panel-extensions/panel-material-ui/pull/608))
* Add mention support to [`ChatInterface`](https://panel-material-ui.holoviz.org/reference/chat/ChatInterface.html) ([#607](https://github.com/panel-extensions/panel-material-ui/pull/607))
* Add `placeholder` parameter to [`ChatInterface`](https://panel-material-ui.holoviz.org/reference/chat/ChatInterface.html) ([#588](https://github.com/panel-extensions/panel-material-ui/pull/588))
* Add tooltip support to [`Chip`](https://panel-material-ui.holoviz.org/reference/widgets/Chip.html) ([#622](https://github.com/panel-extensions/panel-material-ui/pull/622))
* Add separator support to [`MenuButton`](https://panel-material-ui.holoviz.org/reference/menus/MenuButton.html) ([#620](https://github.com/panel-extensions/panel-material-ui/pull/620))
* Implement scroll behaviors for `Column` ([#606](https://github.com/panel-extensions/panel-material-ui/pull/606))

### 🐛 Bug Fixes
* Fix [`DatePicker`](https://panel-material-ui.holoviz.org/reference/widgets/DatePicker.html) not clearing correctly ([#618](https://github.com/panel-extensions/panel-material-ui/pull/618))
* Fix menu divider handling ([#621](https://github.com/panel-extensions/panel-material-ui/pull/621))
* Fix editing message background fill not stretching with additional lines ([#604](https://github.com/panel-extensions/panel-material-ui/pull/604))

### 📦 Compatibility & Dependency Updates

* Compatibility with Panel 1.9.0 ([#616](https://github.com/panel-extensions/panel-material-ui/pull/616))

### 🎨 UI Improvements
* Ensure `Tabulator` highlights odd rows correctly in light mode ([#619](https://github.com/panel-extensions/panel-material-ui/pull/619))
* Ensure grid color is applied to Bokeh plots ([#614](https://github.com/panel-extensions/panel-material-ui/pull/614))
* Optimize `sx`, RGB calculations, and dark theme toggling ([#609](https://github.com/panel-extensions/panel-material-ui/pull/609))

## Version 0.9.1

Panel Material UI 0.9.1 focuses on improving chat components, layout polish, and better integration with related Panel extensions such as `panel-reactflow`. The release also includes several UI fixes and documentation improvements.

Many thanks to the contributors to this release including: @philippjfr, @ghostiee-11, @ahuang11, @MarcSkovMadsen, and @hoxbro.

### ✨ Enhancements

* Add [`Chip`](https://panel-material-ui.holoviz.org/reference/widgets/Chip.html).disabled parameter to allow disabling chips ([#599](https://github.com/panel-extensions/panel-material-ui/pull/599))
* Add theme switching support for `panel-reactflow` integration ([#594](https://github.com/panel-extensions/panel-material-ui/pull/594))

### 🐛 Bug Fixes

* Fix [`ChatMessage`](https://panel-material-ui.holoviz.org/reference/chat/ChatMessage.html) edit functionality when rendered via React ESM components ([#600](https://github.com/panel-extensions/panel-material-ui/pull/600))
* Fix [`ChatInterface`](https://panel-material-ui.holoviz.org/reference/chat/ChatInterface.html) scroll behavior, focus handling, and message overflow ([#585](https://github.com/panel-extensions/panel-material-ui/pull/585))
* Fix [`MenuList`](https://panel-material-ui.holoviz.org/reference/menus/MenuList.html) rendering issues ([#584](https://github.com/panel-extensions/panel-material-ui/pull/584))
* Fix [`AutocompleteInput`](https://panel-material-ui.holoviz.org/reference/widgets/AutocompleteInput.html) not updating correctly when using dictionaries
* Fix menu rendering when used inside `panel-reactflow` layouts ([#590](https://github.com/panel-extensions/panel-material-ui/pull/590))

### 🎨 UI Improvements

* Align [`Page`](https://panel-material-ui.holoviz.org/reference/page/Page.html) logo correctly with the title ([#593](https://github.com/panel-extensions/panel-material-ui/pull/593))
* Hide [`LinearProgress`](https://panel-material-ui.holoviz.org/reference/indicators/LinearProgress.html) indicator when idle in the [`Page`](https://panel-material-ui.holoviz.org/reference/page/Page.html) header ([#574](https://github.com/panel-extensions/panel-material-ui/pull/574))
* Ensure bundled font files are loaded correctly ([#591](https://github.com/panel-extensions/panel-material-ui/pull/591))

### 📚 Documentation

* Combine training materials and improve documentation structure ([#598](https://github.com/panel-extensions/panel-material-ui/pull/598))
* Merge Plotly and Bokeh/HoloViews documentation sections ([#597](https://github.com/panel-extensions/panel-material-ui/pull/597))


## Version 0.9.0

This release includes enhancements, bug fixes, and documentation updates.

### ✨ Enhancements

- Add support for providing tooltip for menu items ([#570](https://github.com/panel-extensions/panel-material-ui/pull/570))
- Support icon shorthand for all widgets and menus ([#569](https://github.com/panel-extensions/panel-material-ui/pull/569))
- Add [`Pill`](https://panel-material-ui.holoviz.org/reference/widgets/Pill.html) and [`MultiPill`](https://panel-material-ui.holoviz.org/reference/widgets/MultiPill.html) widgets ([#568](https://github.com/panel-extensions/panel-material-ui/pull/568))
- Allow providing Theme overrides ([#565](https://github.com/panel-extensions/panel-material-ui/pull/565))
- Add ability to disable link on click in [`MenuList`](https://panel-material-ui.holoviz.org/reference/menus/MenuList.html) ([#560](https://github.com/panel-extensions/panel-material-ui/pull/560))

### 🐛 Bug Fixes

- Fix `MaterialUIComponent` ([#566](https://github.com/panel-extensions/panel-material-ui/pull/566))
- Ensure `icon_size` overrides standard size ([#556](https://github.com/panel-extensions/panel-material-ui/pull/556))

### 📚 Documentation

- Document how to use custom icons in MaterialUIComponent ([#571](https://github.com/panel-extensions/panel-material-ui/pull/571))
- Improve how-to indexing and titles ([#567](https://github.com/panel-extensions/panel-material-ui/pull/567))

## Version 0.8.1

This release includes enhancements, documentation updates, and developer/infrastructure improvements.

### ✨ Enhancements

- Unify Icon rendering ([#555](https://github.com/panel-extensions/panel-material-ui/pull/555))
- Add sync method to [`ChatAreaInput`](https://panel-material-ui.holoviz.org/reference/chat/ChatAreaInput.html) ([#552](https://github.com/panel-extensions/panel-material-ui/pull/552))
- Expose [`SpeedDial`](https://panel-material-ui.holoviz.org/reference/menus/SpeedDial.html).size ([#554](https://github.com/panel-extensions/panel-material-ui/pull/554))
- Tweak styles ([#553](https://github.com/panel-extensions/panel-material-ui/pull/553))

### 🧪 Infrastructure & Developer Experience

- Bump the gh-actions group with 2 updates ([#549](https://github.com/panel-extensions/panel-material-ui/pull/549))

## Version 0.8.0

This release includes enhancements, bug fixes, developer/infrastructure improvements, and additional changes.

### ✨ Enhancements

- Padding and sizing adjustments for [`MenuList`](https://panel-material-ui.holoviz.org/reference/menus/MenuList.html), [`Accordion`](https://panel-material-ui.holoviz.org/reference/layouts/Accordion.html) and [`CrossSelector`](https://panel-material-ui.holoviz.org/reference/widgets/CrossSelector.html) ([#544](https://github.com/panel-extensions/panel-material-ui/pull/544))
- Implement new [`Details`](https://panel-material-ui.holoviz.org/reference/layouts/Details.html) layout ([#533](https://github.com/panel-extensions/panel-material-ui/pull/533))
- Add support for [`TextAreaInput`](https://panel-material-ui.holoviz.org/reference/widgets/TextAreaInput.html).enter_pressed ([#537](https://github.com/panel-extensions/panel-material-ui/pull/537))
- Reduce margin on [`Page`](https://panel-material-ui.holoviz.org/reference/page/Page.html) theme toggle ([#536](https://github.com/panel-extensions/panel-material-ui/pull/536))
- Add Menu.update_item method ([#522](https://github.com/panel-extensions/panel-material-ui/pull/522))
- Implement [`MenuList`](https://panel-material-ui.holoviz.org/reference/menus/MenuList.html).collapsed for condensed menu ([#519](https://github.com/panel-extensions/panel-material-ui/pull/519))
- EditableSlider UI/UX improvements ([#501](https://github.com/panel-extensions/panel-material-ui/pull/501))
- LoadingTransform UI/UX improvements ([#503](https://github.com/panel-extensions/panel-material-ui/pull/503))
- Add [`FileDownload`](https://panel-material-ui.holoviz.org/reference/widgets/FileDownload.html).transfer method ([#515](https://github.com/panel-extensions/panel-material-ui/pull/515))

### 🐛 Bug Fixes

- Ensure mime types are set for woff font files ([#546](https://github.com/panel-extensions/panel-material-ui/pull/546))
- Fix [`Button`](https://panel-material-ui.holoviz.org/reference/widgets/Button.html) variant documentation ([#538](https://github.com/panel-extensions/panel-material-ui/pull/538))
- Fix [`CheckBoxGroup`](https://panel-material-ui.holoviz.org/reference/widgets/CheckBoxGroup.html)/[`RadioBoxGroup`](https://panel-material-ui.holoviz.org/reference/widgets/RadioBoxGroup.html) widgets error in components.py and update docs ([#527](https://github.com/panel-extensions/panel-material-ui/pull/527))
- Ensure [`ChatMessage`](https://panel-material-ui.holoviz.org/reference/chat/ChatMessage.html) header and footer objects are rendered ([#530](https://github.com/panel-extensions/panel-material-ui/pull/530))
- Fix missing loading_inset on Column/Row ([#524](https://github.com/panel-extensions/panel-material-ui/pull/524))
- Correctly handle different Icon variants ([#521](https://github.com/panel-extensions/panel-material-ui/pull/521))
- Ensure [`NestedBreadcrumbs`](https://panel-material-ui.holoviz.org/reference/menus/NestedBreadcrumbs.html) path does not override active ([#517](https://github.com/panel-extensions/panel-material-ui/pull/517))

### 🧪 Infrastructure & Developer Experience

- Bump the gh-actions group with 2 updates ([#516](https://github.com/panel-extensions/panel-material-ui/pull/516))

### 🗂️ Other

- Animate [`Page`](https://panel-material-ui.holoviz.org/reference/page/Page.html) sidebar collapse ([#545](https://github.com/panel-extensions/panel-material-ui/pull/545))
- Reset [`Tabs`](https://panel-material-ui.holoviz.org/reference/layouts/Tabs.html) min-height after transition ([#523](https://github.com/panel-extensions/panel-material-ui/pull/523))
- Always apply [`ChatMessage`](https://panel-material-ui.holoviz.org/reference/chat/ChatMessage.html) style overrides ([#520](https://github.com/panel-extensions/panel-material-ui/pull/520))

## Version 0.7.0

This release includes enhancements, bug fixes, and developer/infrastructure improvements.

### ✨ Enhancements

- Improve [`Tabs`](https://panel-material-ui.holoviz.org/reference/layouts/Tabs.html) height transitions ([#514](https://github.com/panel-extensions/panel-material-ui/pull/514))
- Reduce padding ([#513](https://github.com/panel-extensions/panel-material-ui/pull/513))
- Add [`TabMenu`](https://panel-material-ui.holoviz.org/reference/menus/TabMenu.html) component ([#511](https://github.com/panel-extensions/panel-material-ui/pull/511))
- Add [`MenuList`](https://panel-material-ui.holoviz.org/reference/menus/MenuList.html) and [`Tree`](https://panel-material-ui.holoviz.org/reference/menus/Tree.html) toggle_action ([#509](https://github.com/panel-extensions/panel-material-ui/pull/509))
- Add lazy_search to [`AutocompleteInput`](https://panel-material-ui.holoviz.org/reference/widgets/AutocompleteInput.html) ([#507](https://github.com/panel-extensions/panel-material-ui/pull/507))
- Add [`Tree`](https://panel-material-ui.holoviz.org/reference/menus/Tree.html) Menu component ([#506](https://github.com/panel-extensions/panel-material-ui/pull/506))
- Adjust theming of some components ([#505](https://github.com/panel-extensions/panel-material-ui/pull/505))
- Implement attached views anchored to the parent ([#174](https://github.com/panel-extensions/panel-material-ui/pull/174))
- Add Widget.focus() method ([#504](https://github.com/panel-extensions/panel-material-ui/pull/504))

### 🐛 Bug Fixes

- Ensure focus callback is registered once and cleaned up ([#510](https://github.com/panel-extensions/panel-material-ui/pull/510))
- Fix [`NestedBreadcrumbs`](https://panel-material-ui.holoviz.org/reference/menus/NestedBreadcrumbs.html) UI test on windows ([#508](https://github.com/panel-extensions/panel-material-ui/pull/508))

### 🧪 Infrastructure & Developer Experience

- Bump panel-material-ui version to 7.3.5 ([#512](https://github.com/panel-extensions/panel-material-ui/pull/512))

## Version 0.6.0

This release includes enhancements, bug fixes, developer/infrastructure improvements, and additional changes.

### ✨ Enhancements

- [`FileDownload`](https://panel-material-ui.holoviz.org/reference/widgets/FileDownload.html) UI/UX improvements ([#496](https://github.com/panel-extensions/panel-material-ui/pull/496))
- Add [`MenuList`](https://panel-material-ui.holoviz.org/reference/menus/MenuList.html).show_children parameter ([#494](https://github.com/panel-extensions/panel-material-ui/pull/494))
- Do not attempt to jslink parameters that do not support it ([#493](https://github.com/panel-extensions/panel-material-ui/pull/493))
- Add draggable/resizable sidebar functionality to MUI Drawer-based sidebar ([#476](https://github.com/panel-extensions/panel-material-ui/pull/476))
- Add [`NestedBreadcrumbs`](https://panel-material-ui.holoviz.org/reference/menus/NestedBreadcrumbs.html) menu component ([#488](https://github.com/panel-extensions/panel-material-ui/pull/488))
- [`MenuList`](https://panel-material-ui.holoviz.org/reference/menus/MenuList.html) UX/UI improvements ([#486](https://github.com/panel-extensions/panel-material-ui/pull/486))

### 🐛 Bug Fixes

- Fix initialization of [`ChatMessage`](https://panel-material-ui.holoviz.org/reference/chat/ChatMessage.html).avatar param ([#498](https://github.com/panel-extensions/panel-material-ui/pull/498))
- Various fixes to avoid parameter de-referencing ([#495](https://github.com/panel-extensions/panel-material-ui/pull/495))
- Ensure provided Menu value is not overridden by None active value ([#492](https://github.com/panel-extensions/panel-material-ui/pull/492))
- Ensure adding [`ThemeToggle`](https://panel-material-ui.holoviz.org/reference/page/ThemeToggle.html) to an app enables managed theme support ([#491](https://github.com/panel-extensions/panel-material-ui/pull/491))
- Fix [`ChatAreaInput`](https://panel-material-ui.holoviz.org/reference/chat/ChatAreaInput.html) status_ref handling ([#490](https://github.com/panel-extensions/panel-material-ui/pull/490))
- Fix [`TextAreaInput`](https://panel-material-ui.holoviz.org/reference/widgets/TextAreaInput.html).auto_grow ([#489](https://github.com/panel-extensions/panel-material-ui/pull/489))

### 🧪 Infrastructure & Developer Experience

- chore: Update pre-commit and fixes ([#502](https://github.com/panel-extensions/panel-material-ui/pull/502))
- Bump the gh-actions group with 4 updates ([#487](https://github.com/panel-extensions/panel-material-ui/pull/487))

### 🗂️ Other

- Remove button label as a link for [`FileDownload`](https://panel-material-ui.holoviz.org/reference/widgets/FileDownload.html) button when auto is False ([#500](https://github.com/panel-extensions/panel-material-ui/pull/500))
- Clear [`ChatAreaInput`](https://panel-material-ui.holoviz.org/reference/chat/ChatAreaInput.html) status ref before removal ([#499](https://github.com/panel-extensions/panel-material-ui/pull/499))

## Version 0.5.1

This release includes enhancements, bug fixes, and developer/infrastructure improvements.

### ✨ Enhancements

- Align [`Button`](https://panel-material-ui.holoviz.org/reference/widgets/Button.html) icon_size ([#473](https://github.com/panel-extensions/panel-material-ui/pull/473))
- Expose control over [`Accordion`](https://panel-material-ui.holoviz.org/reference/layouts/Accordion.html), [`Card`](https://panel-material-ui.holoviz.org/reference/layouts/Card.html), [`Dialog`](https://panel-material-ui.holoviz.org/reference/layouts/Dialog.html) title_variant ([#472](https://github.com/panel-extensions/panel-material-ui/pull/472))
- enh: Improve [`FileInput`](https://panel-material-ui.holoviz.org/reference/widgets/FileInput.html) ([#471](https://github.com/panel-extensions/panel-material-ui/pull/471))

### 🐛 Bug Fixes

- Ensure [`TextAreaInput`](https://panel-material-ui.holoviz.org/reference/widgets/TextAreaInput.html) height is respected ([#474](https://github.com/panel-extensions/panel-material-ui/pull/474))

### 🧪 Infrastructure & Developer Experience

- Bump the gh-actions group across 1 directory with 5 updates ([#478](https://github.com/panel-extensions/panel-material-ui/pull/478))

## Version 0.5.0

This release includes enhancements, bug fixes, documentation updates, developer/infrastructure improvements, and additional changes.

### ✨ Enhancements

- Register HoloViews widgets and template ([#469](https://github.com/panel-extensions/panel-material-ui/pull/469))
- Reduce [`Accordion`](https://panel-material-ui.holoviz.org/reference/layouts/Accordion.html) padding ([#468](https://github.com/panel-extensions/panel-material-ui/pull/468))
- Implement [`TextAreaInput`](https://panel-material-ui.holoviz.org/reference/widgets/TextAreaInput.html).resizable ([#436](https://github.com/panel-extensions/panel-material-ui/pull/436))
- Update to Mui v7 ([#459](https://github.com/panel-extensions/panel-material-ui/pull/459))
- enh: Add size to [`CrossSelector`](https://panel-material-ui.holoviz.org/reference/widgets/CrossSelector.html) ([#456](https://github.com/panel-extensions/panel-material-ui/pull/456))
- Implement support for reconnect notifications ([#444](https://github.com/panel-extensions/panel-material-ui/pull/444))
- Improve upload progress reporting ([#458](https://github.com/panel-extensions/panel-material-ui/pull/458))
- Minor Chat tweaks ([#451](https://github.com/panel-extensions/panel-material-ui/pull/451))
- Improve [`ChatAreaInput`](https://panel-material-ui.holoviz.org/reference/chat/ChatAreaInput.html)'s upload experience ([#440](https://github.com/panel-extensions/panel-material-ui/pull/440))
- Add border to active [`MenuList`](https://panel-material-ui.holoviz.org/reference/menus/MenuList.html) item ([#449](https://github.com/panel-extensions/panel-material-ui/pull/449))
- Implement [`IconButton`](https://panel-material-ui.holoviz.org/reference/widgets/IconButton.html) href and target ([#435](https://github.com/panel-extensions/panel-material-ui/pull/435))
- Align button menu components ([#425](https://github.com/panel-extensions/panel-material-ui/pull/425))

### 🐛 Bug Fixes

- Fix href support on [`MenuButton`](https://panel-material-ui.holoviz.org/reference/menus/MenuButton.html) items ([#467](https://github.com/panel-extensions/panel-material-ui/pull/467))
- Ensure [`FileDownload`](https://panel-material-ui.holoviz.org/reference/widgets/FileDownload.html) fetches latest data ([#464](https://github.com/panel-extensions/panel-material-ui/pull/464))
- Fix default item open state handling in List component #454 ([#455](https://github.com/panel-extensions/panel-material-ui/pull/455))
- Ensure CSS icon_size is permitted on [`IconButton`](https://panel-material-ui.holoviz.org/reference/widgets/IconButton.html) and [`ToggleIcon`](https://panel-material-ui.holoviz.org/reference/widgets/ToggleIcon.html) ([#453](https://github.com/panel-extensions/panel-material-ui/pull/453))
- Fix [`Dialog`](https://panel-material-ui.holoviz.org/reference/layouts/Dialog.html) padding and close button alignment ([#452](https://github.com/panel-extensions/panel-material-ui/pull/452))
- Fix [`Accordion`](https://panel-material-ui.holoviz.org/reference/layouts/Accordion.html) header color ([#447](https://github.com/panel-extensions/panel-material-ui/pull/447))
- Revert "Ensure material-variables CSS does not override font and color" ([#419](https://github.com/panel-extensions/panel-material-ui/pull/419)) ([#445](https://github.com/panel-extensions/panel-material-ui/pull/445))
- Ensure components in header adapt to header color ([#438](https://github.com/panel-extensions/panel-material-ui/pull/438))
- Ensure [`Select`](https://panel-material-ui.holoviz.org/reference/widgets/Select.html) outlined variant is notched when updating value ([#434](https://github.com/panel-extensions/panel-material-ui/pull/434))

### 📚 Documentation

- Align documentation of color variants ([#450](https://github.com/panel-extensions/panel-material-ui/pull/450))

### 🧪 Infrastructure & Developer Experience

- Register CDN and dist directory with panel ([#463](https://github.com/panel-extensions/panel-material-ui/pull/463))

### 🗂️ Other

- Replace pyodide loader ([#466](https://github.com/panel-extensions/panel-material-ui/pull/466))
- Update `mui.py` for page.meta changes ([#441](https://github.com/panel-extensions/panel-material-ui/pull/441))
- Trigger send event if sending empty message with uploaded files ([#460](https://github.com/panel-extensions/panel-material-ui/pull/460))
- Wait to send [`ChatAreaInput`](https://panel-material-ui.holoviz.org/reference/chat/ChatAreaInput.html) message until files are uploaded ([#457](https://github.com/panel-extensions/panel-material-ui/pull/457))
- Portal tooltips into [`Page`](https://panel-material-ui.holoviz.org/reference/page/Page.html) root ([#439](https://github.com/panel-extensions/panel-material-ui/pull/439))
- Hide selected options in [`MultiChoice`](https://panel-material-ui.holoviz.org/reference/widgets/MultiChoice.html) option list ([#432](https://github.com/panel-extensions/panel-material-ui/pull/432))

## Version 0.4.0

This release includes enhancements, bug fixes, documentation updates, and additional changes.

### ✨ Enhancements

- Add missing notebooks ([#368](https://github.com/panel-extensions/panel-material-ui/pull/368))
- Add [`MenuToggle`](https://panel-material-ui.holoviz.org/reference/menus/MenuToggle.html) ([#406](https://github.com/panel-extensions/panel-material-ui/pull/406))
- Align [`IconButton`](https://panel-material-ui.holoviz.org/reference/widgets/IconButton.html) and [`ToggleIcon`](https://panel-material-ui.holoviz.org/reference/widgets/ToggleIcon.html) sizing ([#411](https://github.com/panel-extensions/panel-material-ui/pull/411))
- Allow rendering components into [`Accordion`](https://panel-material-ui.holoviz.org/reference/layouts/Accordion.html) and [`Tabs`](https://panel-material-ui.holoviz.org/reference/layouts/Tabs.html) headers ([#409](https://github.com/panel-extensions/panel-material-ui/pull/409))
- Add input params ([#401](https://github.com/panel-extensions/panel-material-ui/pull/401))
- Make adjustments to font-size after changing defaults ([#404](https://github.com/panel-extensions/panel-material-ui/pull/404))
- Optimize font CSS lookups ([#399](https://github.com/panel-extensions/panel-material-ui/pull/399))
- Add [`SplitButton`](https://panel-material-ui.holoviz.org/reference/menus/SplitButton.html) widget ([#284](https://github.com/panel-extensions/panel-material-ui/pull/284))
- Reduce default Typography header size ([#394](https://github.com/panel-extensions/panel-material-ui/pull/394))
- Allow setting open on [`MenuList`](https://panel-material-ui.holoviz.org/reference/menus/MenuList.html) items ([#395](https://github.com/panel-extensions/panel-material-ui/pull/395))
- Consistently support Widget.description tooltips ([#393](https://github.com/panel-extensions/panel-material-ui/pull/393))

### 🐛 Bug Fixes

- Ensure material-variables CSS does not override font and color ([#419](https://github.com/panel-extensions/panel-material-ui/pull/419))
- fix link ([#415](https://github.com/panel-extensions/panel-material-ui/pull/415))
- Handle sync of MuiNotification model ([#412](https://github.com/panel-extensions/panel-material-ui/pull/412))
- Fix handling of decimal values in NumberInput validation ([#413](https://github.com/panel-extensions/panel-material-ui/pull/413))
- Ensure classic panel components are styled correctly ([#408](https://github.com/panel-extensions/panel-material-ui/pull/408))
- Fix regression adding items to [`MenuList`](https://panel-material-ui.holoviz.org/reference/menus/MenuList.html) ([#396](https://github.com/panel-extensions/panel-material-ui/pull/396))

### 📚 Documentation

- Review [`SplitButton`](https://panel-material-ui.holoviz.org/reference/menus/SplitButton.html) Reference Guide ([#398](https://github.com/panel-extensions/panel-material-ui/pull/398))

### 🗂️ Other

- Change [`ChatMessage`](https://panel-material-ui.holoviz.org/reference/chat/ChatMessage.html) placeholder loading animation ([#417](https://github.com/panel-extensions/panel-material-ui/pull/417))
- Switch to outlined info icon for description ([#414](https://github.com/panel-extensions/panel-material-ui/pull/414))
- More alignment of component title sizes ([#410](https://github.com/panel-extensions/panel-material-ui/pull/410))
- Only jslink on Widget instances, not WidgetBase ([#390](https://github.com/panel-extensions/panel-material-ui/pull/390))

## Version 0.3.3

This release includes enhancements and bug fixes.

### ✨ Enhancements

- Allow switching [`Page`](https://panel-material-ui.holoviz.org/reference/page/Page.html).logo based on theme ([#388](https://github.com/panel-extensions/panel-material-ui/pull/388))

### 🐛 Bug Fixes

- Ensure [`FileDownload`](https://panel-material-ui.holoviz.org/reference/widgets/FileDownload.html) filename can be set inside callback ([#386](https://github.com/panel-extensions/panel-material-ui/pull/386))
- Ensure [`Select`](https://panel-material-ui.holoviz.org/reference/widgets/Select.html) menu in notebook is scrollable ([#385](https://github.com/panel-extensions/panel-material-ui/pull/385))

## Version 0.3.2

This release includes bug fixes and documentation updates.

### 🐛 Bug Fixes

- Ensure icon_size is not dropped ([#384](https://github.com/panel-extensions/panel-material-ui/pull/384))
- Ensure [`Card`](https://panel-material-ui.holoviz.org/reference/layouts/Card.html) and [`ChatStep`](https://panel-material-ui.holoviz.org/reference/chat/ChatStep.html) titles wrap ([#383](https://github.com/panel-extensions/panel-material-ui/pull/383))

### 📚 Documentation

- Update [`Backdrop`](https://panel-material-ui.holoviz.org/reference/layouts/Backdrop.html).ipynb text ([#381](https://github.com/panel-extensions/panel-material-ui/pull/381))

## Version 0.3.1

This release includes bug fixes, documentation updates, developer/infrastructure improvements, and additional changes.

### 🐛 Bug Fixes

- Fix bug when clearing [`Tabs`](https://panel-material-ui.holoviz.org/reference/layouts/Tabs.html) ([#374](https://github.com/panel-extensions/panel-material-ui/pull/374))
- Fix textual issue in icons.md ([#369](https://github.com/panel-extensions/panel-material-ui/pull/369))

### 📚 Documentation

- Add link in components.md doc ([#370](https://github.com/panel-extensions/panel-material-ui/pull/370))
- Add missing doc attributes ([#365](https://github.com/panel-extensions/panel-material-ui/pull/365))

### 🧪 Infrastructure & Developer Experience

- Add support for toggle actions on [`MenuList`](https://panel-material-ui.holoviz.org/reference/menus/MenuList.html) ([#376](https://github.com/panel-extensions/panel-material-ui/pull/376))

### 🗂️ Other

- Hide empty [`Tabs`](https://panel-material-ui.holoviz.org/reference/layouts/Tabs.html) ([#377](https://github.com/panel-extensions/panel-material-ui/pull/377))
- Wrap EditableSlider label ([#373](https://github.com/panel-extensions/panel-material-ui/pull/373))

## Version 0.3.0

This release includes enhancements, bug fixes, documentation updates, developer/infrastructure improvements, and additional changes.

### ✨ Enhancements

- Minor 0.3 improvements ([#364](https://github.com/panel-extensions/panel-material-ui/pull/364))
- Implement file upload on [`ChatAreaInput`](https://panel-material-ui.holoviz.org/reference/chat/ChatAreaInput.html) ([#360](https://github.com/panel-extensions/panel-material-ui/pull/360))
- Add [`CrossSelector`](https://panel-material-ui.holoviz.org/reference/widgets/CrossSelector.html) widget ([#355](https://github.com/panel-extensions/panel-material-ui/pull/355))
- Improve rendering [`Select`](https://panel-material-ui.holoviz.org/reference/widgets/Select.html) and [`MenuButton`](https://panel-material-ui.holoviz.org/reference/menus/MenuButton.html) in notebooks ([#340](https://github.com/panel-extensions/panel-material-ui/pull/340))
- Add pmui Plotly support ([#341](https://github.com/panel-extensions/panel-material-ui/pull/341))
- add typography color ([#352](https://github.com/panel-extensions/panel-material-ui/pull/352))
- Rename Progress and LoadingSpinner ([#338](https://github.com/panel-extensions/panel-material-ui/pull/338))
- Rename List to [`MenuList`](https://panel-material-ui.holoviz.org/reference/menus/MenuList.html) ([#336](https://github.com/panel-extensions/panel-material-ui/pull/336))
- Improve handling of [`Page`](https://panel-material-ui.holoviz.org/reference/page/Page.html).meta ([#332](https://github.com/panel-extensions/panel-material-ui/pull/332))
- Align [`TextInput`](https://panel-material-ui.holoviz.org/reference/widgets/TextInput.html), [`PasswordInput`](https://panel-material-ui.holoviz.org/reference/widgets/PasswordInput.html) and [`AutocompleteInput`](https://panel-material-ui.holoviz.org/reference/widgets/AutocompleteInput.html) ([#322](https://github.com/panel-extensions/panel-material-ui/pull/322))
- Align [`AutocompleteInput`](https://panel-material-ui.holoviz.org/reference/widgets/AutocompleteInput.html)-[`DatePicker`](https://panel-material-ui.holoviz.org/reference/widgets/DatePicker.html) with guiding principles ([#309](https://github.com/panel-extensions/panel-material-ui/pull/309))

### 🐛 Bug Fixes

- Ensure [`MenuList`](https://panel-material-ui.holoviz.org/reference/menus/MenuList.html).active is stable ([#361](https://github.com/panel-extensions/panel-material-ui/pull/361))
- fix [`Card`](https://panel-material-ui.holoviz.org/reference/layouts/Card.html) collapsed ([#359](https://github.com/panel-extensions/panel-material-ui/pull/359))
- Fix updates to [`Typography`](https://panel-material-ui.holoviz.org/reference/panes/Typography.html) pane ([#353](https://github.com/panel-extensions/panel-material-ui/pull/353))
- Fix [`Page`](https://panel-material-ui.holoviz.org/reference/page/Page.html) header_color ([#329](https://github.com/panel-extensions/panel-material-ui/pull/329))

### 📚 Documentation

- Add pane reference guides ([#358](https://github.com/panel-extensions/panel-material-ui/pull/358))
- Documentation Review for 0.3.0 release ([#357](https://github.com/panel-extensions/panel-material-ui/pull/357))
- Cleanup of Menu reference docs ([#356](https://github.com/panel-extensions/panel-material-ui/pull/356))
- Add pane reference guides ([#354](https://github.com/panel-extensions/panel-material-ui/pull/354))
- Review [`Container`](https://panel-material-ui.holoviz.org/reference/layouts/Container.html) reference ([#337](https://github.com/panel-extensions/panel-material-ui/pull/337))
- Update [`NestedSelect`](https://panel-material-ui.holoviz.org/reference/widgets/NestedSelect.html) doc to indicate examples only work after Notebook execution ([#323](https://github.com/panel-extensions/panel-material-ui/pull/323))
- Branding ([#328](https://github.com/panel-extensions/panel-material-ui/pull/328))
- Review [`FileDownload`](https://panel-material-ui.holoviz.org/reference/widgets/FileDownload.html) and [`Fab`](https://panel-material-ui.holoviz.org/reference/widgets/Fab.html) widget ([#334](https://github.com/panel-extensions/panel-material-ui/pull/334))
- Align slider reference docs ([#335](https://github.com/panel-extensions/panel-material-ui/pull/335))
- Review [`TimePicker`](https://panel-material-ui.holoviz.org/reference/widgets/TimePicker.html) ([#333](https://github.com/panel-extensions/panel-material-ui/pull/333))
- Implement [`Dialog`](https://panel-material-ui.holoviz.org/reference/layouts/Dialog.html).show_close_button and update docs ([#331](https://github.com/panel-extensions/panel-material-ui/pull/331))
- Review [`Switch`](https://panel-material-ui.holoviz.org/reference/widgets/Switch.html), [`Toggle`](https://panel-material-ui.holoviz.org/reference/widgets/Toggle.html), [`ToggleIcon`](https://panel-material-ui.holoviz.org/reference/widgets/ToggleIcon.html) and [`Checkbox`](https://panel-material-ui.holoviz.org/reference/widgets/Checkbox.html) ([#326](https://github.com/panel-extensions/panel-material-ui/pull/326))
- Review Indicators ([#316](https://github.com/panel-extensions/panel-material-ui/pull/316))
- Update TextInput.ipynb to removed the word 'obfuscated' ([#319](https://github.com/panel-extensions/panel-material-ui/pull/319))
- Update Button.ipynb to change section name and minor textual change ([#313](https://github.com/panel-extensions/panel-material-ui/pull/313))
- Update Switch.ipynb to mention it is interchangeable not only with Toggle, but also with Checkbox ([#315](https://github.com/panel-extensions/panel-material-ui/pull/315))

### 🧪 Infrastructure & Developer Experience

- expose compile-dev ([#363](https://github.com/panel-extensions/panel-material-ui/pull/363))

### 🗂️ Other

- Enhance [`ChatAreaInput`](https://panel-material-ui.holoviz.org/reference/chat/ChatAreaInput.html) ([#362](https://github.com/panel-extensions/panel-material-ui/pull/362))
- api tab names ([#311](https://github.com/panel-extensions/panel-material-ui/pull/311))

## Version 0.2.0

This release includes enhancements, bug fixes, documentation updates, and developer/infrastructure improvements.

### ✨ Enhancements

- Support href and target on [`MenuButton`](https://panel-material-ui.holoviz.org/reference/menus/MenuButton.html) ([#302](https://github.com/panel-extensions/panel-material-ui/pull/302))
- Implement EditableRangeSliders ([#299](https://github.com/panel-extensions/panel-material-ui/pull/299))

### 🐛 Bug Fixes

- Correctly resolve themes and set default primary color ([#301](https://github.com/panel-extensions/panel-material-ui/pull/301))
- Fix conda install instructions ([#300](https://github.com/panel-extensions/panel-material-ui/pull/300))
- Fix [`FileInput`](https://panel-material-ui.holoviz.org/reference/widgets/FileInput.html) not working ([#287](https://github.com/panel-extensions/panel-material-ui/pull/287))

### 📚 Documentation

- Consistently use Mui API in reference guide ([#305](https://github.com/panel-extensions/panel-material-ui/pull/305))
- Add [`ThemeToggle`](https://panel-material-ui.holoviz.org/reference/page/ThemeToggle.html) reference page ([#304](https://github.com/panel-extensions/panel-material-ui/pull/304))
- Reference doc alignment ([#303](https://github.com/panel-extensions/panel-material-ui/pull/303))
- Review [`CheckBoxGroup`](https://panel-material-ui.holoviz.org/reference/widgets/CheckBoxGroup.html) ([#297](https://github.com/panel-extensions/panel-material-ui/pull/297))
- Review follow up ([#296](https://github.com/panel-extensions/panel-material-ui/pull/296))
- Review [`Checkbox`](https://panel-material-ui.holoviz.org/reference/widgets/Checkbox.html) ([#293](https://github.com/panel-extensions/panel-material-ui/pull/293))
- Review [`AutocompleteInput`](https://panel-material-ui.holoviz.org/reference/widgets/AutocompleteInput.html) ([#291](https://github.com/panel-extensions/panel-material-ui/pull/291))

### 🧪 Infrastructure & Developer Experience

- Reorganize and add Menu tests ([#295](https://github.com/panel-extensions/panel-material-ui/pull/295))
- Reorganize and add tests ([#294](https://github.com/panel-extensions/panel-material-ui/pull/294))
- Add support for List inline actions ([#292](https://github.com/panel-extensions/panel-material-ui/pull/292))

## Version 0.1.4

This release includes enhancements, bug fixes, documentation updates, and additional changes.

### ✨ Enhancements

- Allow setting [`Select`](https://panel-material-ui.holoviz.org/reference/widgets/Select.html) size variant ([#286](https://github.com/panel-extensions/panel-material-ui/pull/286))

### 🐛 Bug Fixes

- Fix [`FileInput`](https://panel-material-ui.holoviz.org/reference/widgets/FileInput.html) rendering of progress ([#279](https://github.com/panel-extensions/panel-material-ui/pull/279))

### 📚 Documentation

- [`FileInput`](https://panel-material-ui.holoviz.org/reference/widgets/FileInput.html) Guide Review ([#278](https://github.com/panel-extensions/panel-material-ui/pull/278))

### 🗂️ Other

- Embed iframe content using srcdoc attribute for compatibility ([#285](https://github.com/panel-extensions/panel-material-ui/pull/285))

## Version 0.1.3

This release includes additional changes.

### 🗂️ Other

- Correctly determine sizing_mode on [`Page`](https://panel-material-ui.holoviz.org/reference/page/Page.html) ([#276](https://github.com/panel-extensions/panel-material-ui/pull/276))

## Version 0.1.2

This release includes documentation updates.

### 📚 Documentation

- Adjust header of demo example ([#275](https://github.com/panel-extensions/panel-material-ui/pull/275))

## Version 0.1.1

This release includes additional changes.

### 🗂️ Other

- slider color primary ([#273](https://github.com/panel-extensions/panel-material-ui/pull/273))

## Version 0.1.0

This release includes enhancements, bug fixes, documentation updates, developer/infrastructure improvements, and additional changes.

### ✨ Enhancements

- Add [`Page`](https://panel-material-ui.holoviz.org/reference/page/Page.html).site_url option ([#268](https://github.com/panel-extensions/panel-material-ui/pull/268))
- [`Card`](https://panel-material-ui.holoviz.org/reference/layouts/Card.html) padding tweaks ([#265](https://github.com/panel-extensions/panel-material-ui/pull/265))
- Align [`IconButton`](https://panel-material-ui.holoviz.org/reference/widgets/IconButton.html) and [`ToggleIcon`](https://panel-material-ui.holoviz.org/reference/widgets/ToggleIcon.html) sizing ([#264](https://github.com/panel-extensions/panel-material-ui/pull/264))
- Add [`Dialog`](https://panel-material-ui.holoviz.org/reference/layouts/Dialog.html).close_on_click ([#263](https://github.com/panel-extensions/panel-material-ui/pull/263))
- Allow HTML in [`Card`](https://panel-material-ui.holoviz.org/reference/layouts/Card.html), [`Accordion`](https://panel-material-ui.holoviz.org/reference/layouts/Accordion.html) and [`Tabs`](https://panel-material-ui.holoviz.org/reference/layouts/Tabs.html) titles ([#259](https://github.com/panel-extensions/panel-material-ui/pull/259))
- Add [`FlexBox`](https://panel-material-ui.holoviz.org/reference/layouts/FlexBox.html) layout ([#257](https://github.com/panel-extensions/panel-material-ui/pull/257))
- Allow providing different logos per breakpoint ([#255](https://github.com/panel-extensions/panel-material-ui/pull/255))
- Rename to [`IconButton`](https://panel-material-ui.holoviz.org/reference/widgets/IconButton.html) (and keep ButtonIcon alias) ([#239](https://github.com/panel-extensions/panel-material-ui/pull/239))
- Various smaller tweaks ([#254](https://github.com/panel-extensions/panel-material-ui/pull/254))
- Allow [`Page`](https://panel-material-ui.holoviz.org/reference/page/Page.html) to render local icons and logos ([#236](https://github.com/panel-extensions/panel-material-ui/pull/236))
- Add busy indicator to [`Page`](https://panel-material-ui.holoviz.org/reference/page/Page.html) ([#235](https://github.com/panel-extensions/panel-material-ui/pull/235))
- Add [`BreakpointSwitcher`](https://panel-material-ui.holoviz.org/reference/page/BreakpointSwitcher.html) ([#214](https://github.com/panel-extensions/panel-material-ui/pull/214))
- Align import abbreviation on pmui ([#203](https://github.com/panel-extensions/panel-material-ui/pull/203))
- Enable deep theme inheritance ([#197](https://github.com/panel-extensions/panel-material-ui/pull/197))
- Add flex layouts and handling and improve managed theme ([#196](https://github.com/panel-extensions/panel-material-ui/pull/196))
- Refactor theme inheritance and add standalone [`ThemeToggle`](https://panel-material-ui.holoviz.org/reference/page/ThemeToggle.html) ([#187](https://github.com/panel-extensions/panel-material-ui/pull/187))
- Add [`Drawer`](https://panel-material-ui.holoviz.org/reference/layouts/Drawer.html) layout ([#184](https://github.com/panel-extensions/panel-material-ui/pull/184))
- Tweaks and fixes ([#178](https://github.com/panel-extensions/panel-material-ui/pull/178))
- Various cleanup ([#173](https://github.com/panel-extensions/panel-material-ui/pull/173))
- Improve handling of theme resources ([#163](https://github.com/panel-extensions/panel-material-ui/pull/163))
- Clean up and improve Indicators ([#162](https://github.com/panel-extensions/panel-material-ui/pull/162))
- Add [`Fab`](https://panel-material-ui.holoviz.org/reference/widgets/Fab.html) button ([#161](https://github.com/panel-extensions/panel-material-ui/pull/161))
- Allow providing href to [`Button`](https://panel-material-ui.holoviz.org/reference/widgets/Button.html) ([#160](https://github.com/panel-extensions/panel-material-ui/pull/160))
- Clean up widgets and consistently define default palette ([#137](https://github.com/panel-extensions/panel-material-ui/pull/137))
- Align widget APIs ([#135](https://github.com/panel-extensions/panel-material-ui/pull/135))
- Improve ButtonIcon icon handling ([#130](https://github.com/panel-extensions/panel-material-ui/pull/130))
- Add customization guides ([#129](https://github.com/panel-extensions/panel-material-ui/pull/129))
- More fixes and cleanup of [`Select`](https://panel-material-ui.holoviz.org/reference/widgets/Select.html) widget(s) ([#128](https://github.com/panel-extensions/panel-material-ui/pull/128))
- New widgets : SelectPicker and SelectSearch ([#107](https://github.com/panel-extensions/panel-material-ui/pull/107))
- Add theme inheritance ([#124](https://github.com/panel-extensions/panel-material-ui/pull/124))
- Implement MaterialComponent.loading using native loading spinner ([#122](https://github.com/panel-extensions/panel-material-ui/pull/122))
- Improve Menu API and functionality ([#117](https://github.com/panel-extensions/panel-material-ui/pull/117))
- Implement [`Page`](https://panel-material-ui.holoviz.org/reference/page/Page.html).meta to allow setting meta tags in template ([#114](https://github.com/panel-extensions/panel-material-ui/pull/114))
- Add Param patches ([#111](https://github.com/panel-extensions/panel-material-ui/pull/111))
- Add contextbar to [`Page`](https://panel-material-ui.holoviz.org/reference/page/Page.html) ([#105](https://github.com/panel-extensions/panel-material-ui/pull/105))
- Unify theme handling ([#103](https://github.com/panel-extensions/panel-material-ui/pull/103))
- Add [`FileDownload`](https://panel-material-ui.holoviz.org/reference/widgets/FileDownload.html) widget ([#102](https://github.com/panel-extensions/panel-material-ui/pull/102))
- Minor cleanup of [`Select`](https://panel-material-ui.holoviz.org/reference/widgets/Select.html) widgets ([#99](https://github.com/panel-extensions/panel-material-ui/pull/99))
- Implement Chat Components ([#100](https://github.com/panel-extensions/panel-material-ui/pull/100))
- Add a website ([#101](https://github.com/panel-extensions/panel-material-ui/pull/101))
- Implement [`Notifications`](https://panel-material-ui.holoviz.org/reference/global/Notifications.html) ([#94](https://github.com/panel-extensions/panel-material-ui/pull/94))
- Add [`ColorPicker`](https://panel-material-ui.holoviz.org/reference/widgets/ColorPicker.html) ([#92](https://github.com/panel-extensions/panel-material-ui/pull/92))
- Input widgets - implement missing features, bug fixes ([#82](https://github.com/panel-extensions/panel-material-ui/pull/82))
- Add global control over theme ([#83](https://github.com/panel-extensions/panel-material-ui/pull/83))
- Add Menu components ([#77](https://github.com/panel-extensions/panel-material-ui/pull/77))
- Improve [`Select`](https://panel-material-ui.holoviz.org/reference/widgets/Select.html) and Slider components ([#71](https://github.com/panel-extensions/panel-material-ui/pull/71))
- Allow setting [`IntSlider`](https://panel-material-ui.holoviz.org/reference/widgets/IntSlider.html).step ([#70](https://github.com/panel-extensions/panel-material-ui/pull/70))
- Unify [`DatePicker`](https://panel-material-ui.holoviz.org/reference/widgets/DatePicker.html) implementations ([#69](https://github.com/panel-extensions/panel-material-ui/pull/69))
- Update docstrings - add references ([#63](https://github.com/panel-extensions/panel-material-ui/pull/63))
- Implement bundling and add more components ([#50](https://github.com/panel-extensions/panel-material-ui/pull/50))

### 🐛 Bug Fixes

- Ensure flex styling is reapplied when update_layout is called ([#270](https://github.com/panel-extensions/panel-material-ui/pull/270))
- Ensure template is correctly resolved ([#269](https://github.com/panel-extensions/panel-material-ui/pull/269))
- Ensure components in [`Page`](https://panel-material-ui.holoviz.org/reference/page/Page.html) follow flex sizing ([#250](https://github.com/panel-extensions/panel-material-ui/pull/250))
- Fix embedding of ico files on favicon ([#249](https://github.com/panel-extensions/panel-material-ui/pull/249))
- Ensure theme class is correctly replaced on toggle ([#244](https://github.com/panel-extensions/panel-material-ui/pull/244))
- Ensure [`Page`](https://panel-material-ui.holoviz.org/reference/page/Page.html) manages the theme ([#243](https://github.com/panel-extensions/panel-material-ui/pull/243))
- Ensure temporary [`Drawer`](https://panel-material-ui.holoviz.org/reference/layouts/Drawer.html) does not take up space ([#242](https://github.com/panel-extensions/panel-material-ui/pull/242))
- Ensure [`Select`](https://panel-material-ui.holoviz.org/reference/widgets/Select.html) menu is correctly positioned in notebook ([#241](https://github.com/panel-extensions/panel-material-ui/pull/241))
- Ensure theme_config can toggle between dark and light themes ([#229](https://github.com/panel-extensions/panel-material-ui/pull/229))
- Resolve reported documentation issues ([#210](https://github.com/panel-extensions/panel-material-ui/pull/210))
- Fix rendering of [`ChatMessage`](https://panel-material-ui.holoviz.org/reference/chat/ChatMessage.html) avatar ([#182](https://github.com/panel-extensions/panel-material-ui/pull/182))
- Align theming and ensure variables are set ([#179](https://github.com/panel-extensions/panel-material-ui/pull/179))
- Ensure no race conditions and multiple rerenders on theme changes ([#172](https://github.com/panel-extensions/panel-material-ui/pull/172))
- Ensure ButtonIcon handles clicks ([#159](https://github.com/panel-extensions/panel-material-ui/pull/159))
- Consistently handle Widget labels and width ([#158](https://github.com/panel-extensions/panel-material-ui/pull/158))
- Fix SvgIcons ([#112](https://github.com/panel-extensions/panel-material-ui/pull/112))
- build: Fix small typo ([#113](https://github.com/panel-extensions/panel-material-ui/pull/113))
- Fix [`Checkbox`](https://panel-material-ui.holoviz.org/reference/widgets/Checkbox.html) alignment and width ([#98](https://github.com/panel-extensions/panel-material-ui/pull/98))
- Fix and improve [`FileInput`](https://panel-material-ui.holoviz.org/reference/widgets/FileInput.html) ([#97](https://github.com/panel-extensions/panel-material-ui/pull/97))
- Fix theming if no theme_config provided ([#93](https://github.com/panel-extensions/panel-material-ui/pull/93))
- fix panel pin ([#91](https://github.com/panel-extensions/panel-material-ui/pull/91))
- Fix and improve layout components ([#84](https://github.com/panel-extensions/panel-material-ui/pull/84))
- Fix datetime picker ([#76](https://github.com/panel-extensions/panel-material-ui/pull/76))
- Fix text input ([#74](https://github.com/panel-extensions/panel-material-ui/pull/74))
- Fix time picker ([#75](https://github.com/panel-extensions/panel-material-ui/pull/75))
- Fix versioning ([#73](https://github.com/panel-extensions/panel-material-ui/pull/73))
- fix some dev guide issues ([#68](https://github.com/panel-extensions/panel-material-ui/pull/68))
- Fix versioning and CDN loading code ([#65](https://github.com/panel-extensions/panel-material-ui/pull/65))

### 📚 Documentation

- Use last defined document ([#256](https://github.com/panel-extensions/panel-material-ui/pull/256))
- Branded reference app ([#228](https://github.com/panel-extensions/panel-material-ui/pull/228))
- [`DiscreteSlider`](https://panel-material-ui.holoviz.org/reference/widgets/DiscreteSlider.html) Follow Up Review ([#247](https://github.com/panel-extensions/panel-material-ui/pull/247))
- [`Button`](https://panel-material-ui.holoviz.org/reference/widgets/Button.html) Follow Up Review ([#245](https://github.com/panel-extensions/panel-material-ui/pull/245))
- [`Select`](https://panel-material-ui.holoviz.org/reference/widgets/Select.html) Review Feedback ([#234](https://github.com/panel-extensions/panel-material-ui/pull/234))
- [`DiscreteSlider`](https://panel-material-ui.holoviz.org/reference/widgets/DiscreteSlider.html) Review ([#237](https://github.com/panel-extensions/panel-material-ui/pull/237))
- button docs ([#176](https://github.com/panel-extensions/panel-material-ui/pull/176))
- Fixes from non-reference docs review ([#216](https://github.com/panel-extensions/panel-material-ui/pull/216))
- Docstring reference improvements ([#219](https://github.com/panel-extensions/panel-material-ui/pull/219))
- add showcase ([#209](https://github.com/panel-extensions/panel-material-ui/pull/209))
- Add example to homepage ([#207](https://github.com/panel-extensions/panel-material-ui/pull/207))
- Document icon usage ([#204](https://github.com/panel-extensions/panel-material-ui/pull/204))
- Theming Refactor - HoloViews Example ([#191](https://github.com/panel-extensions/panel-material-ui/pull/191))
- Improve and document [`Page`](https://panel-material-ui.holoviz.org/reference/page/Page.html) ([#185](https://github.com/panel-extensions/panel-material-ui/pull/185))
- Improve and document [`Notifications`](https://panel-material-ui.holoviz.org/reference/global/Notifications.html) ([#181](https://github.com/panel-extensions/panel-material-ui/pull/181))
- Clean up chat and add docs ([#180](https://github.com/panel-extensions/panel-material-ui/pull/180))
- Clean up and document Menus ([#169](https://github.com/panel-extensions/panel-material-ui/pull/169))
- review feedback ([#134](https://github.com/panel-extensions/panel-material-ui/pull/134))
- Improve CDN setup in pyodide and docs ([#127](https://github.com/panel-extensions/panel-material-ui/pull/127))
- Move examples/reference/layout to examples/reference/layouts ([#126](https://github.com/panel-extensions/panel-material-ui/pull/126))
- Review and document layouts ([#125](https://github.com/panel-extensions/panel-material-ui/pull/125))
- Cleanup and review of all widgets ([#108](https://github.com/panel-extensions/panel-material-ui/pull/108))

### 🧪 Infrastructure & Developer Experience

- Bump prefix-dev/setup-pixi from 0.8.4 to 0.8.8 in the gh-actions group ([#220](https://github.com/panel-extensions/panel-material-ui/pull/220))
- Bump panel and bokeh versions ([#271](https://github.com/panel-extensions/panel-material-ui/pull/271))
- Add more menu tests ([#199](https://github.com/panel-extensions/panel-material-ui/pull/199))
- Allow creating custom MaterialComponents using bundle shims ([#177](https://github.com/panel-extensions/panel-material-ui/pull/177))
- Bump prefix-dev/setup-pixi from 0.8.3 to 0.8.4 in the gh-actions group ([#115](https://github.com/panel-extensions/panel-material-ui/pull/115))
- Add Page.config to add resources ([#116](https://github.com/panel-extensions/panel-material-ui/pull/116))
- Bump the gh-actions group with 3 updates ([#79](https://github.com/panel-extensions/panel-material-ui/pull/79))
- Simplify pixi installation ([#66](https://github.com/panel-extensions/panel-material-ui/pull/66))
- Align CI configuration ([#64](https://github.com/panel-extensions/panel-material-ui/pull/64))
- Bump pypa/gh-action-pypi-publish in the gh-actions group ([#52](https://github.com/panel-extensions/panel-material-ui/pull/52))
- Remove tests.util module ([#49](https://github.com/panel-extensions/panel-material-ui/pull/49))

### 🗂️ Other

- Standardize on primary color in theme ([#267](https://github.com/panel-extensions/panel-material-ui/pull/267))
- Assorted fixes ([#262](https://github.com/panel-extensions/panel-material-ui/pull/262))
- Make [`Page`](https://panel-material-ui.holoviz.org/reference/page/Page.html).template configurable ([#261](https://github.com/panel-extensions/panel-material-ui/pull/261))
- Treat [`Page`](https://panel-material-ui.holoviz.org/reference/page/Page.html).main as flex container ([#260](https://github.com/panel-extensions/panel-material-ui/pull/260))
- Reimplement editable sliders in React ([#258](https://github.com/panel-extensions/panel-material-ui/pull/258))
- Make theming robust to failed view lookups ([#251](https://github.com/panel-extensions/panel-material-ui/pull/251))
- Minor fixes for [`DiscreteSlider`](https://panel-material-ui.holoviz.org/reference/widgets/DiscreteSlider.html) ([#240](https://github.com/panel-extensions/panel-material-ui/pull/240))
- Remove dotted border from bokeh plots ([#238](https://github.com/panel-extensions/panel-material-ui/pull/238))
- Toggle dark theme from query parameter ([#211](https://github.com/panel-extensions/panel-material-ui/pull/211))
- Automatically jslink widget references ([#206](https://github.com/panel-extensions/panel-material-ui/pull/206))
- Define exports of slider module ([#205](https://github.com/panel-extensions/panel-material-ui/pull/205))
- Font handling ([#202](https://github.com/panel-extensions/panel-material-ui/pull/202))
- Style tooltips ([#201](https://github.com/panel-extensions/panel-material-ui/pull/201))
- Automatically set bokeh theme client side ([#200](https://github.com/panel-extensions/panel-material-ui/pull/200))
- More layout fixes ([#198](https://github.com/panel-extensions/panel-material-ui/pull/198))
- Do no export all contents of notification module ([#186](https://github.com/panel-extensions/panel-material-ui/pull/186))
- [`Page`](https://panel-material-ui.holoviz.org/reference/page/Page.html) theming fixes ([#183](https://github.com/panel-extensions/panel-material-ui/pull/183))
- Attempt to make test_notifications_destroy passed on Windows ([#157](https://github.com/panel-extensions/panel-material-ui/pull/157))
- Remove DateRangePicker and DatetimeRangePicker ([#136](https://github.com/panel-extensions/panel-material-ui/pull/136))
- Use image to render SVG icons ([#123](https://github.com/panel-extensions/panel-material-ui/pull/123))
- A range of small fixes ([#121](https://github.com/panel-extensions/panel-material-ui/pull/121))
- More SVG fixes ([#120](https://github.com/panel-extensions/panel-material-ui/pull/120))
- misc changes ([#119](https://github.com/panel-extensions/panel-material-ui/pull/119))
- Various fixes ([#106](https://github.com/panel-extensions/panel-material-ui/pull/106))
- Override [`ChatMessage`](https://panel-material-ui.holoviz.org/reference/chat/ChatMessage.html) background-color ([#104](https://github.com/panel-extensions/panel-material-ui/pull/104))
- Reimplement NumberInput widgets ([#95](https://github.com/panel-extensions/panel-material-ui/pull/95))
- TextArea sizing fixes and submit on shift+enter ([#96](https://github.com/panel-extensions/panel-material-ui/pull/96))
- Various minor widget fixes ([#85](https://github.com/panel-extensions/panel-material-ui/pull/85))
