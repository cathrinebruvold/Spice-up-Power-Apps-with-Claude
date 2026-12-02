# Classic controls (existing apps)

Read this before editing an app that uses classic controls. Versions marked ✔ are accepted in
Cath's tenant. Reuse exactly what the app's YAML already contains; this table is for adding
controls of the same generation. Last checked: November 2026.

In these apps the names usually follow the older convention (`cntHeader_1`, `lblTitle_1`,
`icnBack_1`, `chkDone_1`): keep it, and give new controls the next free `_n` suffix so they match.

## Layout

| Control | Variant | Notes |
|---|---|---|
| `GroupContainer@1.5.0` ✔ | `AutoLayout` | Stack children horizontally or vertically |
| `GroupContainer@1.5.0` | `ManualLayout` | Absolute positioning of children |
| `GroupContainer@1.5.0` | `GridLayout` | `LayoutGridColumns`, `LayoutGridRows`, children set `LayoutGridColumnStart/End` (`-1` = span to last) and `LayoutGridRowStart/End` |

## Inputs

| Control | Notes |
|---|---|
| `TextInput@0.0.54` ✔ | Older **modern** text input found in Cath's apps. Read `.Value`. `Value`, `Placeholder`, `DisplayMode`, `Appearance: ='TextInputCanvas.Appearance'.FilledDarker / FilledLighter / Underline`, `FontSize`, `TriggerOutput: ='TextInputCanvas.TriggerOutput'.FocusOut` |
| `Classic/TextInput@2.3.2` ✔ | Read `.Text`. `Default`, `HintText`, `Clear`, `Size`, `BorderColor`, `FocusedBorderColor`, `HoverFill`, `Radius*` |
| `Classic/Button@2.2.0` ✔ | Font size is **`Size`** (`FontSize` gives PA2108). `Text`, `OnSelect`, `Fill`, `Color`, `HoverFill`, `HoverColor`, `HoverBorderColor`, `BorderColor`, `BorderThickness`, `FontWeight`, `Radius*`, `DisplayMode`, `Tooltip` |
| `Classic/DropDown@2.3.1` ✔ | `Items: =[25,50,100]` + `Items.Value: =Value`, `Default`, read `.SelectedText.Value`; `ChevronFill`, `ChevronBackground`, `ChevronHover*`, `SelectionFill`, `SelectionColor` |
| `Classic/DatePicker@2.6.0` ✔ | `DefaultDate`, `SelectedDate`, `Language: ="nb-NO"`, `ContentLanguage`, `StartOfWeek: =StartOfWeek.Monday`, `IconFill`, `IconBackground` |
| `CheckBox@0.0.30` ✔ | Modern checkbox. `Label`, `Checked`, `OnCheck`, `OnUncheck` |
| `Classic/Toggle@2.2.0` | Boolean toggle |
| `Classic/Slider@2.2.0` | Numeric slider |
| `Classic/ComboBox@2.2.0` | Multi-select combobox |

## Display

| Control | Notes |
|---|---|
| `Label@2.5.1` ✔ | Font size `Size`; `Color`, `Align: =Align.Center`, `Wrap`, `Tooltip`, `Italic`, `Font: =Font.'Segoe UI'`, `FontWeight`, `OnSelect` |
| `FluentV8/Label@1.8.6` ✔ | Fluent label. Font size `FontSize` |
| `HtmlViewer@2.1.0` ✔ | HTML with inline styles only |
| `Image@2.2.3` ✔ | Image display |
| `Classic/Icon@2.5.0` ✔ | `Icon.BackArrow`, `Icon.Reload`, `Icon.DocumentPDF`, `Icon.Download`, `Icon.Cancel`, `Icon.ChevronRight`, `Icon.Search`. **Not** `Icon@2.5.0` |
| `Rectangle@2.3.0` ✔ | Dividers, colour bands |
| `PDFViewer@2.5.0` ✔ | `Document: =varFileUri`. Cannot be inside containers (pattern in `powerfx-patterns.md`) |

## Data

| Control | Variant | Notes |
|---|---|---|
| `Gallery@2.15.0` ✔ | `BrowseLayout_Vertical_TwoTextVariant_pcfCore` | Vertical list |
| `Gallery@2.15.0` ✔ | `BrowseLayout_Horizontal_TwoTextVariant_pcfCore` | Horizontal list (chips, pickers) |
| `DataTable@2.0.0` | | Tabular display |
| `Form@2.1.0` | `FormViewLayout` | Edit/display form |
| `Timer@2.0.0` | | `OnTimerEnd` |
| `Camera@2.0.0` | | Camera feed |

## Mistakes that break classic screens

- `Icon@2.5.0` (use `Classic/Icon@2.5.0`), or `FontSize` on classic buttons and labels (use `Size`).
- Reading `TextInput@0.0.54` with `.Text` (it is `.Value`), or `Classic/TextInput` with `.Value` (it is `.Text`).
- Invented controls such as `FluentButton` or `ModernGallery`.
- `Width: =100%`, a missing `=`, lowercase `children:`, nested `Screens:`.

`example-classic-screen.yaml` is a full working screen in this style.
