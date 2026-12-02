---
name: "power-platform"
description: "Shapes and ships Power Platform solutions: publisher and prefix, Dataverse tables, columns, choices and relationships, model-driven apps and custom page registration, Power Automate cloud flows, environment variables and connection references, and solution packaging and import with pac. Use whenever Cath designs a data model, plans what goes in a solution, writes or fixes a flow or flow JSON, sets up a model-driven app, sitemap or command bar, or exports, packs, versions or imports a solution, and whenever she builds, lints, tests or reviews a flow, including in VS Code with Microsoft's power-automate plugin (use this instead of its build-flow or create-flow), even if she only says \"what tables do I need\", \"make a flow that...\" or \"the import fails\". Not for building or editing canvas app or custom page screens (use modern-power-apps), and not for Copilot Studio agents or tenant governance."
---

# Power Platform solutions

Cath is an experienced Power Platform architect and MVP. Treat her as the senior person in the
room: propose a concrete structure, flag trade-offs and what must be done in the maker portal, and
skip the basics.

Works with:
- `customer-safe`: before reading any client export, unpacked solution or flow JSON, run the scan and work only in the `.safe` copy.
- `dev-project-folders`: unpacked solutions, flow definitions and scripts live in `~/Projects/<Customer|Work|Private>/<project>/`. For a new project it asks which of the three.
- `modern-power-apps`: owns every canvas app and custom page screen (YAML, .msapp, packing an app). When a request covers both the solution and its screens, ask one combined round of questions, not two.

## How to work

1. **Understand the solution shape**: which tables, apps (model-driven, canvas, custom pages), flows and environments. Ask only what the request leaves open.
2. **Publisher and prefix: always ask.** Never assume one, not even `cb`. Client work uses the client's publisher; Cath's own demos usually use `cb` (see `references/demo-solution.md`), but she says so. Ask whether the publisher already exists, and for a new one the choice value prefix (5 digits).
3. **Propose before generating**: table schema (columns, types, choices, relationships), flow trigger and steps, MDA navigation. Confirm, then produce the artefacts.
4. **Generate**: for a new project, one solution zip to import (see *One zip to import*); for changes to an existing solution, solution XML snippets, flow JSON or an action-by-action description, sitemap and form changes.
5. **Say what needs the portal**: be explicit about what Cath must do in make.powerapps.com, the Power Automate designer or the admin centre (list below).
6. **Close with ALM**: which solution it goes in, the version bump, and the export or import command.

## Language and naming

English for table and column names and display names, choice values, app and screen names and anything in code, even for Norwegian clients. Labels shown to end users can be in the client's language.

| Component | Pattern | Example |
|---|---|---|
| Table (logical) | `<prefix>_tablename` | `cb_session` |
| Column (logical) | `<prefix>_columnname` | `cb_sessiontitle` |
| Canvas app / custom page | `<prefix>_appname_xxxxx` (generated) | `cb_conferencelandingpage_b62ec` |
| Cloud flow | Display name in title case, verb first | `PDF - Convert file to Base64` |
| Model-driven app | `<prefix>_AppName` | `cb_ConferenceApp` |
| Web resource | `<prefix>_path/filename.ext` | `cb_entityicon/svg/ring.svg` |
| Environment variable | `<prefix>_AreaName` | `cb_SharePointSiteUrl` |

## Dataverse

- Singular table names (`cb_session`), plural display names set explicitly.
- Choices as global choices when more than one table uses them; option values start at the publisher's choice prefix x 10000.
- Primary name column carries the human-readable name; don't add a second "Name" column.
- Lookups: name the column after the target (`cb_sessionid` on attendee), set the cascade behaviour on purpose (restrict delete for reference data, cascade for owned children).
- Index-friendly filters in apps: `StartsWith` and equality on columns the app filters on.
- A creation script (Web API or PnP) is covered in `modern-power-apps` (`references/data-scripts.md`) when an app goes with it.

## Model-driven apps and custom pages

- Custom pages are canvas apps with `type="300"` in `solution.xml` RootComponents. They are added to an MDA in App Designer > Pages and opened from the sitemap, a command (`Xrm.Navigation.navigateTo` with `pageType: "custom"`), or as a side pane or dialog.
- Typical patterns Cath uses: a full-screen landing page as the app's home, a side pane (about 340 px wide) showing related records or a PDF, a dialog variant with an overlay, and a command library page that hosts command bar Power Fx.
- Screen design belongs to `modern-power-apps`.

## Power Automate

Every flow follows `references/flow-standards.md`. Read it before writing or changing flow JSON; `references/reference-flow.json` shows the whole standard in one working flow. The rules that break things most often:

- **Try, Catch and Finally scopes.** Catch runs after Failed and TimedOut, finds the failed action with `result('Try')` and alerts with the run URL. Terminate (Failed) goes at the end of Finally, never in Catch, or Finally never runs.
- **Check the connector policy before building.** Ask which connectors the target environment allows (DLP data policies and, in managed environments, advanced connector policies). A blocked connector only shows up when the flow is saved or turned on, after import, as status 442 "Request blocked due to data loss prevention (DLP) or advanced connector policies (ACP)". Approvals, HTTP and premium connectors are the usual suspects; offer an allowed alternative (Outlook *Send email with options* instead of Approvals) when one is blocked.
- **Plain verb + noun action names**, never defaults like `Compose` or `Apply to each`. Expressions use the underscore form (`body('Get_open_orders')`).
- **Notes on actions and triggers: max 260 characters.** A longer note breaks the flow on save or import.
- **Empty array:** `json('[]')`. `createArray()` with no arguments fails at run time.
- **SharePoint columns in flow JSON:** choice values use `/Value` (`item/Status/Value`), person columns `/Claims` (`i:0#.f|membership|<email>`), lookups `/Id`. More in `references/expression-pitfalls.md`.
- **Flows called from an app** use the trigger *When Power Apps calls a flow (V2)* and return results with *Respond to a Power App or flow*; return JSON as text and parse it in the app.
- **Re-imports update, never duplicate:** keep each flow's workflow ID the same between versions and bump the solution version.
- **Environment variables and connection references** for every site, list, URL, team, channel, address and connection, so the solution moves between environments without edits. No secrets in default values; use Key Vault-backed secret variables.

