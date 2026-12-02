---
name: "modern-power-apps"
description: "Builds and edits every Power Apps canvas app and custom page: responsive Fluent screens as pa.yaml to paste, a new .msapp built without Studio, or an app packed into a solution, plus optional SharePoint or Dataverse setup scripts. Use whenever Cath asks to build, edit, fix, redesign or restyle a canvas app, screen, custom page or component, write or fix Power Apps YAML or Power Fx in a screen, turn mockups into an app, set up colours or a theme, or fix layout that overflows or clips, even if she only says \"improve the UI\", \"add a filter to this screen\" or \"make me an app I can test\". Also covers existing apps built with classic controls. Not for Dataverse table design, flows, model-driven apps or solution ALM on their own: use power-platform for those."
---

# Modern Power Apps

How Cath builds canvas apps: a small design system in **App.Formulas**, **auto-layout containers all the way down**, a Fluent look (Segoe UI, white cards on light grey), and screens written as **pa.yaml**. The YAML can be pasted into Studio, built into a new `.msapp` (File > Open > Browse), or packed into a solution for `pac solution import`.

Works with:
- `customer-safe`: anything from a client (export, pa.yaml, screenshot of their data) is scanned first, and you work only in the `.safe` copy. Customer data must never reach the chat.
- `dev-project-folders`: the app's YAML and generator scripts live in `~/Projects/<Customer|Work|Private>/<project>/`, never in this skill's folder. For a new app it asks which of the three.
- `power-platform`: owns the solution around the app (publisher, tables, flows, model-driven apps, ALM). When both skills apply, ask one combined round of questions, not two.

Never put customer or company names in reusable material (this skill, shared parts, templates). The app itself uses whatever names Cath gives.

## New app or existing app

This decides the controls, names and look, so settle it first.

- **New app**: modern controls (versions in *Controls and their quirks*), the `CustomColors` design system, auto layout, control names with a type and screen prefix (`conLRow`, `lblLTitle`, `icoLBack`).
- **Existing app**: mirror what is there. Read its YAML first, then reuse its control types and versions, its control names (even when they follow another convention, such as `cntHeader_1`), its colour formulas (`nfBrand`, `CustomColors` or hex) and Cath's own sizes and tweaks. Tenants accept the versions her apps already contain, and mixing control generations in one screen looks inconsistent. Offer to modernise, but don't do it unasked.
- **Classic controls** in the app (`Classic/Button`, `Classic/TextInput`, `Classic/Icon`, `Classic/DropDown`, `BrowseLayout_..._pcfCore` galleries): read `references/classic-controls.md` before writing anything. Their property names differ (`Size` not `FontSize`, `.Text` vs `.Value`) and getting them wrong gives PA2108.

## Two layouts

Cath uses two looks. Every screen in one app uses the same one.

| Layout | Looks like | Spec |
|---|---|---|
| **A. Clean list** | White 64 px header with back/reload icons and a brand-coloured title, white filter bar, table card on light grey (245). Brand colour only on the title, the selected state and the one primary button. Calm, data-heavy admin and list screens. | `references/layout-clean-list.md` |
| **B. Brand top bar** | 56 px top bar in `Brand.Darker` with logo box or back arrow and breadcrumb, optional tabs with an accent underline, user name and initials avatar. Cards on `Background.Default`. Branded apps, several screens with tabs. | *Component recipes* below, `parts.topbar` |

If the request doesn't say which, **ask** in step 0 with tappable choices (one line each, as above). For an existing app, keep the layout it has. Layout A in a new app uses modern controls and `CustomColors` tokens with the sizes from its spec; `parts.topbar` is for layout B only (its text colours assume a dark bar), so build the A header from `H`, `LBL` and `ICON`.

## YAML basics

```yaml
Screens:
  ScreenName:
    Properties:
      Fill: =CustomColors.Background.Default
      OnVisible: |-
        =UpdateContext({locX: 1})     // block scalar because the formula contains a colon
    Children:
      - conRoot:
          Control: GroupContainer
          Variant: AutoLayout
          Properties:
            LayoutDirection: =LayoutDirection.Vertical
          Children:
            - lblTitle:
                Control: Label
                Properties:
                  Text: ="Hello"
```

