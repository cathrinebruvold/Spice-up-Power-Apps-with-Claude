# Building .msapp files: template, controls and troubleshooting

Read this when building a new app with `scripts/build_new_app.py`, when a built file will not open, or when a control type is missing from the template.

## What the template supports

`assets/base.msapp` has: `GroupContainer` (AutoLayout and ManualLayout), `Label`, `ModernText`, `ModernButton`,
`ModernIcon`, `ModernTextInput`, `ModernToggle`, `ModernDropdown`, `ModernCombobox`, `HtmlViewer`, `Rectangle`,
`Gallery` (Vertical). `assets/known_properties.json` lists every real property name per control (from
Studio-saved apps); the build warns about anything else.

Not in it: `ModernCheckbox`, `Image`, classic controls, forms. Work around them first (checkbox → a 22×22
bordered container with a "✓" label, toggled by a transparent button over the row) and extend the template
only when the app really needs one.

### Notes per control (property names verified against a Studio export)

- **ModernDropdown**: `Items`, `ItemDisplayText`, `Default`, `OnChange`, `Required`, `Appearance`.
  `Default` is a **record** (the item to select), never text: `={Value: "Medium"}` for a `["Small", "Medium"]`
  list (in a `|-` block because of the colon), `=LookUp(Fruits, Name = "Banana")` for records, `=Blank()` for
  nothing. `="Medium"` gives "There is an error in this formula". There is **no** `DefaultSelectedItems` and
  no `Placeholder`. Read it with
  `drpX.Selected.Value` (simple list) or `drpX.Selected.<Column>` (records).
- **ModernToggle**: `Default` is a boolean.
- **ModernCombobox**: `Items`, `ItemDisplayText`, `SelectMultiple`, `IsSearchable`, `InputTextPlaceholder`,
  `DefaultSelectedItems` (a table, e.g. `=Filter(Fruits, Name = "Kiwi")`), `MultiValueDelimiter`,
  `AllowExternalSelectedItems`, `DelayOutput`, `OnChange`. Read it with `cmbX.SelectedItems` / `cmbX.Selected`.
- `ItemDisplayText` defaults to `ThisItem.Value`, which fits `["A", "B"]` lists. For tables of records,
  always set it (`=ThisItem.Name`), otherwise the list shows blanks.
- **HtmlViewer**: `HtmlText` (string formula, build it with `&`), `AutoHeight`, padding, `Fill`, `Font`, `Size`.
  Inline styles only (`style='…'`), single quotes inside the string so the Power Fx string stays simple. An HTML
  formula almost always contains `:` (CSS), so it always goes in a `|-` block.
- **ModernText**: `Text`, `Size`, `FontWeight`, `Color`, `Wrap`, `AutoHeight`. It adds its own padding and grows
  with content, so use `Label` in tight rows, cells and chips, and ModernText for headings and paragraphs.
- **GroupContainer ManualLayout**: children use `X`/`Y`/`Width`/`Height`; layout-child properties do not apply
  inside it. Good for overlays, badges on top of cards and pixel-placed content inside a responsive card.

## Data sources

The built app has **no real data sources** (only Studio's static sample ones). Use dummy data as named formula
tables in App.Formulas, and a collection only for data the app changes, filled in the screen's `OnVisible`
(`If(IsEmpty(col), ClearCollect(col, ...))`). The user connects SharePoint/Dataverse in Studio afterwards and
swaps the table name. Say this in the delivery message.

## Extending the template

`--template` can be given several times. The first template supplies the app and screen parts and all its
control types; each later one only adds control types the earlier ones lack. Values that refer to a template
app's own names (anything defined in its App.Formulas, its variables, collections, controls) are dropped and
text/actions are reset, so no formulas or names leak from the source app.

To add a control type permanently:
1. Find or make a Studio-saved app with that control (import `assets/base.msapp` via Apps > Import app >
   .msapp file, add the control, then download it from Studio with File > Save as > This computer).
2. Add one instance to `assets/base-src/ScreenTemplate.pa.yaml`, add the type to `TYPE_MAP` in the script
   if it is new (YAML name → template name, e.g. `'ModernCheckbox': 'modernCheckbox'`), and rebuild the template:
   ```bash
   python3 scripts/build_new_app.py assets/base-src assets/base.msapp --name Template \
       --template assets/base.msapp --template "<app with the new control>.msapp"
   ```
3. Add the control's property names to `assets/known_properties.json`, and scan the new `base.msapp` for
   names from the source app before keeping it (customer names never go into the skill).
4. Rebuild a known-good app (`assets/examples/group-sms/`) and have the user import it once.

## When a built file won't open

- `ErrOpeningDocument_UnknownError` → structure: check `Properties.json` `ControlCount` is an object, the zip
  entries use backslashes and have zero external attributes (the script does both).
- "Name isn't valid … isn't recognized" everywhere → a data source the file doesn't have. Remove the references
  or add the source in Studio.
- Bisect rather than guess: build with only App.pa.yaml + one tiny screen, then add screens back one at a time.
- If it opens but shows formula errors, those are Power Fx issues in the YAML, not the build: fix them from the
  App checker list and rebuild.
