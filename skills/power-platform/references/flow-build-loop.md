# Building and reviewing flows with FlowAgent

Use this when Microsoft's power-automate plugin is installed, which gives the
FlowAgent MCP tools (`mcp__flowagent__<tool>` or `flowagent-<tool>`; bare names
below). That is the case in VS Code Copilot and Claude Code, not in the Claude
app. Microsoft's `build-flow` stops after about eight tool calls without ever
running the flow; this loop does not stop until the flow has run cleanly in dev
or there is a clear reason it cannot.

Read `flow-standards.md` first. Keep a short change log for the report.

## Build a new flow

### 1. Check the ground
- FlowAgent tools present? If not, say so and use the solution-zip route in
  SKILL.md instead.
- `get_current_env`, or `list_environments` / `resolve_environment`. Note the
  environment type. **Never test-run in Production.** If Production is the
  only target, build the flow Stopped, skip testing and say so.
- Note the environment's Dataverse URL (instance URL).
- Check that every connector the flow needs is allowed by the environment's DLP
  and advanced connector policies (ask the user if you cannot see them). A blocked
  connector fails at save time with status 442, not at validation.

### 2. Ask once, only for what is missing
Trigger and its data, where the data lives and how much, who gets the result,
publisher and solution, safe sample data for a test run.

### 3. Design outline
The table from `flow-standards.md` section 1. Confirm it before building.

### 4. Solution and environment variables
The flow references environment variables, so they must exist first.

1. Token, with the Azure CLI identity FlowAgent already uses:
   `az account get-access-token --resource <dataverse-url> --query accessToken -o tsv`
2. Solution and prefix:
   `GET <url>/api/data/v9.2/solutions?$filter=uniquename eq '<solution>'&$select=solutionid,uniquename&$expand=publisherid($select=customizationprefix)`
3. Existing variables (reuse the alert ones):
   `GET <url>/api/data/v9.2/environmentvariabledefinitions?$select=schemaname,displayname,type`
4. Create the missing ones in the solution, with header
   `MSCRM.SolutionUniqueName: <solution>`:
   - `POST .../environmentvariabledefinitions` with `schemaname`, `displayname`,
     `description`, `type` (`100000000` text, `100000001` number, `100000002`
     yes/no, `100000003` JSON)
   - `POST .../environmentvariablevalues` with `schemaname`, the dev `value`
     and `"EnvironmentVariableDefinitionId@odata.bind": "/environmentvariabledefinitions(<id>)"`.
   Environment-specific values go in the current value, not the default.
5. Ask for dev values you cannot look up (`resolve_entity` finds team and
   channel IDs).

If this fails, give the user a table of the variables to create (display name,
schema name, type, dev value) and wait.

### 5. Generate, lint, validate, create
1. `get_connector`, `get_operation_details` for every operation (never guess a
   parameter key), `list_connections`, `resolve_entity` for display names.
2. Write the definition in the shape of `reference-flow.json`, declaring every
   environment variable in `definition.parameters` with `metadata.schemaName`.
3. Save as `flows/<flow-name>.json` in the project folder, run
   `scripts/lint_flow.mjs`, fix until clean.
4. `validate_flow`, then `preflight_flow`.
5. `create_flow`, Stopped. Keep the flow ID.
6. Add it to the solution: find the workflow ID with
   `GET .../workflows?$filter=resourceid eq <flow-id>&$select=workflowid,name`
   (or `workflows(<flow-id>)`), then
   `POST .../AddSolutionComponent` with
   `{ "ComponentId": "<workflowid>", "ComponentType": 29, "SolutionUniqueName": "<solution>", "AddRequiredComponents": false }`.

### 6. Test run, up to 3 fix rounds
Before the first run, say what the flow will touch. Anything that emails or
messages people outside the team, changes data that is not test data, or calls
an external system needs a yes first.

- Manual, Power Apps or child flow triggers: `run_flow` with a sample body,
  `wait: true`.
- Recurrence: `publish_flow`, then `run_flow`.
- Automated triggers: `get_past_trigger_inputs` + `resubmit_run` if there are
  earlier runs; otherwise ask the user to create the event, or with their OK create
  a test item with `invoke_operation`, then watch `get_run_history`.
- Stopped flows reject runs (`WorkflowTriggerIsNotEnabled`): `publish_flow`
  first.

Check properly, not just the run status: `get_run_details`,
`get_run_actions`, the outputs of the key actions (row counts, message
posted, record written). If Catch ran, `diagnose_run` says why.

Sort the cause before changing anything:
- **Definition bug** (expression, parameter key, path, runAfter): fix the
  file, lint, `validate_flow`, apply with `edit_flow` (`dryRun: true` first for
  big changes), run again.
- **Environment or data problem** (variable value missing, permissions,
  connection not shared, list missing, throttling): leave the definition
  alone and say what is needed.

Stop after 3 rounds without a clean run and report what was tried.

Optional failure-path test, with the user's OK: add a Compose
`Force a test failure` with `@int('not a number')` as the first action in Try,
run, confirm the alert arrived with action, error and a working run link,
remove it, run again.

Scheduled and automated flows go back to Stopped after testing unless the user
wants them on.

### 7. Report
Flow name, ID, environment, solution, state; variables created or reused;
lint / validate / preflight results and any warning kept on purpose; each test
run and what changed; what is left for the user (sharing connections, deployment
settings for test and prod, run-only users).

## Review an existing flow

1. **Collect**: `list_flows` / `set_current_flow`, `get_flow` saved to a file
   (customer flow: remove customer data before you share it),
   `get_run_history` (last 20: failure rate, duration), `diagnose_run` on the
   latest failure. No runs: say so, don't guess. Lint the file.
2. **Judge what the linter cannot**: logic that doesn't match the name; loops
   that should be `Select` or `Filter array`; triggers without conditions or
   that retrigger themselves; whether a retry after a half-way failure
   duplicates emails or records; solution, hard-coded values, personal
   connections, owner who might leave; premium connectors and request limits;
   readability.
3. **Scorecard**: one row each for runs reliably, error handling,
   performance, ALM and config, security, readability, rated Good / Needs
   work / Broken with one line of evidence. Then the top 5 fixes in order.
   Ask which to apply unless the user already said fix everything.
4. **Fix safely**: change the file and lint after every change. Renaming an
   action means updating every expression that refers to it in the same change
   (`reference-missing` confirms). When wrapping in Try/Catch/Finally, keep
   the existing internal `runAfter` and give the first action in Try
   `runAfter: {}`. Small changes with `edit_flow`, restructures with
   `update_flow`; `preview_update` or `dryRun: true` first, and
   `list_backups` / `restore_backup` to undo. Never edit a managed flow.
5. **Prove it**: test as above in dev or test; in Production list the checks
   for the user instead. Finish with the before and after scorecard.