- Every property value starts with `=` (a Power Fx expression); strings in double quotes inside it. `Children` is a list of one-key maps. Control names are unique across the whole app; 2-space indent. Exports contain empty values like `LayoutMaxHeight: =`; they are valid, leave them.
- **The colon and `#` rule** (PA1001 / YamlInvalidSyntax): a single-line formula may not contain `:` or `#` anywhere, not even inside a text string (`{locX: 1}`, `"Status: "`, `"10:30"`, `"#1"`). Put every such formula, and every multi-line formula, in a `|-` block. Removing the space after the colon is not a fix. YAML quoting/escaping is not supported, comments inside formulas are `//`, and a record may not repeat a field name. `validate.py` checks the rule and `lib.emit_screen` writes blocks automatically.
- Only real controls and properties. `assets/known_properties.json` lists the real property names per modern control; if unsure whether a property exists, leave it out and say so. Never invent control or property names.
- Height arithmetic goes in a YAML comment on the line above, so Cath can follow it: `# 16 + 16 padding, 64 header, 84 filter, 2 x 12 gap = 204` then `Height: =Parent.Height - 204`.
- Editing an existing screen: change only what was asked, keep names and Cath's tweaks, deliver the full screen file plus a short list of changes.
- `PDFViewer` can't go in a container, `Download()`/`Launch()` need an http(s) URL, and other traps: see `references/powerfx-patterns.md`.
- Custom pages: same YAML; auto layout and `FillPortions` everywhere, no fixed X/Y. They read Dataverse tables directly.

## Tools

Everything is in this skill's own folder; paths below are relative to it. Pasteable YAML needs no tools. The scripts need Python 3 with `pyyaml` (and `Pillow` for the solution icon).

| File | What it does |
|---|---|
| `scripts/lib.py` | Core helpers: `Node`, `C`, `AL`, `ML`, `CARD`, `LBL`, `ICON`, `BTN`, `RECT`, `radius`, `pad`, `emit_screen`, `write_screen`, `write_app` |
| `scripts/parts.py` | Component builders from *Component recipes* |
| `scripts/validate.py` | Checks a YAML folder before pasting, building or packing |
| `scripts/build_new_app.py` | Builds a `.msapp` from a YAML folder, cloning controls from `assets/base.msapp` |
| `scripts/pack_solution.py` | Packs a built `.msapp` into a new unmanaged solution zip |
| `assets/base.msapp`, `assets/known_properties.json`, `assets/base-src/` | The control template, the real property names per control, and the template's source |
| `assets/examples/` | `parts-demo/make_demo.py` (a list screen made with parts.py), `group-sms/` (a full tested screen), `controls/` (dropdown, combobox, HtmlViewer, ModernText, manual layout) |
| `references/build-notes.md` | What the template supports, notes per control, extending the template, what to do when a built file won't open |
| `references/layout-clean-list.md` | Layout A: sizes, colours and column widths |
| `references/classic-controls.md` | Tenant-verified classic control versions and their rules, for existing apps |
| `references/powerfx-patterns.md` | Power Fx and control patterns: JSON, delegation, ellipsis, PDF, HtmlViewer, galleries |
| `references/data-scripts.md` | PnP PowerShell and Dataverse Web API scripts that create the app's data |
| `references/example-classic-screen.yaml` | A full working classic-control screen (grid, auto and manual layout, HtmlViewer, filtered gallery) |

## Workflow

