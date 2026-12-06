# Write and Compile Your Own MaterialUIComponent

A package that builds on **panel-material-ui**, for example an app framework or a Panel extension, can ship its own Material UI components as subclasses of `MaterialUIComponent` and compile them ahead of time. The compiled bundle contains only the package's own code. React, Material UI and the other libraries listed below come from the bundle of **panel-material-ui** that the page has already loaded.

This matters for more than size. A second copy of React breaks hooks and context, and a second copy of Material UI has its own theme. A component that shares the bundle reads the page's theme with `useTheme`, follows the theme toggle and inherits `theme_config` like the built-in components do.

See [Build Custom Components](build_custom_components) for how to write a `MaterialUIComponent`. This guide covers compiling it.

## The component

```python
import pathlib

import param

from panel_material_ui import MaterialUIComponent


class ThemedCard(MaterialUIComponent):

    label = param.String(default="Click me")

    clicks = param.Integer(default=0)

    _esm_base = "ThemedCard.jsx"
    _bundle = pathlib.Path(__file__).parent / "dist" / "ThemedCard.bundle.js"
```

```jsx
import {useState} from "react"
import {Button, Chip, Stack} from "@mui/material"
import {useTheme} from "@mui/material/styles"
import AddIcon from "@mui/icons-material/Add"
import {DatePicker} from "@mui/x-date-pickers/DatePicker"
import {LocalizationProvider} from "@mui/x-date-pickers/LocalizationProvider"
import {AdapterDayjs} from "@mui/x-date-pickers/AdapterDayjs"
import dayjs from "dayjs"

export function render({model}) {
  const [label] = model.useState("label")
  const [clicks, setClicks] = model.useState("clicks")
  const [local, setLocal] = useState(0)
  const theme = useTheme()

  return (
    <Stack direction="row" spacing={2} alignItems="center">
      <Button variant="contained" startIcon={<AddIcon/>} onClick={() => { setClicks(clicks + 1); setLocal(local + 1) }}>
        {label}
      </Button>
      <Chip color="primary" label={`mode: ${theme.palette.mode}`}/>
      <LocalizationProvider dateAdapter={AdapterDayjs}>
        <DatePicker label="Day" defaultValue={dayjs()}/>
      </LocalizationProvider>
    </Stack>
  )
}
```

Import the shared libraries by their usual names, as shown above. Deep imports such as `@mui/material/Button`, `@mui/icons-material/Add` or `@mui/x-date-pickers/DatePicker` are rewritten to imports from the shared module, so a default import may use any local name (`import AddIcon from "@mui/icons-material/Add"`). Use `import X from "..."` or `import {X, Y as Z} from "..."`: namespace imports (`import * as Icons from "..."`), re-exports (`export {X} from "..."`) and side-effect imports of deep paths are not rewritten and fail to load. A deep import whose specifier you map in the `_importmap` yourself, or of a name the shared module does not share, is left alone, so it resolves through your import map.

## Compile it

```bash
panel compile my_package.components
```

Pass the module name rather than the path of the `.py` file. The bundle is written to `_bundle`, or to `<ClassName>.bundle.js` next to the module if `_bundle` is not set. The component above compiles to about 3 kB. Bundling its own React, Material UI and date pickers would make it about 500 kB.

Libraries you add to the `_importmap` yourself, for example from esm.sh, are installed and bundled as usual. Only the shared libraries are left out.

The component renders from its bundle once the file exists. With `--dev` (autoreload) it renders from its source, so edits show up without recompiling.

```{note}
`panel compile` leaves the shared libraries out of the bundle from Panel 1.11.3, which supports `_esm_externals`. With older versions, run esbuild yourself on the output of `ThemedCard._render_esm('compiling')`, passing `--external:<module>` for each entry of `ThemedCard._esm_externals` (`--external:<module>*` for entries ending in `/`).
```

## Shared libraries

These modules resolve to **panel-material-ui**'s bundle. They are a public API: a component compiled against one release keeps working with later releases, as long as it only imports what is listed here. Names are added in minor releases and only removed with a note in the release notes.

| Module | What is shared |
|---|---|
| `react`, `react/jsx-runtime`, `react-dom`, `react-dom/client`, `react-is` | Everything |
| `@emotion/react`, `@emotion/cache` | Everything |
| `@mui/material`, `@mui/material/<Component>` | Everything |
| `@mui/material/styles` | Everything |
| `dayjs` | Everything |
| `@mui/icons-material`, `@mui/icons-material/<Icon>` | The icons **panel-material-ui** uses itself, e.g. `Add`, `Close`, `Delete`, `ExpandMore`, `MoreVert` |
| `@mui/x-date-pickers` | `AdapterDayjs`, `DatePicker`, `DateTimePicker`, `LocalizationProvider`, `TimePicker` |
| `@mui/x-tree-view` | `RichTreeView`, `TreeItemCheckbox`, `TreeItemDragAndDropOverlay`, `TreeItemIcon`, `TreeItemIconContainer`, `TreeItemLabel`, `TreeItemProvider`, `useTreeItem`, `useTreeItemModel` |
| `@mui/utils` | `deepmerge` |
| `notistack` | `SnackbarProvider`, `useSnackbar` |
| `mui-color-input` | `MuiColorInput` |
| `react-day-picker` | `DayPicker` |

The full list, including every shared icon and name, is `shared_modules.json` in the installed package. Of the libraries **panel-material-ui** only uses in part, the bundle contains just those parts, so only they are shared. Importing a name that is not listed fails when the module loads. Load other icons with the `Icon` component and the Material Icons font, as shown in [Use Material UI Icons](using_mui_icons), or import them from esm.sh as described in [Build Custom Components](build_custom_components).

## Gotchas

- Always set `_bundle` on a `MaterialUIComponent` subclass, and compile it separately from components that bundle their own React, such as a plain `ReactComponent`. `panel compile` leaves the shared libraries out of the whole bundle, and Panel gives a component loaded from a bundle no import map, so a plain `ReactComponent` in the same bundle could not resolve `react`. Without `_bundle`, the component would look for the shared bundle of its module, `<module>.bundle.js`, which other components may use.
- Standalone HTML files saved with `.save()` inline the bundle of **panel-material-ui**, and an import map cannot point to an inlined module. There, the component loads a second copy of the bundle from the CDN, renders correctly, but does not share the page's theme state.
- Only import the shared libraries by the names above. Other Material UI packages such as `@mui/lab` or `@mui/system` are not shared and would be bundled, with their own copy of Material UI internals.
- The bundle refers to the shared libraries by name only, not to a version of **panel-material-ui**. It does not need to be recompiled when **panel-material-ui** is upgraded.
