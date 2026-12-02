"""Component builders for modern, responsive canvas apps. They follow the recipes in SKILL.md.

Conventions
- Values are Power Fx formulas without '=' (text literals in double quotes: '"Save"').
- Colours come from the tokens in App.Formulas: CustomColors.Brand.{Primary, Dark, Darker, Light, Tint, Accent, ...},
  CustomColors.Neutral.Slate50..Slate900, CustomColors.Global.{Success, Warning, Error, Information}.{Soft, Dark, Dot}.
- p is the screen prefix (one or two letters), so control names stay unique across the app: chip("A", ...) makes
  conAChip<key> and lblAChip<key>.
- Every builder returns a lib.Node; pass extra properties as keyword arguments to override the defaults.

    from lib import write_screen
    from parts import root, topbar, V, chip, H
    write_screen(path, "ScreenList", {"Fill": "CustomColors.Background.Default"},
                 [root("L", [topbar("L", "My app"), V("conLBody", [...], FillPortions="1")])])
"""
from lib import (AL, BTN, CARD, ICON, LBL, ML, RECT, TRANSPARENT, B, N, Node, pad, radius)


def _key(s):
    return "".join(ch for ch in s if ch.isalnum())


# ------------------------------------------------------------------ containers
def H(name, children=None, **props):
    """Horizontal auto layout row, children centred vertically."""
    base = {"LayoutAlignItems": "LayoutAlignItems.Center"}
    base.update(props)
    return AL(name, "Horizontal", children, **base)


def V(name, children=None, **props):
    """Vertical auto layout column, children stretched to its width."""
    base = {"LayoutAlignItems": "LayoutAlignItems.Stretch"}
    base.update(props)
    return AL(name, "Vertical", children, **base)


def root(p, children, **props):
    """Screen root: fills the screen, background colour, never scrolls (only content or a card scrolls)."""
    base = {"Fill": "CustomColors.Background.Default", "Width": "Parent.Width", "Height": "Parent.Height",
            "LayoutAlignItems": "LayoutAlignItems.Stretch"}
    base.update(props)
    return AL(f"con{p}Root", "Vertical", children, **base)


def panel(name, title, children, direction="Vertical", **props):
    """White card with a tinted header strip and a padded body. title is a formula ('"Summary"')."""
    head = H(f"{name}Head", [LBL(f"lbl{name[3:]}Title", title, 12, f"{N}.Slate900", "Semibold",
                                 FillPortions="1", Height="Parent.Height")],
             Fill="CustomColors.Semantic.SurfaceTinted", FillPortions="0", Height="44", **pad(0, 16))
    body = AL(f"{name}Body", direction, children, FillPortions="1", **pad(12, 16), LayoutGap="8",
              LayoutAlignItems="LayoutAlignItems.Stretch", LayoutOverflowY="LayoutOverflow.Scroll")
    return CARD(name, "Vertical", [head, body], LayoutAlignItems="LayoutAlignItems.Stretch", **props)


