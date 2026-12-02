# Expression pitfalls

The bugs that make generated flows fail at save time or, worse, at run time.
Each one shows the broken form and the fix. `scripts/lint_flow.mjs` catches the ones
marked **(linted)**.

## References and syntax

| Problem | Broken | Fixed |
|---|---|---|
| Spaces in action references **(linted)** | `body('Get open orders')` | `body('Get_open_orders')` |
| `@{...}` turns arrays into text **(linted)** | `"foreach": "@{body('Get_open_orders')?['value']}"` | `"foreach": "@body('Get_open_orders')?['value']"` |
| Null-unsafe property access **(linted)** | `triggerBody()['email']` | `triggerBody()?['email']` |
| Invented functions **(linted)** | `toUpperCase(x)`, `includes(a, b)`, `now()` | `toUpper(x)`, `contains(a, b)`, `utcNow()` |
| Unbalanced brackets **(linted)** | `concat('a', body('X')` | `concat('a', body('X'))` |
| Wrong loop in nested loops **(linted)** | `item()?['Id']` meant for the outer loop | `items('For_each_order')?['Id']` |
| Quote inside a string | `'it's'` | `'it''s'` (double the quote) |
| Literal `@` at the start of a value | `"@channel"` | `"@@channel"` |
| New line in text | `'\n'` | `decodeUriComponent('%0A')` |

A string value that starts with `@` is a whole expression and keeps its type
(array, object, number). `@{...}` inside a string always produces text. Use
`@{...}` only to build text.

## Empty and missing values

- `first()` on an empty array returns null; follow it with `?['x']`, not
  `['x']`.
- `length(null)` fails. Use `length(coalesce(body('X')?['value'], json('[]')))`.
- `empty()` is true for null, `''`, `[]` and `{}`.
- An empty array is `json('[]')`. `createArray()` with no arguments fails at run time **(linted)**.
- `equals('1', 1)` is false. Convert first with `int()` or `string()`.
- Text comparisons are case-sensitive: `equals(toLower(a), toLower(b))`.
- Parse JSON fails when a field is null and the schema says `"type": "string"`.
  Use `"type": ["string", "null"]` for anything optional.

## Dates and time zones

- `utcNow()` is UTC. Convert for display only:
  `convertFromUtc(utcNow(), 'W. Europe Standard Time', 'dd.MM.yyyy HH:mm')`
  **(linted)**.
- Format strings are case-sensitive: `MM` is month, `mm` is minutes, `HH` is
  24-hour, `hh` is 12-hour.
- SharePoint date-only columns come back as UTC. A date entered as
  10.11.2026 in Oslo arrives as `2026-11-09T23:00:00Z`. Convert to
  `W. Europe Standard Time` before you take the date part, or the date is a
  day early.
- Recurrence triggers take a `timeZone` (`W. Europe Standard Time`) so 07:00
  stays 07:00 across daylight saving.
- OData date filters need ISO format: `Created ge '2026-11-01T00:00:00Z'`.

## SharePoint

- Results are in `outputs('Get_items')?['body/value']` (same as
  `body('Get_items')?['value']`).
- Choice column: `item()?['Status']?['Value']` (in action parameters `item/Status/Value`). Person column:
  `item()?['Owner']?['Email']`; to set one, use `item/Owner/Claims` with
  `i:0#.f|membership|<email>`. Lookup: `item()?['Customer']?['Value']` and
  `?['Id']`. Multi-select columns are arrays.
- Filter on a choice column with the value: `Status eq 'Open'`. Filter on a
  person column with `Owner/EMail eq 'x@y.no'` (capital M in `EMail`).
- Use internal column names (`OrderNo` or `field_3`), not display names. Get
  them from `get_operation_details` or `resolve_params`.
- `Get items` returns 100 rows unless you set `$top` or pagination
  **(linted)**.

## Dataverse

- Results are in `outputs('List_rows')?['body/value']`.
- Choice columns hold integers. Read the label with
  `item()?['abc_status@OData.Community.Display.V1.FormattedValue']`.
- Lookup values are set as `<entity set name>(<guid>)`, for example
  `accounts(00000000-0000-0000-0000-000000000000)`. Use the plural entity
  set name and take the parameter key from `get_operation_details` (do not
  invent an `@odata.bind` key; Microsoft's validator rejects it).
- Read a lookup's ID with `item()?['_cb_customer_value']`.
- Always set `$select` **(linted)**.

## Errors inside Try / Catch

- `result('Try')` only lists actions directly inside `Try`. A failure deep
  inside a condition or loop shows on the parent as `ActionFailed`, so read
  the message with
  `coalesce(first(body('Get_failed_actions'))?['error']?['message'], first(body('Get_failed_actions'))?['outputs']?['body']?['error']?['message'], 'See the run for details')`.
- `actions('Catch')?['status']` tells you, in Finally, whether Catch ran
  (`Skipped` means Try succeeded).
