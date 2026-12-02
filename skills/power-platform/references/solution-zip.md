# One solution zip to import

How `scripts/build_solution_zip.py` builds the zip the user imports in make.powerapps.com, what it can hold, and how to add what it can't hold yet.

## Why a zip

the user wants to start a project without running anything in a terminal or VS Code. A solution zip is the one artefact the maker portal takes as it is: Solutions > Import solution. The import wizard asks for a connection for each connection reference and a value for each environment variable. After that, the only manual steps are the ones the platform can't do from a file: add the flows and tables as data sources in Studio, run App checker, share the app.

## What's tested

Imported successfully on 24 November 2026 (a test app, InventoryManager 1.0.0.2):

| Component | How it's written |
|---|---|
| Table with text, multiline text and local choice columns | `assets/solution-template/entity.xml` + `columns/*.xml`. Taken from a real export, so it carries all the system columns (owner, created/modified by, status) and the six system relationships in `relationships.xml` |
| Cloud flows | `Workflows/<Name>-<GUID>.json` with `properties.connectionReferences` + `definition`, and a `<Workflow>` entry in customizations.xml (Category 5, imported switched on) |
| Connection references | `<connectionreferences>` in customizations.xml. Not root components, which matches real exports |
| Environment variable (String) | `environmentvariabledefinitions/<schema>/environmentvariabledefinition.xml`, root component type 380. No value in the zip, so the wizard asks for one |
| Canvas app | The app part comes from `modern-power-apps` `pack_solution.py` (`appZip`) |

Not imported yet, so it's untested. Say so when a project uses them:
- Date-only and date-time columns. The XML shape comes from a real export, but no import has used it yet.
- Number, Boolean and JSON environment variables. Only the type code differs from String.
- A solution without an app (`appZip` left out). It uses `assets/solution-template/solution.xml` and `customizations.xml`, taken from the tested zip.

## What it can't hold yet

- Lookups and relationships between custom tables
- Whole number, decimal, currency, yes/no and file/image columns
- Global choices (choice columns are local to their table)
- Forms, views, model-driven apps, site maps, security roles
- Custom pages registered in a model-driven app
- SharePoint lists (these can never go in a solution)

When a project needs one of these, say so before building. Offer to add it in the maker portal after the import (a few clicks for one column), or extend the template as described below. Don't guess XML for a component type no real export has shown.

## Things that break an import

- **Flows arrive switched on**, so a connection reference without a connection fails the import. In the wizard, pick a connection for every one.
- **The publisher** in the zip must have the same unique name and prefix as the one already in the environment, or the import creates a second publisher.
- **Choice values** must start with the publisher's option value prefix (prefix 10000 gives 100000000, 100000001, ...). The script checks this.
- **Versions**: bump the version in `solution.json` for every import to the same environment.
- **Flow IDs** stay fixed between versions (a GUID per flow in `solution.json`), so an import updates the flow instead of making a copy.

## Extending the template with a new column type

1. In a dev environment, add a column of that type to any table in an unmanaged solution, then export the solution.
2. Open `customizations.xml` in the zip (or `pac solution unpack` it) and copy that column's `<attribute PhysicalName="...">...</attribute>` block.
3. Save it as `assets/solution-template/columns/<type>.xml`. Replace the logical name with `{{LOGICAL}}`, the display name and description with `{{LABEL}}` and `{{DESCRIPTION}}`, and `<RequiredLevel>` with `{{REQUIRED}}`. Add a placeholder for any value that varies (for example `{{MINVALUE}}`).
4. Add the type to the column loop in `scripts/build_solution_zip.py` and to the docstring.
5. Test-import one small solution with it, then move it from "untested" to "what's tested" above.

A lookup also needs an `<EntityRelationship>` (OneToMany, the referencing attribute, and the cascade settings chosen on purpose). Copy that from the same export.
