# Layout A: clean list

Cath's approved list-screen layout, taken from a screen she signed off. Use these sizes by
default for layout A. They were measured on classic controls; in a new app build the same
layout with modern controls and `CustomColors` tokens (mapping at the bottom).

In an existing app that uses this layout, the brand colour usually lives in one named formula,
e.g. `nfBrand = ColorValue("#0F6CBD")`. Keep using it there. In a new app it is `CustomColors.Brand.Primary`.

| Part | Values |
|---|---|
| Screen | `Fill: =RGBA(245, 245, 245, 1)` |
| Screen container (vertical) | Fill 245 grey, `PaddingTop/Bottom/Left/Right: =16`, `LayoutGap: =12`, `Width: =Parent.Width`, `Height: =Parent.Height` |
| Header bar | white, `FillPortions: =0`, `Height: =64`, `LayoutAlignItems: Center`, gap 8, padding left 8 / right 16 |
| Back / reload icon | `Height`/`Width: =Parent.Height * 0.65` (back) / `* 0.6` (reload), padding 10-11 |
| Title | `Label@2.5.1`, `Size: =20`, Semibold, brand colour, `FillPortions: =1`, `Wrap: =false`, in a vertical container `Height: =Parent.Height - 12` |
| Segmented buttons | `Height: =Parent.Height * 0.55`, `Width: =120`, `Size: =11`, radius 4, white fill; selected = brand text + brand border, `BorderThickness: =2`, Semibold; others grey RGBA(82,82,82) text, RGBA(214,214,214) 1px border, `HoverFill: =RGBA(245, 245, 245, 1)` |
| Filter bar | white, `Height: =84`, `LayoutAlignItems: Center`, `LayoutGap: =20`, padding left/right 20, top/bottom 13 |
| Filter field | vertical container `Height: =Parent.Height - 26`, `LayoutGap: =4`, `LayoutMinHeight: =20`, fixed width (search 280 with padding 2, date 160, count 120); label `Size: =9` Semibold `Color: =RGBA(115, 115, 115, 1)` `Height: =18`, uppercase text in the app's language ("SØK", "FRA DATO", "ANTALL RADER") |
| Inputs | `Height: =Parent.Height - 22`, `Width: =Parent.Width` (minus container padding), `Size: =11`, `PaddingLeft: =10`, radius 4, border RGBA(214,214,214) or RGBA(237,237,237), focused border = brand, `HoverFill: =RGBA(237, 237, 237, 0.7)`, `LayoutMinHeight: =30` |
| Checkboxes | stacked in a vertical container (width 150, gap 2, `LayoutJustifyContent: End`), each `Height: =(Parent.Height - 2) / 2` |
| Action buttons | container width 212, gap 12, centred; primary ("Søk") = brand fill, white text, `HoverFill: =ColorFade(Self.Fill, 80%)`; secondary ("Nullstill") = white, 1px RGBA(214,214,214) border; both `Height: =Parent.Height - 22`, `Width: =100`, `Size: =11`, radius 4 |
| List card | white, `FillPortions: =0`, `Height: =Parent.Height - 204`, `LayoutGap: =1` (`# 16 + 16 padding, 64 header, 84 filter, 2 x 12 gap = 204`) |
| Column header row | `Fill: =RGBA(248, 248, 248, 1)`, `Height: =36`, gap 4, padding 8; labels `Size: =10` Semibold `Color: =RGBA(71, 85, 105, 1)` (sorted column = brand + " ↓/↑"), `Height: =Parent.Height`, padding 4, `Wrap: =false`; header `Width: =gallery.TemplateWidth` |
| Gallery | `Fill: =Color.White`, `TemplateSize: =41`, `Height: =Parent.Height - 37`; row container `Width: =Parent.TemplateWidth`, `Height: =Parent.TemplateHeight - 1`, white, gap 4, padding 8; divider `Rectangle@2.3.0` 1px RGBA(235,235,235) at `Y: =Parent.TemplateHeight - 1` |
| Row cells | `Label@2.5.1` `Size: =10`, `Height: =Parent.Height`, padding 4, ellipsis formula + tooltip (`references/powerfx-patterns.md`); ID cell as a read-only filled input, `Height: =Parent.Height - 8`; status/error text red RGBA(164,55,58) when "Failed…"; chevron icon in brand colour, width 36, padding 12/8, fixed last column on header and rows |
| Column widths (FillPortions : min) | ID 1:105, short ID 1:80, names/messages 3:160, short codes 0.5-0.6:45-55, date-time 1.2:120 (`"dd.mm.yy hh:mm"`), yes/no 0.8:95, person 1.3:120, chevron fixed 36 |
| Empty state | italic grey label `Size: =12`, centred, `Height: =80`, clickable to reset |

Neutral colours everywhere else: no blue or brand-filled backgrounds except the primary button.

## Building it in a new app (modern controls)

| In the table | New app |
|---|---|
| RGBA(245,245,245) screen | `CustomColors.Background.Default` set to `RGBA(245,245,245,1)` |
| brand colour | `CustomColors.Brand.Primary` |
| greys 214 / 237 / 235 / 248 | `Neutral.Slate200` / `Slate100` / `Slate200` / `Slate50` (close enough; keep exact values if Cath asks) |
| Classic button, primary | `ModernButton` (takes the theme colour; `build_new_app.py --brand`) |
| Classic button, secondary or segmented | `ModernButton` with `Appearance: =ButtonAppearance.Outline`; selected state via `FontWeight` and a 2px brand-bordered container if needed |
| Classic text input | `ModernTextInput` (`.Text`) |
| Classic date picker | not in the template: add in Studio, or keep a classic `DatePicker` in an existing app |
| Checkbox | not in the template: 22x22 bordered container with a "✓" label (see `build-notes.md`) |
| `Classic/Icon` | `ModernIcon` (`ArrowLeft`, `ArrowClockwise`, `ChevronRight`) |
| ID cell input | `Label` with `Fill: =CustomColors.Neutral.Slate100` and radius 4 |