**Lint every definition before handing it over or creating it.** From this skill's folder:

```bash
# Prints errors, warnings and info with a fix for each; exit code 1 when there are errors
node scripts/lint_flow.mjs <path>/<flow-name>.json
```

It catches what the designer and Microsoft's `validate_flow` let through: invented functions, references with spaces, `item()` outside loops, `runAfter` across scopes, parallel loops writing variables, null-unsafe access, hard-coded URLs, IDs and emails, missing Try/Catch, default names, long notes. Fix every error; keep a warning only with a stated reason. When a flow fails in a way it should have caught, add a small fixture to `scripts/tests/fixtures/`, add the rule and run `node scripts/tests/run_tests.mjs`.

**How to deliver a flow:**
- **With FlowAgent tools** (VS Code or Claude Code with Microsoft's power-automate plugin): follow `references/flow-build-loop.md`. It builds in dev, test-runs and fixes up to three rounds, and also covers reviewing an existing flow.
- **Without them** (Claude app): deliver the flow inside the project's solution zip (*One zip to import*), or as JSON for an existing solution, always linted first.

## One zip to import (default for new projects)

Cath starts a project without running anything in a terminal or VS Code. Every new build is delivered as **one unmanaged solution zip** that she imports in make.powerapps.com (Solutions > Import solution). Scripts (Web API, PnP, pac) are only for when she asks for them. Read `references/solution-zip.md` before the first build in a session.

1. Agree the solution shape as usual: publisher, tables, flows, environment variables, connection references.
2. Write `solution.json` in the project folder. It lists the solution, publisher, tables, flows, connection references and environment variables, plus `appZip` when there's a canvas app. The format is at the top of `scripts/build_solution_zip.py`.
3. Write and lint each flow definition (`flows/<name>.json`). Give each flow a fixed GUID in `solution.json`, so a re-import updates the same flow.
4. For a canvas app, `modern-power-apps` packs it first into an app-only zip (`build/<Solution>_app.zip`), with the **same** solution unique name, publisher and prefix.
5. Build: `python3 scripts/build_solution_zip.py <project>/solution.json <project>/solution/<Solution>_<version>.zip`. Fix everything listed under NOT BUILT.
6. Hand over the zip and these steps:
   - Import it. In the wizard, pick a connection for every connection reference and fill in the environment variables. Flows arrive **switched on**, so a missing connection fails the import.
   - In Studio, add the flows and tables as data sources (a built app can't carry them), then run App checker.

The zip can hold tables with text, multiline text, local choice, date and date-time columns, cloud flows, connection references, environment variables and one canvas app. It can't hold yet: lookups between custom tables, number, decimal, yes/no and global choice columns, forms, views or model-driven apps. When a project needs one of these, say so before building. Offer to add it in the portal after import, or to extend the template from a real export (see the reference). Bump the version in `solution.json` for every import.

## Things that need the maker portal

- Editing canvas apps and custom pages: Power Apps Studio (or `modern-power-apps` for YAML and .msapp builds)
- Adding a custom page to an MDA: App Designer > Pages / Navigation
- New publisher or environment: Power Platform admin center (a publisher can also be created by script)
- Connection references and environment variable values on import: the import wizard (a connection for every reference, because flows arrive switched on)
- Adding the flows and tables as data sources in Studio after the first import, and sharing apps

## Solution packaging and ALM

- Version format `Major.Minor.Build.Revision` (`1.0.0.1`); bump on every import to another environment.
- Unmanaged in development, managed everywhere else.
- Check `MissingDependencies` in `solution.xml` before deploying; missing dependencies are the most common import failure.
- Source control: `pac solution export` then `pac solution unpack` into `~/Projects/<Customer|Work|Private>/<project>/solution/`; `pac solution pack` to rebuild. Commit only unpacked source, not zips.
- Deployment settings files for connection references and environment variables per environment.
- When an import fails: read the error's component and dependency, check the publisher prefix matches, then missing dependencies, then managed/unmanaged layering.

## Reference

- `references/flow-standards.md`: the flow design standard. Read before writing or changing flow JSON.
- `references/reference-flow.json`: one complete flow that follows the standard; copy its shape.
- `references/expression-pitfalls.md`: expression bugs that break generated flows, with fixes.
- `references/flow-build-loop.md`: build, test and review flows with Microsoft's FlowAgent tools.
- `references/demo-solution.md`: Cath's own `CustomPageDEMO` conference solution (tables, apps, flows), for when she works on that solution or wants an example to copy from.
- `scripts/lint_flow.mjs`: the flow linter; `scripts/tests/run_tests.mjs` tests it.
- `references/solution-zip.md`: what the importable zip holds, what's tested, what breaks an import, how to add a column type.
- `scripts/build_solution_zip.py` with `assets/solution-template/`: builds the zip from `solution.json`.
