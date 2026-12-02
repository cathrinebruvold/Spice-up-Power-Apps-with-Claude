"""Core helpers that build Power Apps pa.yaml (auto layout, Fluent look) from Python.

Every property value is a Power Fx formula WITHOUT the leading '='. The emitter adds '=' and writes a
|- block when the formula has a newline, ':' or '#' (single-line formulas may not contain them).

    from lib import AL, LBL, emit_screen, write_screen
    root = AL("conHRoot", "Vertical", [LBL("lblHTitle", '"Hello"', 20)], Width="Parent.Width", Height="Parent.Height")
    write_screen("app-yaml/ScreenHome.pa.yaml", "ScreenHome", {"Fill": "CustomColors.Background.Default"}, [root])

Component builders (top bar, chips, pills, tables, ...) live in parts.py and are built from these.
"""
import os

TRANSPARENT = "RGBA(0,0,0,0)"
N = "CustomColors.Neutral"
B = "CustomColors.Brand"
# Properties that only exist on children of an AutoLayout container; emit_screen drops them elsewhere.
LAYOUT_CHILD = {"FillPortions", "AlignInContainer", "LayoutMinWidth", "LayoutMinHeight", "LayoutMaxWidth", "LayoutMaxHeight"}


class Node:
    """One control: name, control type, optional variant, properties (formulas without '=') and children."""

    def __init__(self, name, control, props, children=None, variant=None):
        self.name, self.control, self.variant = name, control, variant
        self.props = {k: str(v) for k, v in props.items() if v is not None}
        self.children = list(children or [])

    @property
    def is_auto(self):
        return self.control == "GroupContainer" and self.variant == "AutoLayout"

    def set(self, **props):
        """Add or override properties after creation. Returns the node, so calls can be chained."""
        self.props.update({k: str(v) for k, v in props.items() if v is not None})
        return self


def C(name, control, children=None, variant=None, **props):
    """Any control by type name, for controls without their own helper (ModernTextInput, ModernDropdown, ...)."""
    return Node(name, control, props, children, variant)


def radius(r):
    return {f"Radius{c}": str(r) for c in ("TopLeft", "TopRight", "BottomLeft", "BottomRight")}


def pad(t, r=None, b=None, l=None):
    """CSS order: pad(8) all sides, pad(8, 16) vertical/horizontal, pad(t, r, b, l)."""
    r = t if r is None else r
    b = t if b is None else b
    l = r if l is None else l
    return {"PaddingTop": str(t), "PaddingRight": str(r), "PaddingBottom": str(b), "PaddingLeft": str(l)}


def AL(name, direction="Vertical", children=None, **props):
    """Auto layout container. Fixed size: FillPortions='0' + Width/Height. No minimum size unless you set one."""
    base = {"DropShadow": "DropShadow.None", "Fill": TRANSPARENT,
            "LayoutDirection": f"LayoutDirection.{direction}",
            "LayoutMinWidth": "0", "LayoutMinHeight": "0"}
    base.update(props)
    return Node(name, "GroupContainer", base, children, "AutoLayout")


def ML(name, children=None, **props):
    """Manual layout container: children use X/Y/Width/Height (overlays, badges)."""
    base = {"DropShadow": "DropShadow.None", "Fill": TRANSPARENT}
    base.update(props)
    return Node(name, "GroupContainer", base, children, "ManualLayout")


def CARD(name, direction="Vertical", children=None, **props):
    """White card: 1px Slate200 border, radius 8, no shadow."""
    base = {"Fill": "CustomColors.Semantic.SurfaceDefault", "BorderColor": f"{N}.Slate200",
            "BorderThickness": "1", **radius(8)}
    base.update(props)
    return AL(name, direction, children, **base)


def LBL(name, text, size=10, color=f"{N}.Slate900", weight=None, **props):
    """Classic Label with Segoe UI, no padding, no minimum size, no wrapping. text is a formula: '"Hello"'."""
    base = {"Text": text, "Font": "Font.'Segoe UI'", "Size": str(size), "Color": color,
            "FontWeight": f"FontWeight.{weight}" if weight else None,
            **pad(0), "LayoutMinWidth": "0", "LayoutMinHeight": "0", "Wrap": "false"}
    base.update(props)
    return Node(name, "Label", base)


