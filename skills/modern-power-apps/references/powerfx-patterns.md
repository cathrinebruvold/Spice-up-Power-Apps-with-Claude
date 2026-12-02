# Power Fx and control patterns

Patterns that come up in most apps, and the traps behind them.

## Variables and navigation

```
Set(gvName, value)                        // global
UpdateContext({locName: value})           // screen only
Navigate(Screen, ScreenTransition.Fade, {locX: value})
```

A context variable only exists if some `Navigate` to that screen passes it (otherwise "name isn't
valid"). When several entry points lead to a screen, use a global `Set()`.

## Collections

A collection's schema is the union of every place that fills it, so keep column names and types
identical everywhere it is filled.

## JSON from flows

```
Set(obj, ParseJSON(flowResult.json))
ForAll(Table(ParseJSON(s)) As r, {id: Text(r.Value.id), amount: Value(r.Value.amount)})
LookUp(Table(ParseJSON(s)), Text(ThisRecord.Value.id) = varId).Value
```

Use `Value(untyped)` for numbers, not `Value(Text(x))`: that breaks on the decimal comma in nb-NO.

## Strings

`Coalesce(a, b)` also skips `""`. `Char(10)` is a line break.

Ellipsis when text is wider than its column, full text in the tooltip:

```yaml
Text: |-
  =With({_t: Text(ThisItem.'Vendor Name'), _n: RoundDown((Self.Width - Self.PaddingLeft - Self.PaddingRight) / 7, 0)}, If(Len(_t) > _n, Left(_t, Max(_n - 1, 1)) & "…", _t))
Tooltip: =Text(ThisItem.'Vendor Name')
```

## Dataverse delegation

- `StartsWith(col, txt)` delegates; `txt in col` does not.
- `!IsBlank(col)` and `col >= Coalesce(datePicker.SelectedDate, Date(2000,1,1))` delegate.
- Newest rows: `FirstN(SortByColumns(Filter(...), "x_modifiedon", SortOrder.Descending), 2000)`. Ascending plus `FirstN` loads the oldest. Set the data row limit to 2000.

## Galleries

- Highlight the selected row with a stable id (`ThisItem.x_id = gvSelected.x_id`), not `ThisItem.IsSelected` combined with another condition.
- `Select()` of a control outside the gallery from a button inside a row is unreliable: put the logic inline.

## Files, PDF and download

- `Download()` and `Launch()` need an http(s) URL; a data URI is rejected ("The URL passed to the function is not valid"). A real download needs a URL (SAS link or a SharePoint copy).
- `"data:application/pdf;base64," & base64` works as `PDFViewer.Document` and `Image.Image`.
- `PDFViewer` can't be inside a container. Place it at screen level over a placeholder container:

```yaml
- pdfViewer:
    Control: PDFViewer@2.5.0
    Properties:
      Document: =gvFileUri
      Visible: =gvShowPdf && !IsBlank(gvFileUri)
      X: =conMain.X + conBody.X + conPdfArea.X
      Y: =conMain.Y + conBody.Y + conPdfArea.Y
      Width: =conPdfArea.Width
      Height: =conPdfArea.Height
```

## HtmlViewer

Inline styles only: no classes, IDs or `<style>` blocks. Glass card filling its parent:

```yaml
HtmlText: |-
  =$"<div style='
    background: rgba(255,255,255,0.55);
    border-radius: 16px;
    box-shadow: 0 4px 4px rgba(0,0,0,0.1);
    backdrop-filter: blur(5px);
    -webkit-backdrop-filter: blur(5px);
    border: 1px solid rgba(255,255,255,0.3);
    position: absolute; inset: 0;
    width: 100%; height: 100%;
    box-sizing: border-box;
    overflow: hidden;
  '>"
Height: =Parent.Height
Width: =Parent.Width
```

## Colour helpers

`RGBA(r, g, b, a)`, `ColorValue("#hex")`, `ColorFade(color, -20%)`.
