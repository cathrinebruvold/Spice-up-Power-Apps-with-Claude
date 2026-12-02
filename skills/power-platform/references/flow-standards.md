# Flow design standard

Read this before writing or changing any cloud flow definition. It applies to
new flows and to every edit that adds or moves actions.

`reference-flow.json` (next to this file) is a complete flow that follows every
rule here: copy its shape, not its business logic. `expression-pitfalls.md`
lists the expression bugs that most often break generated flows.

When Microsoft's power-automate plugin is in use, its non-negotiable rules win
on plumbing: validate first, `OpenApiConnection` (never `ApiConnection`),
Embedded connections (never `Invoker`), no `authentication` block on connector
actions. This standard covers design, which that plugin does not.

## 1. Design before JSON

Before generating a definition, write a short outline and confirm it:

| # | Action name | Type / operation | Why |
|---|-------------|------------------|-----|

Add the trigger, the expected data volume (10 rows or 10,000?), the
environment variables and connection references the flow needs, and what
happens when it fails. If the volume or the failure behaviour is unknown, ask.

## 2. Naming

- Actions: plain verb + noun in sentence case: `Get open orders`,
  `Post order summary`, `Check if the work failed`. In the JSON key, spaces
  become underscores (`Get_open_orders`) and expressions always use that form.
- Never keep a default name (`Compose`, `Apply to each`, `Condition`,
  `Get items`, `Send an email (V2)`, anything ending in `_2`). Name the action
  when you create it; renaming later means updating every expression that
  refers to it.
- Under 60 characters, unique across the whole flow.
- The three top-level scopes are called exactly `Try`, `Catch` and `Finally`.
- The flow itself follows the naming table in SKILL.md:
  `<Area> - <Verb> <object>`, for example `PDF - Convert file to Base64`.

## 3. Structure: Try / Catch / Finally

Every flow has this top-level shape, and nothing else at the top level apart
from `Initialize variable` actions (they cannot live inside scopes):

```
Trigger
Initialize variable ...        (only if you need variables)
Try        Scope  runAfter: {}
Catch      Scope  runAfter: { Try: [Failed, TimedOut] }
Finally    Scope  runAfter: { Catch: [Succeeded, Failed, Skipped, TimedOut] }
```

**Catch** contains, in order:
1. `Get failed actions`: Filter array (`Query`) over `@result('Try')` where
   status is `Failed` or `TimedOut`.
2. `Build run link`: Compose with
   `concat('https://make.powerautomate.com/environments/', workflow()?['tags']?['environmentName'], '/flows/', workflow()?['name'], '/runs/', workflow()?['run']?['name'])`
3. `Post failure alert`: Teams `PostMessageToConversation` to the channel in
   the `Alert team ID` / `Alert channel ID` environment variables, with the
   flow name, the failed action, the error message and the run link. Use an
   email to an `Alert email` environment variable when there is no Teams.

`result('Try')` only returns the actions directly inside `Try`. A nested
failure shows on its parent as `ActionFailed`, so read the message with
`coalesce()` over `?['error']?['message']` and
`?['outputs']?['body']?['error']?['message']` (see `reference-flow.json`).

**Finally** holds clean-up and logging, then ends with a condition
`Check if the work failed` (`actions('Catch')?['status']` is not `Skipped`)
containing `Terminate` with `runStatus: Failed`. Never put Terminate inside
Catch: it ends the run on the spot and Finally never runs.

Give every scope a one-line note (the action's `description`). **Notes are
at most 260 characters**; longer notes break the flow on save or import.

## 4. Solution-aware, always

- Every flow lives in a solution, built in a dev environment. Ask for the
  publisher and prefix (SKILL.md, step 2). Never use the Default solution.
- No environment-specific values in actions. These become environment
  variables: SharePoint site URLs, list and library IDs, Teams team and
  channel IDs, email addresses, Dataverse URLs, record IDs, thresholds that
  differ between dev, test and prod.
- Environment variables: display name in sentence case (`Orders site URL`),
  schema name `<prefix>_PascalCase` (`abc_OrdersSiteUrl`). In the definition
  each one is a parameter keyed `"Orders site URL (abc_OrdersSiteUrl)"` with
  `metadata.schemaName`, and actions use
  `@parameters('Orders site URL (abc_OrdersSiteUrl)')`.
- Every flow that alerts needs alert environment variables; reuse the ones
  already in the solution.
- Every connector goes through a connection reference.
- Secrets live in Key Vault-backed secret environment variables, never in a
  default value or the definition.

## 5. Data and performance

- Filter at the source. SharePoint `Get items` gets an OData `$filter` and a
  `$top`; Dataverse `List rows` gets `$select` and `$filter` (or FetchXML).
  SharePoint returns 100 items unless you set `$top` or pagination
  (`runtimeConfiguration.paginationPolicy.minimumItemCount`).
- Prefer data operations to loops: `Select` to reshape, `Filter array` to
  filter, `join()` and `length()` to summarise. Loop only when each item needs
  a connector call.
- Loops that write variables run with concurrency 1. Loops of independent
  connector calls may run in parallel (start at 10, watch for throttling).
- `Do until` always has an explicit `limit` (count and timeout).
- Automated SharePoint or Dataverse triggers get trigger conditions, so the
  flow only runs when it should and never retriggers itself by updating the
  item it was triggered by.
- When a scope grows past about 20 actions, or the same steps appear in two
  flows, move them to a child flow (manual trigger, `Respond to a Power App or
  flow` at the end).

## 6. Expressions

- Always `?['property']`, never `['property']`; wrap anything that may be
  empty in `coalesce()`.
- Empty array: `json('[]')`, never `createArray()` with no arguments.
- `item()` only in a single loop or inside `Select` / `Filter array`; in
  nested loops use `items('Loop name')`.
- Store and compare dates in UTC; convert for display only:
  `convertFromUtc(utcNow(), 'W. Europe Standard Time', 'dd.MM.yyyy HH:mm')`
  (`GMT Standard Time` and `dd/MM/yyyy` for UK audiences). Recurrence
  triggers set `timeZone`.
- Only real Workflow Definition Language functions. When unsure, check
  (`get_expression_help` if FlowAgent is available, otherwise Microsoft Learn).
- Any expression longer than one line in the designer gets a note on its
  action saying in plain words what it does.

## 7. Security

- Secure inputs and outputs
  (`runtimeConfiguration.secureData.properties: ["inputs", "outputs"]`) on
  any action that handles secrets, tokens or personal data.
- HTTP actions authenticate with managed identity or a connection, never a
  token pasted into a header.
- Failure alerts link to the run instead of pasting personal data into a
  wide channel.

## 8. Before handing a flow over

Save the definition as a file and lint it from the skill folder:

```bash
node scripts/lint_flow.mjs <path>/<flow-name>.json
```

Fix every ERROR. Fix every WARNING unless there is a stated reason, and give
that reason when handing over. Then, if FlowAgent is available, run
`validate_flow` and `preflight_flow`.
