# Data scripts (SharePoint or Dataverse)

Only when chosen in step 0. One PowerShell script per build, named after the solution
(`Create-<SolutionUniqueName>-Lists.ps1` or `-Tables.ps1`), with parameters at the top (site or
environment URL, names) and a comment above each section so Cath can follow and rerun it. The
names in the script are the names the YAML uses. Put it in the project folder (`~/Projects/<Customer|Work|Private>/<project>/data/`).

Both kinds:
- **Rerunnable**: check before creating (`Get-PnPList`/`Get-PnPField`, or a GET on the Dataverse definition) and skip what already exists, so a run that stopped halfway can simply be run again.
- Internal and logical names in English without spaces or æøå; display names in the app's language.
- `$ErrorActionPreference = 'Stop'` and one `Write-Host` line per item created or skipped.
- Optional sample rows behind a `-WithSampleData` switch, matching the dummy tables in App.Formulas, so the app shows the same data before and after the switch.
- No secrets in the script; client ids and URLs are parameters.

## SharePoint (PnP PowerShell)

- `Connect-PnPOnline -Url $SiteUrl -Interactive -ClientId $ClientId`. PnP PowerShell needs the tenant's own Entra app registration, so ask for the client id or keep it as a parameter.
- Lists: `New-PnPList -Title <InternalName> -Url "Lists/<InternalName>" -Template GenericList`, then `Set-PnPList -Title` for the display name, so the URL and internal name stay clean.
- Columns: `Add-PnPField -List -DisplayName -InternalName -Type Text|Note|Number|Currency|DateTime|Boolean|Choice|User -AddToDefaultView` (`-Choices` for choice columns). Lookups, date-only, multi-select and default values via `Add-PnPFieldFromXml` (lookups need the target list's id). Reuse `Title` for the main name column (`Set-PnPField -Identity Title -Values @{Title="..."}`) instead of adding another one.
- Index the columns the app filters and sorts on (`Set-PnPField -Values @{Indexed=$true}`), so delegable filters keep working past 5,000 items.

## Dataverse (PowerShell + Web API)

- Token: `Connect-AzAccount`, then `Get-AzAccessToken -ResourceUrl $EnvUrl` (module Az.Accounts); calls go to `$EnvUrl/api/data/v9.2/`. Put the calls in one helper function that sets the headers (`OData-Version: 4.0`, JSON) and prints the response body on errors.
- **Publisher**: look it up by `uniquename`; if missing, POST `publishers` with `uniquename`, `friendlyname`, `customizationprefix` and `customizationoptionvalueprefix`.
- **Solution**: look it up by `uniquename`; if missing, POST `solutions` with `uniquename`, `friendlyname`, `version` (`1.0.0.0`) and `"publisherid@odata.bind": "/publishers(<id>)"`.
- **Tables, columns, choices, relationships**: POST to `EntityDefinitions`, `EntityDefinitions(LogicalName='<prefix>_<table>')/Attributes`, `GlobalOptionSetDefinitions` and `RelationshipDefinitions`, each with the header `MSCRM.SolutionUniqueName: <SolutionUniqueName>` so everything lands in the solution. Logical names are `<prefix>_<name>` in lower case. A table is created together with its primary name column (`StringAttributeMetadata`, `IsPrimaryName: true`). Every metadata object carries its `@odata.type` and labels as `LocalizedLabels` (LanguageCode 1033, or 1044 if Norwegian is enabled).
- Choices as global choices so tables can share them; option values start at the publisher's choice prefix x 10000 (prefix 10000 gives 100000000, 100000001, ...).
- Finish with POST `PublishAllXml` and print the link to the solution in make.powerapps.com.

## Handing it over

Running the script is step 1 of the delivery. Give:
- the exact command with real parameters, e.g. `pwsh ./Create-<Solution>-Tables.ps1 -EnvUrl https://<org>.crm4.dynamics.com`
- the module it needs (`PnP.PowerShell` or `Az.Accounts`)
- the permissions it needs (site owner, or System Customizer/System Administrator in the environment)