0. **Start by asking** (one round, with tappable choices where the tool allows; skip only what the request already answers):
   - **How it should be built**: for a new project the default is one solution zip Cath imports in the portal, with the app, tables and flows together (see *Packing into a solution*). Otherwise YAML to paste per screen, or a new `.msapp` to open in Studio.
   - **App name and what the app is for**: who uses it, the main tasks, which lists/tables it works on (or dummy data).
   - **Layout**: A (clean list) or B (brand top bar), see *Two layouts*. Skip for an existing app.
   - **Solution and publisher**: the solution's display name and unique name (no spaces, e.g. `ExpenseTracker`), and the publisher: display name, unique name, prefix (2-8 lower-case letters) and, for a new publisher, the choice value prefix (5 digits, 10000-99999). **Always ask for the prefix; never assume one**, not even `cb`: client work uses the client's publisher. Ask whether the publisher already exists in the environment. These names are used everywhere: logical names (`<prefix>_request`), the Dataverse script, the solution and where the app is saved.
   - **Data**: **None** (dummy data or existing lists/tables), **Dataverse tables in the solution zip** (the default for new data, with nothing to run) or **SharePoint** lists. SharePoint lists can't go in a solution, so say that they need a PnP script or manual setup, and offer Dataverse instead. Write a script only when Cath asks for one.
   - **Design ideas**: screens in mind, a reference app or screenshot, mockups first or straight to building. Offer concrete options (KPI tiles, filter chips, side panel summary, rating summary).
   - **Colour theme**: the ready themes in *Colour themes* (name plus Primary, Accent and Background swatches) or the brand's own colours (hex values or a brand guide).
   Then confirm the plan in two or three lines before building.
1. **Understand the data and screens first.** Read the existing pa.yaml or exported solution if there is one (`pac solution export`; the app is `CanvasApps/*_DocumentUri.msapp`; readable YAML is `Src\*.pa.yaml` inside it). Keep control names, variables and data source names; formulas that work are kept and only re-housed in the new layout. For a new data model (and always when a data script is part of the build), agree the lists/tables, columns with types, choices and lookups first; the script and the YAML use the same names.
2. **Agree the look before building big things.** For a redesign of several screens, show mockups first (one artboard per screen, same colours and Fluent styling). Edits on the mockups are the spec.
3. **Design tokens in App.Formulas** (see *Colour system*). Every colour in a screen refers to a token; nothing is typed as a hex twice.
4. **Build each screen** with the layout spec and the recipes below. Generating YAML from Python with `scripts/parts.py` keeps names consistent and the layout rules applied; hand-written YAML is fine for small changes. Comment Power Fx so Cath can follow it, in the app's language.
5. **Validate** before handing over: `python3 scripts/validate.py <yaml dir>` (YAML parses, unique control names, every referenced control exists, brackets balance, the colon/`#` rule holds).
6. **Deliver** one of:
   - **Paste**: full screen YAML per file. Tell Cath: delete the old screen first, then paste (pasting next to a screen with the same control names makes Studio rename everything `_1` and breaks formulas).
   - **New app**: `scripts/build_new_app.py` writes a `.msapp` with no data sources (see *Building a new app*).
   - **Pack** (the default for a new project): `scripts/pack_solution.py`, then `power-platform`'s `scripts/build_solution_zip.py` adds the tables, flows, connection references and environment variables (see *Packing into a solution*). Also write the `.msapp` alone for a preview.
   Always also hand over the YAML and `App.Formulas.txt` (plus `App.OnStart.txt` if the app still needs one) as plain text, and the data script if one was chosen.
7. **After the first open/import**, ask for the App checker > Formulas list if anything is red, and later an export, then diff `Src\*.pa.yaml` against what you sent. Cath's tweaks (sizes, paddings, colours) are the new baseline, never revert them.

## Colour system (App.Formulas)

Same shape in every new app; only the brand values change.