def ICON(name, icon, color=f"{N}.Slate500", size=20, **props):
    """ModernIcon. icon is a Fluent icon name ("ChevronRight") or a formula (If(...), Switch(...))."""
    base = {"Icon": f'"{icon}"' if not icon.startswith(("If(", "Switch(", '"')) else icon,
            "IconColor": color, "Fill": TRANSPARENT, "Width": str(size), "Height": str(size),
            "FillPortions": "0", **pad(2)}
    base.update(props)
    return Node(name, "ModernIcon", base)


def BTN(name, text, on_select, icon=None, appearance="Outline", width=120, **props):
    """ModernButton. appearance: Primary (takes the app theme colour), Outline, Transparent. No Fill property."""
    base = {"Text": text, "OnSelect": on_select, "Icon": f'"{icon}"' if icon else None,
            "Appearance": f"ButtonAppearance.{appearance}" if appearance else None,
            "Height": "36", "Width": str(width), "FillPortions": "0", "AlignInContainer": "AlignInContainer.Center",
            **radius(4)}
    base.update(props)
    return Node(name, "ModernButton", base)


def RECT(name, fill=f"{N}.Slate200", **props):
    """Rectangle (lines, dividers, bars). X, Y and Width are always set: the template's rectangle is a gallery
    divider, so without them a new one outside a gallery gets Parent.TemplateWidth/TemplateHeight."""
    base = {"Fill": fill, "X": "0", "Y": "0", "Width": "Parent.Width"}
    base.update(props)
    return Node(name, "Rectangle", base)


# ---------------------------------------------------------------- emitter
def _needs_block(v):
    return "\n" in v or ":" in v or "#" in v


def _emit_value(key, v, ind):
    if _needs_block(v):
        lines = [f"{ind}{key}: |-"]
        for i, line in enumerate(v.split("\n")):
            text = ("=" if i == 0 else "") + line
            lines.append(f"{ind}  {text}".rstrip() if text else "")
        return lines
    return [f"{ind}{key}: ={v}"]


def emit_node(node, ind, parent_auto):
    out = [f"{ind}- {node.name}:", f"{ind}    Control: {node.control}"]
    if node.variant:
        out.append(f"{ind}    Variant: {node.variant}")
    props = {k: v for k, v in node.props.items() if parent_auto or k not in LAYOUT_CHILD}
    if props:
        out.append(f"{ind}    Properties:")
        for k in sorted(props):
            out += _emit_value(k, props[k], ind + "      ")
    if node.children:
        out.append(f"{ind}    Children:")
        for c in node.children:
            out += emit_node(c, ind + "      ", node.is_auto)
    return out


def emit_screen(name, screen_props, children):
    """Return a full Screen*.pa.yaml as text."""
    out = ["Screens:", f"  {name}:", "    Properties:"]
    for k in sorted(screen_props):
        out += _emit_value(k, screen_props[k], "      ")
    out.append("    Children:")
    for c in children:
        out += emit_node(c, "      ", False)
    return "\n".join(out) + "\n"


def emit_app(formulas, start_screen=None, on_start=None):
    """Return App.pa.yaml as text. formulas is the App.Formulas text (named formulas, UDFs)."""
    props = {"Formulas": formulas.strip()}
    if start_screen:
        props["StartScreen"] = start_screen
    if on_start:
        props["OnStart"] = on_start.strip()
    out = ["App:", "  Properties:"]
    for k in sorted(props):
        out += _emit_value(k, props[k], "    ")
    return "\n".join(out) + "\n"


def write_screen(path, name, screen_props, children):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    names = list(all_names(children))
    dup = sorted({n for n in names if names.count(n) > 1})
    if dup:
        raise ValueError(f"duplicate control names in {name}: {', '.join(dup)}")
    with open(path, "w", encoding="utf-8") as f:
        f.write(emit_screen(name, screen_props, children))


def write_app(path, formulas, start_screen=None, on_start=None):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(emit_app(formulas, start_screen, on_start))


def all_names(nodes):
    for n in nodes:
        yield n.name
        yield from all_names(n.children)