# ------------------------------------------------------------------ top bar
def topbar(p, title, tagline=None, back=None, tabs=None, user=True, **props):
    """Top bar (56 high, Brand.Darker). title: plain text. back: OnSelect formula for a back arrow instead of the
    logo box. tabs: list of (key, label, icon, on_select, active_formula). user: show name + initials avatar
    (needs Me = User() in App.Formulas and a function Initials(name: Text): Text)."""
    wide = f"con{p}Top.Width >= 900"
    left = []
    if back:
        left.append(ICON(f"ico{p}Back", "ArrowLeft", f"{N}.White", 32, OnSelect=back, **pad(6),
                         AlignInContainer="AlignInContainer.Center"))
    else:
        left.append(H(f"con{p}Logo", [LBL(f"lbl{p}Logo", f'"{title[:1].upper()}"', 14, f"{B}.Darker", "Semibold",
                                           FillPortions="1", Height="Parent.Height", Align="Align.Center")],
                      Fill=f"{B}.Accent", FillPortions="0", Width="32", Height="32", **radius(8)))
    left.append(LBL(f"lbl{p}AppName", f'"{title}"', 14, f"{N}.White", "Semibold", FillPortions="0",
                    Width=f"{int(len(title) * 8.5 + 8)}", Height="Parent.Height"))
    if tagline:
        left.append(LBL(f"lbl{p}Tagline", f'"{tagline}"', 10, f"{B}.Light", FillPortions="0",
                        Width=f"{int(len(tagline) * 6.5 + 8)}", Height="Parent.Height", Visible=wide))
    kids = list(left)
    for key, label, icon, on_select, active in (tabs or []):
        k = _key(key)
        kids.append(V(f"con{p}Tab{k}", [
            H(f"con{p}Tab{k}Inner", [
                ICON(f"ico{p}Tab{k}", icon, f"If({active}, {N}.White, {B}.Light)", 18, OnSelect=on_select),
                LBL(f"lbl{p}Tab{k}", f'"{label}"', 10, f"If({active}, {N}.White, {B}.Light)", None, FillPortions="1",
                    Height="Parent.Height", OnSelect=on_select, Visible=wide,
                    FontWeight=f"If({active}, FontWeight.Semibold, FontWeight.Normal)"),
            ], FillPortions="1", LayoutGap="6"),
            RECT(f"rec{p}Tab{k}Line", f"If({active}, {B}.Accent, {TRANSPARENT})", Height="3", FillPortions="0"),
        ], FillPortions="0", Width=f"If({wide}, {int(len(label) * 7 + 40)}, 40)", Height="Parent.Height"))
    kids.append(AL(f"con{p}TopSpacer", "Horizontal", [], FillPortions="1", Height="Parent.Height"))
    if user:
        kids.append(LBL(f"lbl{p}User", "Me.FullName", 10, f"{N}.White", FillPortions="0",
                        Width="Min(220, Len(Me.FullName) * 7 + 8)", Height="Parent.Height", Align="Align.Right",
                        Visible=wide))
        kids.append(H(f"con{p}Avatar", [LBL(f"lbl{p}Avatar", "Initials(Me.FullName)", 10, f"{B}.Darker", "Semibold",
                                             FillPortions="1", Height="Parent.Height", Align="Align.Center")],
                      Fill=f"{B}.Accent", FillPortions="0", Width="32", Height="32", **radius(16)))
    base = dict(Fill=f"{B}.Darker", FillPortions="0", Height="56", **pad(0, 20), LayoutGap="12")
    base.update(props)
    return H(f"con{p}Top", kids, **base)


# ------------------------------------------------------------------ chips, pills, labels
def chip(p, key, label, count, var, style_table="StatusStyle", all_key="All"):
    """Filter chip: dot in the status colour + 'Label  count'. var is the context variable holding the selected
    key; clicking the active chip again resets it to all_key. count is a formula (CountIf on a collection)."""
    k = _key(key)
    text = f'"{label}  " & {count}'
    active = f'{var} = "{key}"'
    sel = f'UpdateContext({{{var}: If({var} = "{key}" && "{key}" <> "{all_key}", "{all_key}", "{key}")}})'
    dot = f'Coalesce(LookUp({style_table}, status = "{key}").dot, {N}.Slate400)'
    return H(f"con{p}Chip{k}", [
        LBL(f"lbl{p}ChipDot{k}", '"●"', 9, dot, FillPortions="0", Width="12", Height="Parent.Height", OnSelect=sel),
        LBL(f"lbl{p}Chip{k}", text, 9, f"If({active}, {B}.Darker, {N}.Slate700)", None, FillPortions="1",
            Height="Parent.Height", OnSelect=sel, FontWeight=f"If({active}, FontWeight.Semibold, FontWeight.Normal)"),
    ], Fill=f"If({active}, {B}.Tint, {N}.White)", BorderColor=f"If({active}, {B}.Primary, {N}.Slate200)",
        BorderThickness="1", FillPortions="0", Height="30", Width=f"Len({text}) * 6.6 + 46", **radius(15),
        PaddingLeft="12", PaddingRight="12", LayoutGap="4", AlignInContainer="AlignInContainer.Center")