```powerfx
// Brand and neutral colours. Change them here and the whole app follows.
CustomColors = {
    Background: { Default: RGBA(247,247,251,1), Inverted: <brand darker>, Tinted: <brand tint> },
    Semantic:   { SurfaceDefault: RGBA(255,255,255,1), SurfaceHover: <brand tint>, SurfaceTinted: <lighter tint>, Action: <brand primary> },
    Neutral:    { White, Slate50 #f8fafc, Slate100 #f1f5f9, Slate200 #e2e8f0, Slate300 #cbd5e1, Slate400 #94a3b8,
                  Slate500 #64748b, Slate600 #475569, Slate700 #334155, Slate900 #0f172a },
    Global:     { Success: {Soft #dcfce7, Dark #166534, Dot #16a34a}, Warning: {Soft #fef3c7, Dark #92400e, Dot #d97706},
                  Error: {Soft #fee2e2, Dark #991b1b, Dot #dc2626}, Information: {Soft #dbeafe, Dark #1e40af, Dot #2563eb} },
    Brand:      { Primary, Dark, Darker, Light, Tint, Accent, AccentDark, AccentSoft }
};

// Status -> text, pill background and dot. Pills and chips all look up here.
StatusStyle = Table(
    {status: "New",       text: RGBA(30,64,175,1),  background: RGBA(219,234,254,1), dot: RGBA(37,99,235,1)},
    {status: "In review", text: RGBA(91,33,182,1),  background: RGBA(237,233,254,1), dot: RGBA(124,58,237,1)},
    {status: "Approved",  text: RGBA(22,101,52,1),  background: RGBA(220,252,231,1), dot: RGBA(22,163,74,1)},
    {status: "Rejected",  text: RGBA(153,27,27,1),  background: RGBA(254,226,226,1), dot: RGBA(220,38,38,1)}
);
// Six colour pairs for category pills: Mod(ID, 6) picks one, so the same item always gets the same colour.
CategoryPalette = Table({nr: 0, background: RGBA(225,239,254,1), text: RGBA(30,64,175,1)}, ... nr 1-5: green, amber, violet, pink, teal);
```

- Use: `Coalesce(LookUp(StatusStyle, status = ThisItem.Status.Value).background, CustomColors.Neutral.Slate100)`. Rename the statuses to the app's own choice values; the same pattern works for severity, priority, ratings (add fields like `rank`, `icon`, `hint`).
- Keep shared lookups here too (`OwnerList = Sort(ShowColumns(<list>, ID, Title), Title)`), so dropdowns don't each call the data source.
- `parts.py` uses the Brand names above (`Primary`, `Darker`, `Light`, `Tint`, `Accent`); keep them so the parts work unchanged.
- Name fields of lookup tables so they don't collide with the data's columns (`level` instead of `severity`): inside `LookUp(SeverityStyle, level = severity)` the bare name then resolves to the outer row.
- Layout A in a new app: set `Background.Default` to `RGBA(245,245,245,1)`; the brand colour is `Brand.Primary`.

### Colour themes

Offer these when there are no brand colours. Each one fills the `Brand` record and `Background.Default`; the neutrals and status colours stay the same.

| Theme | Primary | Dark | Darker | Light | Tint | Accent | AccentDark | AccentSoft | Background |
|---|---|---|---|---|---|---|---|---|---|
| Ocean (blue + coral) | #1F5FAD | #184C8A | #123A6B | #C6D8EF | #EDF3FB | #E8735A | #B4503A | #FCE9E4 | #F6F8FB |
| Forest (green + sand) | #2F6B4F | #255640 | #1C4332 | #C5DDD0 | #EEF6F1 | #D9A441 | #A37624 | #FAF0DA | #F6F8F6 |
| Plum (violet + teal) | #5B3E96 | #49317A | #38255E | #D6CCEB | #F3F0FA | #2BA39A | #1D7670 | #DDF3F1 | #F7F6FB |
| Graphite (slate + sky) | #334155 | #1E293B | #0F172A | #CBD5E1 | #F1F5F9 | #0EA5E9 | #0369A1 | #E0F2FE | #F7F8FA |

Where the colours go in layout B: top bar Darker, active tab underline and avatar Accent, selected rows/options Tint with a Primary border, primary buttons Primary (via the app theme, `build_new_app.py --brand <Primary>`).

From a brand colour: Primary = the brand, Dark and Darker about 15% and 30% darker, Light about 70% towards white, Tint about 93% towards white; pick an Accent of a contrasting hue and step it the same way. White text must stay readable on Primary and Darker (contrast 4.5:1 or more); if the brand colour is too light for that, use it as Accent and choose a darker Primary.

### Fluent look, in rules
- Screen and root `Fill: CustomColors.Background.Default`; content on **white cards**: 1px `Slate200` border, radius 8, `DropShadow.None` (shadows look muddy). Inputs and buttons radius 4.
- Text: `Label` with `Font.'Segoe UI'` for compact text (titles 16-20, body 10-11, captions 8-9); dark text `Slate900`, secondary `Slate600`, captions `Slate500`. Field labels size 9, semibold, Slate500/600, UPPERCASE.
- One primary (filled brand) button per area; others `ButtonAppearance.Outline` (outline icon buttons are fine) or `Transparent`.
- Status is a **pill** (soft background + dark text of the same hue), never coloured text alone. Counts are chips.
- No coloured row backgrounds for warnings in lists; the selected/last-opened row may get the brand Tint. Warnings go in a pill or a banner.
- No colour stripe columns in tables. Neutral greys everywhere else; colour carries meaning only.

