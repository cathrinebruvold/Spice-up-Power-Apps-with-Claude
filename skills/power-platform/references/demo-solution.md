# Cath's demo solution: CustomPageDEMO

Her own conference and custom page demo solution. Use it when she works on it, or as an example
to copy from. Not a default for other solutions.

- **Publisher**: CB, prefix `cb`, choice value prefix `12143` (some components use `nckr`, from a co-presented demo)
- **Tables**: `cb_agenda`, `cb_attendeesession`, `cb_Feedback`, `cb_invoice`, `cb_SessionPDFs`, `cb_sessions`, `nckr_CustomPageDemo`
- **Canvas apps / custom pages**: conference landing page, winery landing page, collab days page, side pane, side pane with dialog, side pane with PDF, modern landing page, shipping landing page, MDA command library (`cb_mdacustompagesdefaultcommandlibrary_xxxxx`)
- **Model-driven apps**: Conference Application (`cb_MDACustompages`), Vibes (`cb_Vibes`), Lord of the Custom Pages (`nckr_LordoftheCustomPages`)
- **Flows**: SetTargetPosition (classic XAML workflow), PDF - Convert file to Base64 (cloud flow, called from canvas apps that show or email PDFs)

Solution zip layout, for reading an export:

```
solution.xml          manifest: UniqueName, Version, Publisher, RootComponents
customizations.xml    tables, forms, views, relationships
[Content_Types].xml   MIME types
CanvasApps/           .msapp files + _AdditionalUris*_identity.json + background images
Workflows/            .xaml (classic workflows) or .json (cloud flows)
WebResources/         SVGs, PNGs, JS
```

Calling the PDF flow from an app:

```powerfx
// Run the flow and keep the base64 string it returns
Set(gvBase64, 'PDF - Convert file to Base64'.Run(gvFile).base64string)
```