def pill(name, text, background, color, height=24, cell_width=None, **props):
    """Status pill: soft background + dark text. With cell_width it sits in a fixed-width cell (table columns)."""
    p = H(name, [LBL(f"lbl{name[3:]}", text, 9, color, "Semibold", FillPortions="1", Height="Parent.Height",
                     Align="Align.Center", Tooltip=text)],
          Fill=background, FillPortions="0", Height=str(height), AlignInContainer="AlignInContainer.Center",
          PaddingLeft="10", PaddingRight="10", **radius(height // 2),
          Width=f"Min(Len({text}) * 6.5 + 26, Parent.Width - 4)")
    p.set(**props)
    if cell_width:
        return H(f"{name}Cell", [p], FillPortions="0", Width=str(cell_width), Height="Parent.Height")
    return p


def status_pill(name, status, style_table="StatusStyle", **props):
    """Pill coloured from a style table with fields status, text, background (see Colour system)."""
    bg = f"Coalesce(LookUp({style_table}, status = {status}).background, {N}.Slate100)"
    fg = f"Coalesce(LookUp({style_table}, status = {status}).text, {N}.Slate700)"
    return pill(name, status, bg, fg, **props)


def fieldlabel(name, text, **props):
    """Field label: size 9, semibold, Slate500, upper case. text is plain text."""
    return LBL(name, f'"{text.upper()}"', 9, f"{N}.Slate500", "Semibold", Height="18", FillPortions="0",
               AlignInContainer="AlignInContainer.Stretch", **props)


def textblock(name, text, size=10, color=f"{N}.Slate700", **props):
    """Wrapping text that grows with its content (put it in a scrolling container)."""
    base = dict(Wrap="true", AutoHeight="true", FillPortions="0", AlignInContainer="AlignInContainer.Stretch",
                VerticalAlign="VerticalAlign.Top")
    base.update(props)
    return LBL(name, text, size, color, **base)


def kv(p, key, label, value, label_width=130, **props):
    """Key/value row for side panels. value is a formula."""
    k = _key(key)
    return H(f"con{p}Kv{k}", [
        LBL(f"lbl{p}Kv{k}K", f'"{label}"', 10, f"{N}.Slate500", Width=str(label_width), FillPortions="0",
            Height="Parent.Height", VerticalAlign="VerticalAlign.Top"),
        LBL(f"lbl{p}Kv{k}V", value, 10, f"{N}.Slate900", "Semibold", FillPortions="1", Height="Parent.Height",
            VerticalAlign="VerticalAlign.Top", Tooltip=value),
    ], FillPortions="0", Height="22", AlignInContainer="AlignInContainer.Stretch", LayoutGap="8", **props)


# ------------------------------------------------------------------ figures
def bar_row(p, key, label, count, total, color, label_width=100):
    """Horizontal bar: label, track with a fill of count/total, count on the right."""
    k = _key(key)
    return H(f"con{p}Bar{k}", [
        LBL(f"lbl{p}Bar{k}", f'"{label}"', 9, f"{N}.Slate600", FillPortions="0", Width=str(label_width),
            Height="Parent.Height"),
        H(f"con{p}Bar{k}Track", [
            RECT(f"rec{p}Bar{k}Fill", color, FillPortions="0", Height="8", AlignInContainer="AlignInContainer.Center",
                 Width=f"If({total} = 0, 0, con{p}Bar{k}Track.Width * {count} / {total})")],
          Fill=f"{N}.Slate100", FillPortions="1", Height="8", **radius(4)),
        LBL(f"lbl{p}Bar{k}Count", count, 9, f"{N}.Slate900", "Semibold", FillPortions="0", Width="28",
            Height="Parent.Height", Align="Align.Right"),
    ], FillPortions="0", Height="20", LayoutGap="8", AlignInContainer="AlignInContainer.Stretch")


def stat_tile(p, key, label, value, color=f"{N}.Slate900", hint=None, **props):
    """KPI tile: caption, big value, optional hint line. value and hint are formulas."""
    k = _key(key)
    kids = [LBL(f"lbl{p}Stat{k}Label", f'"{label.upper()}"', 9, f"{N}.Slate500", "Semibold", Height="18",
                FillPortions="0"),
            LBL(f"lbl{p}Stat{k}Value", value, 22, color, "Semibold", Height="34", FillPortions="0")]
    if hint:
        kids.append(LBL(f"lbl{p}Stat{k}Hint", hint, 9, f"{N}.Slate500", Height="16", FillPortions="0"))
    base = dict(FillPortions="1", LayoutMinWidth="180", Height="Parent.Height", **pad(12, 16), LayoutGap="2",
                LayoutAlignItems="LayoutAlignItems.Stretch")
    base.update(props)
    return CARD(f"con{p}Stat{k}", "Vertical", kids, **base)


# ------------------------------------------------------------------ inputs and buttons
def button(name, text, on_select, primary=False, icon=None, width=120, **props):
    """Primary (filled, app theme colour) or outline button. Disable with DisplayMode=..."""
    return BTN(name, text, on_select, icon, "Primary" if primary else "Outline", width, **props)


def iconbutton(name, icon, on_select, color=f"{N}.Slate700", size=36, tooltip=None, **props):
    """Icon-only button: a bordered container with a ModernIcon carrying the OnSelect
    (a ModernButton keeps a ~96px minimum width and gets its border cut)."""
    inner = ICON(f"ico{name[3:]}", icon, color, size - 4, OnSelect=on_select, Tooltip=tooltip, **pad(7),
                 AlignInContainer="AlignInContainer.Center")
    base = dict(Fill=f"{N}.White", BorderColor=f"{N}.Slate300", BorderThickness="1", **radius(4),
                FillPortions="0", Width=str(size), Height=str(size), LayoutJustifyContent="LayoutJustifyContent.Center",
                AlignInContainer="AlignInContainer.Center")
    base.update(props)
    return H(name, [inner], **base)


def select_box(p, key, label, var, value, sublabel=None, width=140, **props):
    """Selectable option card (rating, priority, plan). Selected = Tint fill + 2px Primary border.
    Containers have no OnSelect, so every label carries it."""
    k = _key(key)
    active = f"{var} = {value}"
    sel = f"UpdateContext({{{var}: {value}}})"
    kids = [LBL(f"lbl{p}Opt{k}", f'"{label}"', 11, f"If({active}, {B}.Darker, {N}.Slate900)", "Semibold",
                Height="20", FillPortions="0", OnSelect=sel)]
    if sublabel:
        kids.append(LBL(f"lbl{p}Opt{k}Sub", f'"{sublabel}"', 9, f"{N}.Slate500", Height="16", FillPortions="0",
                        OnSelect=sel))
    base = dict(Fill=f"If({active}, {B}.Tint, {N}.White)", BorderColor=f"If({active}, {B}.Primary, {N}.Slate200)",
                BorderThickness=f"If({active}, 2, 1)", **radius(8), **pad(10, 12), FillPortions="0",
                Width=str(width), Height="64" if sublabel else "44", LayoutGap="2",
                LayoutJustifyContent="LayoutJustifyContent.Center")
    base.update(props)
    return V(f"con{p}Opt{k}", kids, **base)


# ------------------------------------------------------------------ tables
def header_cell(p, key, label, fill_portions=1, min_width=100, visible=None, height="Parent.Height", **props):
    """Header label of a table column. Use the same fill_portions/min_width/visible for the row cell."""
    return LBL(f"lbl{p}Head{_key(key)}", f'"{label.upper()}"', 9, f"{N}.Slate500", "Semibold",
               FillPortions=str(fill_portions), LayoutMinWidth=str(min_width), Width=str(min_width), Height=height,
               Visible=visible, **props)


def col(fill_portions, min_width, visible=None, height="Parent.Height"):
    """Layout properties for a row cell that must line up with header_cell(...)."""
    return dict(FillPortions=str(fill_portions), LayoutMinWidth=str(min_width), Width=str(min_width), Height=height,
                Visible=visible)


def row_divider(name):
    """1px divider at the bottom of a gallery template (gallery children are absolutely positioned)."""
    return RECT(name, f"{N}.Slate200", X="0", Y="Parent.TemplateHeight - 1", Width="Parent.TemplateWidth",
                Height="1")


def row_open_button(name, on_select, accessible_label='"Open"'):
    """Transparent full-size button over a gallery row that opens the item. Put it after the row container so it
    sits on top; icons that must stay clickable go after it."""
    return BTN(name, '""', on_select, None, "Transparent", 0, X="0", Y="0", Width="Parent.TemplateWidth",
               Height="Parent.TemplateHeight - 1", AccessibleLabel=accessible_label, FillPortions=None,
               AlignInContainer=None)


def empty_state(name, text, on_select=None, **props):
    """Italic grey message, centred, 80 high; clicking it can reset filters."""
    return LBL(name, text, 12, f"{N}.Slate500", Italic="true", Align="Align.Center", Height="80", FillPortions="0",
               AlignInContainer="AlignInContainer.Stretch", OnSelect=on_select, **props)


# ------------------------------------------------------------------ action bar
def action_bar(p, buttons, hint=None, hint_ok=None, **props):
    """Fixed bar at the bottom (64 high) with a 1px divider above: hint on the left, buttons on the right.
    hint: formula saying what is missing; hint_ok: formula true when everything is valid (hint turns green)."""
    kids = []
    if hint:
        kids.append(LBL(f"lbl{p}Hint", hint, 10, f"If({hint_ok}, CustomColors.Global.Success.Dark, {N}.Slate600)"
                        if hint_ok else f"{N}.Slate600", FillPortions="1", Height="Parent.Height"))
    else:
        kids.append(AL(f"con{p}ActSpacer", "Horizontal", [], FillPortions="1", Height="Parent.Height"))
    kids += buttons
    bar = H(f"con{p}Actions", kids, Fill=f"{N}.White", FillPortions="0", Height="64", **pad(0, 20), LayoutGap="12")
    bar.set(**props)
    return V(f"con{p}ActionArea", [RECT(f"rec{p}ActionLine", f"{N}.Slate200", Height="1", FillPortions="0"), bar],
             FillPortions="0", Height="65")


__all__ = ["H", "V", "root", "panel", "topbar", "chip", "pill", "status_pill", "fieldlabel", "textblock", "kv",
           "bar_row", "stat_tile", "button", "iconbutton", "select_box", "header_cell", "col", "row_divider",
           "row_open_button", "empty_state", "action_bar", "AL", "ML", "CARD", "LBL", "ICON", "BTN", "RECT", "Node",
           "pad", "radius", "TRANSPARENT", "N", "B"]