## Formulas, not OnStart

Microsoft's guidance (and how Cath builds): declare things in **App.Formulas** and keep **App.OnStart** empty or nearly so. Named formulas are evaluated when first needed, always stay up to date and have no ordering or timing problems; OnStart is a list of work that blocks the first screen.

- **Named formulas** for everything calculated rather than changed by the user: colour tokens, style and lookup tables, constants, the current user (`Me = User()`, `MyProfile = Office365Users.MyProfileV2()`), shared lists for dropdowns, filtered views (`OpenItems = Filter(Items, Status.Value = "Open")`) and read-only dummy data.
- **`App.StartScreen`** chooses the first screen (`=If(Param("id") <> "", ScreenDetail, ScreenList)`), never `Navigate()` in OnStart. Don't let StartScreen depend on a variable set in OnStart.
- **User-defined functions** for repeated logic, also in App.Formulas: a value function `Initials(name: Text): Text = Upper(Left(name, 1));` and an action function with side effects in braces returning `Void`: `SaveRating(id: Text, rating: Number): Void = { Patch(...); Notify("Saved") };`.
- **Variables only for real state**: what the user selected or chose (`Set(gvItem, ThisItem)`, `UpdateContext({locTab: "Open"})`). One record variable instead of many single-value ones; global when more than one screen needs it.
- **Collections only when the app changes data locally** (edits before save, offline, a small cache). Keep them small (`ShowColumns`, `Filter`), use `ClearCollect`, and fill them where first needed (the first screen's `OnVisible`, guarded with `If(IsEmpty(col), ClearCollect(...))`) rather than in OnStart.
- When an existing app has a long OnStart, move what can move into named formulas step by step and say what was moved.

## Responsive layout rules

Everything is auto layout (`GroupContainer`, `Variant: AutoLayout`); no X/Y except inside gallery templates and overlays.

- **Root**: vertical container, `Width: =Parent.Width`, `Height: =Parent.Height`. Children: header (FillPortions 0; 56 in layout B, 64 in layout A), content (FillPortions 1), optional fixed action bar (FillPortions 0, Height 64, 1px divider above). Only the content or a card scrolls (`LayoutOverflowY: LayoutOverflow.Scroll`), never the root, so navigation never scrolls away.
- **Fixed vs flexible**: fixed items `FillPortions: =0` + `Height`/`Width`; in a horizontal parent a fixed height also needs `AlignInContainer: =AlignInContainer.Start`. Flexible items `FillPortions` > 0 **and** `LayoutMinWidth` (otherwise Studio's default minimums apply: Label 150x40, container 250x100, button 96). Set `LayoutMinWidth: =0`/`LayoutMinHeight: =0` where you don't want a minimum (`lib.AL` and `lib.LBL` do).
- **Sizes come from the parent**: `Width: =Min(960, Parent.Width - 40)` for centred content, `Parent.Height` for cells in a row; subtract the container's padding when filling it. Nothing is bigger than its container.
- **Breakpoints by container width**, not App.Width: `Visible: =conXTop.Width >= 900`, `If(Self.Width >= 900, 40, 80)`. Decide per screen what disappears first (tagline, tab labels, then low-value table columns).
- **Wrapping**: filter rows, chip rows and option cards may wrap (`LayoutWrap: =true`) with a height formula for one/two lines. The header never wraps: it shrinks to icons.
- **Borders get clipped at container edges.** A row of bordered children (chips, outline buttons, option boxes) needs a container with padding of at least 4 and a few px taller than the children (container 40, padding 5, chips 30).
- **Tables**: header row and gallery row cells share the *same* `FillPortions`/`LayoutMinWidth`/`Width` per column and the same left/right padding, with a fixed spacer the width of the trailing chevron at the end of both. Don't use `Width: =hdrLabel.Width` in row cells: rows lay out inconsistently when a column is hidden. Hide whole columns (header and row cell together) below a gallery width, e.g. `Visible: =galX.Width >= 980`.
- **Two-column body**: main card (FillPortions 3, min 420) + side panel (FillPortions 2, min 300, max 440) in a horizontal container with `LayoutAlignItems.Stretch`. Hide an empty side panel entirely.

## Component recipes

`scripts/parts.py` has a builder for each of these: `root`, `H`/`V` containers, `panel`, `topbar`, `chip`, `pill`, `status_pill`, `fieldlabel`, `textblock`, `kv`, `bar_row`, `stat_tile`, `button`, `iconbutton`, `select_box`, `header_cell` with `col` for the matching row cells, `row_divider`, `row_open_button`, `empty_state` and `action_bar`. Each takes the screen prefix first (`chip("L", ...)` names its controls `conLChip...`), and extra keyword arguments override its defaults. `assets/examples/parts-demo/make_demo.py` shows them together.

- **Top bar, layout B** (56, Brand.Darker, padding 20, gap 12): left = accent logo box + app name (+ tagline hidden < 900) or `← Back` + breadcrumb (`Root /` in Brand.Light + current item in white semibold, FillPortions 1); optional **tabs** (icon + label, label hidden < 900, 3px accent underline when active); right = user name (hidden < 900) + initials avatar in an accent circle. Same bar on every screen.
- **Header, layout A**: see `references/layout-clean-list.md` (white bar, back/reload icons, brand title, segmented buttons).
- **Filter chips**: rounded 30-high container with a `●` dot label in the status colour and a label `"Approved  " & count`; both labels carry the `OnSelect`. Active: soft fill + dark border + semibold; inactive: white + Slate200 border. Width `Len(text) * 6.6 + 46`. Clicking the active chip again resets to "All".
- **Pills**: container (radius = height/2, padding 10) + one Label, width `Min(Len(text) * 6.5 + 26, Parent.Width - 4)`; put a pill in a fixed-width cell container so table columns stay aligned.
- **Header card** on detail screens: white card 84 high: icon box (Tint fill, radius 8) + title/meta column + status pill + the primary action.
- **Side panel summary**: tinted header strip, then key/value rows, a section label, bars per category (`bar_row`: share of the total), two stat tiles, and the latest decision/comment.
- **Selectable options** (rating 1-5, priority, plan): `select_box` / option cards in a wrapping row; selected = Tint/soft fill + 2px Primary/dark border. Containers have no OnSelect, so every label (and icon) in the box carries it.
- **Guard rails on save**: the primary button's `DisplayMode` is `Disabled` until the input is valid, and the action bar hint says what is missing; a warning banner (Warning.Soft, radius 8, icon + one sentence with numbers) explains special rules.
- **Tabs inside a screen**: underline style with a count badge (`galX.AllItemsCount`), base line 1px Slate200 under the row.
- **Steps**: numbered dots (24 circle container) + labels + a flexible 1px line between; done steps show ✓.
- **Empty state**: italic Slate500 label centred, height 80, clickable to clear filters.
- **Icon-only buttons**: a `ModernButton` keeps a ~96px minimum width, so a 36px icon button gets its border cut. Use `iconbutton` (36x36 bordered container + `ModernIcon` with the `OnSelect`), or a 96px+ outline button with text.

## Controls and their quirks

Modern versions that work: `GroupContainer@1.5.0`, `Label@2.5.1`, `ModernButton@1.0.0`, `ModernIcon@1.1.1`, `ModernText@1.0.0`, `ModernTextInput@1.1.2`, `ModernDropdown@1.0.3`, `ModernCombobox@1.1.2`, `ModernToggle@1.0.1`, `Gallery@2.15.0` (`Variant: Vertical`), `Rectangle@2.3.0`, `HtmlViewer@2.1.0`. In pasted YAML the version may be omitted (Studio then uses the latest). Classic versions: `references/classic-controls.md`.

- `ModernIcon`: `Icon` is a Fluent icon name. Known good: `ArrowLeft`, `ArrowClockwise`, `Building`, `Wrench`, `Document`, `DocumentPdf`, `Add`, `Edit`, `Delete`, `Dismiss`, `Open`, `ChevronRight`, `CheckmarkCircle`, `DismissCircle`, `Warning`, `Sparkle`, `Info`, `Home`, `ArrowUpload`. `IconColor`, `Fill`, padding; no radius/border (wrap it). Custom SVG icons need an `Image` control with a data URI.
- `ModernButton`: **no Fill/BasePaletteColor**; a primary button takes the app theme's colour. For a new app set the theme base colour to the brand (`build_new_app.py --brand`); in an existing app, use the theme it has or an outline button.
- `ModernText` adds its own padding and auto-height; use `Label` in tight rows, cells and chips. `Label` has no `AccessibleLabel`.
- `ModernTextInput`: read `.Text`; `Placeholder`, `Default`, `TriggerOutput: =TriggerOutput.Delayed`, `Type: =TextInputType.Search|Multiline`, `Appearance: =Appearance.Outline`. Reset it in the screen's `OnVisible` when `Default` depends on the selected record. `ModernDropdown` has **no** `Placeholder` (PA2108). Modern controls renamed properties: `Color`, `Size`, `Italic`, `Underline`, `Strikethrough` and `RadiusTopLeft/TopRight/BottomLeft/BottomRight` (not `FontColor`, `FontSize`, `BorderRadius`).
- Gallery template children are absolutely positioned: one AutoLayout row container `Width: =Parent.TemplateWidth`, `Height: =Parent.TemplateHeight - 1`, a 1px divider at `Y: =Parent.TemplateHeight - 1`, then a transparent full-size `ModernButton` on top for the click (icons that must stay clickable after it).
- Layout-child properties (`FillPortions`, `AlignInContainer`, `LayoutMinWidth/Height`, `LayoutMaxWidth/Height`) only exist on controls whose parent is an AutoLayout container (`lib.emit_screen` drops them elsewhere).
- `Rectangle` outside a gallery: always set `X`, `Y` and `Width` (`lib.RECT` does this). The template's only rectangle is a gallery divider, so a new one used to inherit `Parent.TemplateWidth`/`TemplateHeight` and fail with "Name isn't valid. 'TemplateHeight' isn't recognized". `build_new_app.py` now drops template values that name either property.
- Columns: with `supportcolumnnamesasidentifiers` on, write `AddColumns(src, newCol, expr)` and `Sort(src, col, ...)` with bare names. Name added columns so they don't shadow existing ones (`openCount`, `sevRank`).
- Delegation: build small collections once per session (`If(IsEmpty(col) || gvChanged, ClearCollect(...))`), set a global flag after saves so lists refresh; count chips on a collection (`CountIf(col, status = "Approved")`), never `CountRows(Filter(<data source>))`. More in `references/powerfx-patterns.md`.
- A record shared between screens goes in a global (`Set(gvItem, LookUp(col, id = ThisItem.id))`), re-read after a Patch so every screen shows the new values. Context variables only exist on the screen that sets them.
- Dummy data: read-only test data as named formula tables in App.Formulas (`Requests = Table({...}, ...)`); only data the app changes goes in a collection, filled once. Keep column types identical everywhere (`DateAdd(Now(), ...)` for DateTime columns that later get `Now()`, `DateAdd(Today(), ...)` for Date).

## Data scripts

Only when chosen in step 0. Read `references/data-scripts.md` before writing one: one rerunnable PowerShell script per build (PnP for SharePoint, Az.Accounts and the Web API for Dataverse), with the same names the YAML uses.

## Building a new app (no Studio)

`python3 scripts/build_new_app.py <yaml dir> <out.msapp> --name "App name" --brand "#hex" [--layout tablet|phone] [--description ...] [--screens A,B,C]`

Read `references/build-notes.md` before the first build in a session. `NOT BUILT` lists every problem (YAML that doesn't parse, the colon rule, duplicate names, control types the template lacks); `warnings` lists properties that aren't on the control template, usually a typo or an invented name: fix them rather than ship them.

- `<yaml dir>`: `App.pa.yaml` (`Formulas`, `OnStart`, `StartScreen`) + one `Screen*.pa.yaml` per screen. Screen order: StartScreen first, then alphabetical, or `--screens`.
- The template `assets/base.msapp` (saved by Studio, one instance of each control type, neutral defaults) supplies the control JSON. Allowed types: GroupContainer (AutoLayout/ManualLayout), Label, Rectangle, ModernText, ModernButton, ModernIcon, ModernTextInput, ModernToggle, ModernDropdown, ModernCombobox, Gallery (Vertical), HtmlViewer. Anything else (Image, classic controls, forms, real data sources) is added in Studio afterwards.
- The app gets its own modern theme named after the app with `--brand` as base colour, no data sources (sample static ones only), a new app Id, an empty App checker result.
- Tell Cath: open it with Studio File > Open > Browse, then Save. Data sources are connected in Studio later; the collections and named formula tables show what to replace.
- If a solution was named in step 0, the saved app belongs in it: open the solution in make.powerapps.com > Add existing > App > Canvas app > Outside Dataverse. Then connect the lists or tables the data script created.

## Packing into a solution (no Studio)

`python3 scripts/pack_solution.py <app.msapp> <out dir> --solution <UniqueName> --solution-name "<Display name>" --publisher <UniqueName> --publisher-name "<Display name>" --prefix <prefix> [--option-prefix 12345] [--app-name "..."] [--brand "#hex"] [--version 1.0.0.1]`

- Puts a `.msapp` from `build_new_app.py` into a **new unmanaged solution** with the publisher and solution from step 0, laid out like a make.powerapps.com export. Cath imports it in Solutions > Import solution.
- When the project also has tables, flows, connection references or environment variables, this zip is only the app part. Write it to `build/<Solution>_app.zip` and set it as `appZip` in the project's `solution.json`. `power-platform`'s `build_solution_zip.py` then builds the one zip Cath imports.
- The app's logical name is derived from the solution and app name, so it stays the same between versions and an import updates the same app. Bump `--version` on every import.
- The packed app has no data sources. After the first import Cath connects them in Studio, and from then on the solution export is the source of truth (`pac solution export --name <UniqueName>`): change screens by pasting YAML into Studio, or rebuild and re-pack only while the app still has no real connections.

What the build does and why (all learned the hard way):
- Studio loads `Controls\N.json` (one per screen, N = the screen's ControlUniqueId, full rule list for every control); `Src\*.pa.yaml` is a review copy it ignores. Every new control is **cloned from a control of the same template** in `assets/base.msapp` and its rules reset to template defaults, so only template control types can be built. New control types and **data sources are added in Studio**; hand-made data source metadata does not load ("Name isn't valid ... isn't recognized" everywhere).
- Text and actions (AccessibleLabel, Tooltip, Text, On*) are never copied from the template; values that name the template app's own formulas, variables or controls are dropped.
- `Properties.json` `ControlCount` is a JSON **object**, not a string; a wrong type makes the file fail to open (`ErrOpeningDocument_UnknownError`).
- `PublishOrderIndex` runs once over the whole app in screen order; `galleryTemplate` keeps `ControlPropertyState: ["OnSelect"]`; groupContainer gets `LayoutMode.Auto/Manual`; children of AutoLayout containers get `DynamicProperties`.
- The zip must look like Studio's: same entry names (backslashes), Windows `create_system`, **zero external attributes**. JSON with CRLF, `ensure_ascii=False`.

**Test before import**: import the `.msapp` with Apps > Import app > .msapp file, or open it with Studio File > Open > Browse. When it fails, bisect (App.pa.yaml + one tiny screen, then add screens back one at a time) rather than guessing. A file that opens can still have formula errors; ask for the App checker > Formulas list and fix those exactly.

## Delivering

- Say which screens changed or exist and what Cath must do in Studio (open, add a data source, delete-then-paste), in that order, as numbered steps.
- Hand over the YAML and `App.Formulas.txt` (and `App.OnStart.txt` if any) next to the app file, and for solutions the zip plus the exact pac command.
- With a data script, running it is step 1: give the exact command with real parameters, the module it needs and the permissions it needs (see `references/data-scripts.md`).
