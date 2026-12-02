#!/usr/bin/env node
// lint_flow.mjs: catches the expression, structure and design problems in a
// Power Automate cloud flow definition that FlowAgent's validate_flow does not
// check. validate_flow covers connection plumbing; this covers the rest.
//
// Usage:
//   node lint_flow.mjs <flow.json> [--json] [--no-standards] [--strict]
//
// <flow.json> can be a bare definition ({ triggers, actions }), the output of
// get_flow ({ properties: { definition } }) or { definition: {...} }.
// Exit code: 0 = no errors, 1 = errors found (or warnings too with --strict),
// 2 = could not read the file.
// No dependencies: runs on any Node 18+.

import { readFileSync } from 'node:fs';

const args = process.argv.slice(2);
const file = args.find(a => !a.startsWith('--'));
const asJson = args.includes('--json');
const standards = !args.includes('--no-standards');
const strict = args.includes('--strict');

if (!file) {
  console.error('Usage: node lint_flow.mjs <flow.json> [--json] [--no-standards] [--strict]');
  process.exit(2);
}

let raw;
try {
  raw = JSON.parse(readFileSync(file, 'utf8'));
} catch (e) {
  console.error(`Could not read ${file}: ${e.message}`);
  process.exit(2);
}

const def = raw?.properties?.definition ?? (raw?.definition?.actions ? raw.definition : raw);
if (!def || typeof def !== 'object' || !def.actions) {
  console.error('No flow definition found (expected an object with "actions").');
  process.exit(2);
}

// ---------------------------------------------------------------- findings
const findings = [];
const add = (level, rule, where, message, fix) => findings.push({ level, rule, where, message, fix });

// ------------------------------------------------- known WDL function names
// Workflow Definition Language functions. Anything else is probably invented.
const KNOWN_FUNCTIONS = new Set(`
action actions actionBody actionOutputs add addDays addHours addMinutes addProperty addSeconds addToTime and
array base64 base64ToBinary base64ToString binary body bool chunk coalesce concat contains convertFromUtc
convertTimeZone convertToUtc createArray dataUri dataUriToBinary dataUriToString dateDifference dayOfMonth
dayOfWeek dayOfYear decimal decodeBase64 decodeDataUri decodeUriComponent div empty encodeUriComponent endsWith
equals first float formatDateTime formatNumber formDataMultiValues formDataValue getFutureTime getPastTime
greater greaterOrEquals guid if indexOf int intersection isFloat isInt item items iterationIndexes join json
last lastIndexOf length less lessOrEquals listCallbackUrl max min mod mul multipartBody not nthIndexOf or
outputs parameters parseDateTime rand range removeProperty replace result reverse setProperty skip slice sort
split startOfDay startOfHour startOfMonth startsWith string sub substring subtractFromTime take ticks toLower
toUpper trigger triggerBody triggerFormDataMultiValues triggerFormDataValue triggerMultipartBody triggerOutputs
trim union uriComponent uriComponentToBinary uriComponentToString uriHost uriPath uriPathAndQuery uriPort
uriQuery uriScheme utcNow variables workflow xml xpath
`.trim().split(/\s+/).map(f => f.toLowerCase()));

// Common inventions and what to use instead.
const INVENTED = {
  touppercase: 'toUpper()', tolowercase: 'toLower()', includes: 'contains()', format: 'formatDateTime() or formatNumber() or concat()',
  dateformat: 'formatDateTime()', now: 'utcNow()', today: 'startOfDay(utcNow())', len: 'length()', count: 'length()',
  isnull: 'equals(x, null) or empty()', isnullorempty: 'empty(coalesce(x, \'\'))', tostring: 'string()', tonumber: 'int() or float()',
  sum: 'a loop with a variable, or xpath() over a Select', datediff: 'dateDifference() or ticks()',
  substr: 'substring()', lower: 'toLower()', upper: 'toUpper()', strip: 'trim()', parsejson: 'json()',
};

// ----------------------------------------------------- walk the action tree
const nodes = [];           // every action, with its ancestors and siblings
const byName = new Map();   // name -> node

function collect(container, ancestors, branchLabel) {
  for (const [name, a] of Object.entries(container || {})) {
    if (!a || typeof a !== 'object') continue;
    const node = { name, a, type: a.type, ancestors, siblings: container, branch: branchLabel };
    nodes.push(node);
    if (byName.has(name)) {
      add('error', 'duplicate-name', name, `Action name "${name}" is used more than once.`, 'Action names must be unique across the whole flow, including inside scopes and branches.');
    } else {
      byName.set(name, node);
    }
    const anc = [...ancestors, node];
    if (a.actions) collect(a.actions, anc, `${name}`);
    if (a.else?.actions) collect(a.else.actions, anc, `${name} (else)`);
    if (a.cases) for (const [c, cv] of Object.entries(a.cases)) collect(cv?.actions, anc, `${name} (case ${c})`);
    if (a.default?.actions) collect(a.default.actions, anc, `${name} (default)`);
  }
}
collect(def.actions, [], 'top level');

const triggerNames = new Set(Object.keys(def.triggers || {}));
const declaredParams = new Set(Object.keys(def.parameters || {}));
const initialisedVars = new Set();
for (const n of nodes) {
  if (n.type === 'InitializeVariable') {
    for (const v of n.a.inputs?.variables || []) if (v?.name) initialisedVars.add(String(v.name).toLowerCase());
  }
}

const isLoop = n => n.type === 'Foreach';
const descendants = n => nodes.filter(d => d.ancestors.includes(n));

// ----------------------------------------------------- expression scanning
// Replace the contents of 'string literals' with x so we can regex the code
// part safely. Returns { masked, problems }.
function mask(expr) {
  let out = '', inStr = false, depth = 0, problems = [];
  for (let i = 0; i < expr.length; i++) {
    const ch = expr[i];
    if (inStr) {
      if (ch === "'" && expr[i + 1] === "'") { out += 'xx'; i++; continue; }
      if (ch === "'") { inStr = false; out += ch; continue; }
      out += 'x';
      continue;
    }
    if (ch === "'") { inStr = true; out += ch; continue; }
    if (ch === '(') depth++;
    if (ch === ')') { depth--; if (depth < 0) problems.push('a closing ) without a matching ('); }
    out += ch;
  }
  if (inStr) problems.push('an unclosed \'string\'');
  if (depth > 0) problems.push(`${depth} unclosed (`);
  return { masked: out, problems };
}

// Pull the expressions out of one string value.
function expressionsIn(s) {
  if (typeof s !== 'string' || !s.includes('@')) return { exprs: [], literal: s, whole: false };
  if (s.startsWith('@@')) return { exprs: [], literal: s.slice(1), whole: false };
  if (s.startsWith('@') && !s.startsWith('@{')) return { exprs: [s.slice(1)], literal: '', whole: true };
  const exprs = [];
  let literal = '', i = 0;
  while (i < s.length) {
    const start = s.indexOf('@{', i);
    if (start === -1) { literal += s.slice(i); break; }
    literal += s.slice(i, start);
    let j = start + 2, inStr = false;
    for (; j < s.length; j++) {
      const ch = s[j];
      if (inStr) { if (ch === "'" && s[j + 1] === "'") { j++; continue; } if (ch === "'") inStr = false; continue; }
      if (ch === "'") inStr = true;
      else if (ch === '}') break;
    }
    exprs.push(s.slice(start + 2, j));
    i = j + 1;
  }
  return { exprs, literal, whole: false, interpOnly: exprs.length === 1 && s.startsWith('@{') && s.endsWith('}') && literal === '' };
}

function checkExpression(expr, ctx, where) {
  const { masked, problems } = mask(expr);
  for (const p of problems) {
    add('error', 'expression-syntax', where, `Expression has ${p}: ${short(expr)}`, 'Fix the brackets or quotes. Strings in expressions use single quotes; escape a quote by doubling it (\'\').');
  }

  const callRe = /([A-Za-z_][A-Za-z0-9_]*)\s*\(\s*/g;
  let m;
  while ((m = callRe.exec(masked))) {
    const fn = m[1];
    const lower = fn.toLowerCase();
    // the first argument, if it is a string literal
    let arg = null;
    const after = m.index + m[0].length;
    if (masked[after] === "'") {
      const end = masked.indexOf("'", after + 1);
      if (end > after) arg = expr.slice(after + 1, end).replace(/''/g, "'");
    }

    if (!KNOWN_FUNCTIONS.has(lower)) {
      const hint = INVENTED[lower];
      add('error', 'unknown-function', where, `"${fn}()" is not a Power Automate expression function.`,
        hint ? `Use ${hint}. Confirm with get_expression_help.` : 'Look it up with get_expression_help. If it is a real function this linter does not know yet, ignore this finding.');
      continue;
    }

    if (['body', 'outputs', 'actions', 'actionbody', 'actionoutputs'].includes(lower) && arg !== null) {
      if (!byName.has(arg) && !triggerNames.has(arg)) {
        const underscored = arg.replace(/ /g, '_');
        if (byName.has(underscored)) {
          add('error', 'reference-spaces', where, `${fn}('${arg}') uses spaces. The action is called "${underscored}" in the definition.`, `Use ${fn}('${underscored}'). References always use underscores where the designer shows spaces.`);
        } else {
          add('error', 'reference-missing', where, `${fn}('${arg}') points at an action that does not exist.`, 'Check the action name. If you renamed an action, update every expression that refers to it.');
        }
      }
    }
    if (lower === 'result' && arg !== null) {
      const target = byName.get(arg);
      if (!target) add('error', 'reference-missing', where, `result('${arg}') points at an action that does not exist.`, 'result() needs the name of a Scope, loop or condition.');
      else if (!['Scope', 'Foreach', 'Until', 'If', 'Switch'].includes(target.type)) add('error', 'result-target', where, `result('${arg}') points at a ${target.type} action.`, 'result() only works on Scope, Apply to each, Do until, Condition and Switch.');
    }
    if (lower === 'items' && arg !== null) {
      const target = byName.get(arg);
      if (!target) add('error', 'reference-missing', where, `items('${arg}') points at a loop that does not exist.`, 'Use the name of the Apply to each this action sits inside.');
      else if (!ctx.ancestors.includes(target)) add('error', 'items-outside-loop', where, `items('${arg}') is used outside the "${arg}" loop.`, 'items() only works inside the loop it names. Move the action into the loop, or collect the values with Select first.');
    }
    if (lower === 'iterationindexes' && arg !== null) {
      const target = byName.get(arg);
      if (!target || !ctx.ancestors.includes(target) || target.type !== 'Until') add('error', 'iterationindexes-scope', where, `iterationIndexes('${arg}') must be used inside that Do until loop.`, 'Point it at the Do until the action sits inside.');
    }
    if (lower === 'variables' && arg !== null && !initialisedVars.has(arg.toLowerCase())) {
      add('error', 'variable-missing', where, `variables('${arg}') is never initialised.`, 'Add an Initialize variable action at the top level of the flow.');
    }
    if (lower === 'parameters' && arg !== null && !declaredParams.has(arg) && !arg.startsWith('$')) {
      add('error', 'parameter-missing', where, `parameters('${arg}') is not declared in the definition.`, 'Environment variables appear as "Display name (prefix_SchemaName)" in definition.parameters. Declare it, or check the exact name.');
    }
    if (lower === 'item') {
      const loops = ctx.ancestors.filter(isLoop);
      const inSelectOrFilter = ['Query', 'Select'].includes(ctx.type) && /inputs\.(where|select)/.test(where);
      if (!loops.length && !inSelectOrFilter) {
        add('error', 'item-outside-loop', where, 'item() is used outside any loop, Filter array or Select.', 'item() only has a value inside Apply to each, or in the where/select of Filter array and Select.');
      } else if (loops.length > 1 && !inSelectOrFilter) {
        add('warning', 'item-nested-loop', where, `item() inside nested loops refers to "${loops.at(-1).name}" only.`, `Use items('${loops.at(-1).name}') or items('${loops[0].name}') so it is clear which loop you mean.`);
      }
    }
  }

  // createArray() with no arguments fails at run time.
  if (/createarray\s*\(\s*\)/i.test(masked)) {
    add('error', 'empty-createarray', where, 'createArray() with no arguments fails at run time.', "Use json('[]') for an empty array.");
  }

  // Property access without ? breaks when the value is null.
  if (/[)\]]\[\s*'/.test(masked)) {
    add('warning', 'null-unsafe', where, `Property access without "?" fails if the value is missing: ${short(expr)}`, "Use ?['property'] instead of ['property'], and coalesce() for a fallback value.");
  }

  // Dates shown to people should not be in UTC.
  if (/formatdatetime\s*\(\s*utcnow/i.test(masked) && !/convert(timezone|fromutc)/i.test(masked)) {
    add('info', 'utc-display', where, 'formatDateTime(utcNow()) shows UTC time.', "If a person reads this, use convertFromUtc(utcNow(), 'W. Europe Standard Time', 'dd.MM.yyyy HH:mm'). Keep UTC for data you store.");
  }
}

// Walk any value; call visit(string, path) for every string.
function walkStrings(value, path, visit, skipKeys = new Set()) {
  if (typeof value === 'string') return visit(value, path);
  if (Array.isArray(value)) return value.forEach((v, i) => walkStrings(v, `${path}[${i}]`, visit, skipKeys));
  if (value && typeof value === 'object') {
    for (const [k, v] of Object.entries(value)) {
      if (skipKeys.has(k)) continue;
      walkStrings(v, path ? `${path}.${k}` : k, visit, skipKeys);
    }
  }
}

const CHILD_KEYS = new Set(['actions', 'else', 'cases', 'default', 'runAfter', 'metadata', 'description']);
const HARDCODE_PATTERNS = [
  [/https:\/\/[a-z0-9-]+\.sharepoint\.com\/[^\s'"]*/i, 'a SharePoint site URL'],
  [/https:\/\/[a-z0-9-]+\.crm\d*\.dynamics\.com/i, 'a Dataverse environment URL'],
  [/\b19:[^\s@'"]+@thread\.(tacv2|skype|v2)\b/i, 'a Teams channel or chat ID'],
  [/\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b/i, 'an email address'],
  [/\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b/i, 'a GUID (list, team, group or record ID)'],
];

function scanNode(name, a, ctx) {
  walkStrings(a, '', (s, path) => {
    const where = `${name} › ${path}`;
    const { exprs, literal, interpOnly } = expressionsIn(s);
    for (const e of exprs) checkExpression(e, ctx, where);
    if (interpOnly && /inputs\.(foreach|from)|^foreach$|\.from$/.test(path)) {
      add('error', 'interpolated-array', where, `"@{...}" turns the value into text, but this field needs an array: ${short(s)}`, 'Use "@expression" without the curly braces.');
    }
    if (standards && literal && !path.startsWith('inputs.host') && path !== 'type' && path !== 'kind') {
      for (const [re, label] of HARDCODE_PATTERNS) {
        const hit = literal.match(re);
        if (hit) {
          add('warning', 'hard-coded-value', where, `Hard-coded ${label}: ${short(hit[0])}`, 'Move it to an environment variable and reference it with parameters(\'Display name (prefix_SchemaName)\').');
          break;
        }
      }
    }
  }, CHILD_KEYS);
}

// Notes (description) over 260 characters break the flow on save or import.
const noteOwners = [...Object.entries(def.triggers || {}).map(([k, t]) => [`trigger ${k}`, t]), ...nodes.map(n => [n.name, n.a])];
for (const [name, a] of noteOwners) {
  if (typeof a.description === 'string' && a.description.length > 260) {
    add('error', 'note-too-long', name, `Note is ${a.description.length} characters.`, 'Notes on actions and triggers can be at most 260 characters, or the flow breaks on save or import. Shorten it.');
  }
}

for (const [tName, t] of Object.entries(def.triggers || {})) scanNode(`trigger ${tName}`, t, { ancestors: [], type: t.type });
for (const n of nodes) scanNode(n.name, n.a, { ancestors: n.ancestors, type: n.type });

// ------------------------------------------------------- structural checks
const VALID_STATUSES = new Set(['Succeeded', 'Failed', 'Skipped', 'TimedOut']);
for (const n of nodes) {
  const ra = n.a.runAfter || {};
  for (const [dep, statuses] of Object.entries(ra)) {
    if (!(dep in n.siblings)) {
      if (byName.has(dep)) add('error', 'runafter-scope', n.name, `runAfter points at "${dep}", which is in a different scope or branch.`, 'runAfter can only point at actions at the same level. Move one of the actions, or depend on the scope that contains it.');
      else add('error', 'runafter-missing', n.name, `runAfter points at "${dep}", which does not exist.`, 'Point it at an existing action at the same level, or use {} to run first.');
    }
    for (const st of statuses || []) if (!VALID_STATUSES.has(st)) add('error', 'runafter-status', n.name, `runAfter status "${st}" is not valid.`, 'Use Succeeded, Failed, Skipped or TimedOut.');
  }
}

// runAfter cycles, per sibling group
const groups = new Set(nodes.map(n => n.siblings));
for (const g of groups) {
  const state = {};
  const visit = (name, trail) => {
    if (state[name] === 'done') return;
    if (state[name] === 'active') { add('error', 'runafter-cycle', name, `runAfter loop: ${[...trail, name].join(' → ')}`, 'Remove one of the runAfter links so the actions run in a line.'); return; }
    state[name] = 'active';
    for (const dep of Object.keys(g[name]?.runAfter || {})) if (dep in g) visit(dep, [...trail, name]);
    state[name] = 'done';
  };
  Object.keys(g).forEach(k => visit(k, []));
}

for (const n of nodes) {
  if (n.type === 'InitializeVariable' && n.ancestors.length) {
    add('error', 'variable-init-nested', n.name, `Initialize variable sits inside "${n.ancestors.at(-1).name}".`, 'Variables can only be initialised at the top level of the flow. Move it above the Try scope.');
  }
  if (n.type === 'Foreach') {
    const reps = n.a.runtimeConfiguration?.concurrency?.repetitions;
    const varWriters = descendants(n).filter(d => ['SetVariable', 'IncrementVariable', 'DecrementVariable', 'AppendToArrayVariable', 'AppendToStringVariable'].includes(d.type));
    if (reps > 1 && varWriters.length) {
      add('error', 'variable-race', n.name, `Loop runs ${reps} in parallel and writes variables (${varWriters.map(v => v.name).join(', ')}).`, 'Parallel iterations overwrite each other. Set concurrency to 1, or use Compose/Select inside the loop and combine the results after it.');
    }
  }
  if (n.type === 'Until' && !n.a.limit) {
    add('warning', 'until-limit', n.name, 'Do until has no explicit limit.', 'Set limit.count and limit.timeout (for example 60 and PT1H) so a stuck loop cannot run for hours.');
  }

  const op = n.a.inputs?.host?.operationId;
  const params = n.a.inputs?.parameters || {};
  if (op === 'GetItems' || op === 'GetFileItems') {
    if (!params['$filter']) add('warning', 'no-filter', n.name, 'SharePoint Get items has no filter query.', 'Filter on the server with $filter (OData) instead of fetching everything and filtering in the flow.');
    if (!params['$top'] && !n.a.runtimeConfiguration?.paginationPolicy) add('warning', 'pagination', n.name, 'Get items returns only 100 items by default.', 'Set $top (up to 5000) or turn on pagination (runtimeConfiguration.paginationPolicy.minimumItemCount).');
  }
  if (op === 'ListRecords' || op === 'ListRecordsWithOrganization') {
    if (!params['$select']) add('warning', 'no-select', n.name, 'Dataverse List rows has no select columns.', 'Set $select to the columns you use. It makes the flow faster and the outputs easier to read.');
    if (!params['$filter'] && !params['fetchXml']) add('info', 'no-filter', n.name, 'Dataverse List rows has no filter.', 'Filter on the server with $filter or fetchXml unless you really need every row.');
  }

  if (n.type === 'Http' || n.type === 'OpenApiConnection') {
    const text = JSON.stringify(n.a.inputs || {});
    const secret = /"(authorization|password|client_?secret|api[-_]?key|x-api-key)"\s*:/i.test(text);
    if (secret && !n.a.runtimeConfiguration?.secureData) {
      add('warning', 'secure-inputs', n.name, 'This action sends a secret but does not hide its inputs in run history.', 'Turn on Secure inputs and Secure outputs (runtimeConfiguration.secureData.properties = ["inputs","outputs"]), and keep the secret in Azure Key Vault or a secret environment variable.');
    }
  }
}

// ------------------------------------------------------ standards checks
const DEFAULT_NAMES = /^(Compose|Apply_to_each|Condition|Scope|Switch|Do_until|Until|Filter_array|Select|Parse_JSON|HTTP|Initialize_variable|Set_variable|Increment_variable|Append_to_array_variable|Append_to_string_variable|Terminate|Delay|Response|Get_items|Get_item|Get_file_content|Create_item|Update_item|Delete_item|Send_an_email(_\(V2\))?|Send_an_email_V2|Post_message_in_a_chat_or_channel|Post_card_in_a_chat_or_channel|List_rows|Add_a_new_row|Update_a_row|Get_a_row_by_ID|Run_a_prompt|Create_HTML_table|Create_CSV_table|Join|Start_and_wait_for_an_approval)(_\d+)?$/i;

if (standards) {
  for (const n of nodes) {
    if (DEFAULT_NAMES.test(n.name) || /_\d+$/.test(n.name)) {
      add('warning', 'default-name', n.name, `"${n.name.replace(/_/g, ' ')}" is a default name.`, 'Rename to a plain verb + noun that says what it does, for example "Get open orders". Update every expression that refers to it.');
    }
    if (n.name.length > 60) add('info', 'long-name', n.name, `Action name is ${n.name.length} characters.`, 'Keep names under 60 characters; the designer cuts them off and expressions get hard to read.');
  }

  const top = def.actions;
  const topScopes = Object.entries(top).filter(([, a]) => a.type === 'Scope');
  // Catch runs on failure only; Finally also lists Failed but includes Succeeded.
  const failStatuses = s => (s || []).includes('Failed') && (s || []).includes('TimedOut') && !(s || []).includes('Succeeded');
  let tryName = null, catchName = null, finallyName = null;
  for (const [cName, c] of topScopes) {
    for (const [dep, st] of Object.entries(c.runAfter || {})) {
      if (top[dep]?.type === 'Scope' && failStatuses(st)) { tryName = dep; catchName = cName; }
    }
  }
  if (!catchName) {
    add('warning', 'no-try-catch', 'top level', 'The flow has no Try/Catch scopes.', 'Wrap the work in a "Try" scope and add a "Catch" scope that runs after Try has failed or timed out. See references/flow-standards.md.');
  } else {
    const catchNode = byName.get(catchName);
    const inCatch = descendants(catchNode);
    const catchText = JSON.stringify(top[catchName]);
    if (!/result\(\s*'/i.test(catchText)) add('warning', 'catch-no-error-details', catchName, 'The Catch scope does not read the error with result().', `Add a Filter array over result('${tryName}') where status is Failed, and put the error message in the alert.`);
    if (!/workflow\(\)/i.test(catchText)) add('warning', 'catch-no-run-link', catchName, 'The alert has no link to the failed run.', 'Build the run URL from workflow() (see references/flow-standards.md) and put it in the alert.');
    for (const [fName, f] of topScopes) {
      const st = f.runAfter?.[catchName];
      if (st && st.includes('Skipped') && st.includes('Succeeded')) finallyName = fName;
    }
    if (!finallyName) add('info', 'no-finally', 'top level', 'There is no Finally scope.', `Add a "Finally" scope that runs after "${catchName}" whatever its status (Succeeded, Failed, Skipped, TimedOut) for clean-up and logging.`);
    const isFailTerminate = d => d.type === 'Terminate' && d.a.inputs?.runStatus === 'Failed';
    const inFinally = finallyName ? descendants(byName.get(finallyName)) : [];
    if (finallyName && inCatch.some(isFailTerminate)) {
      add('warning', 'terminate-skips-finally', catchName, 'Terminate inside Catch ends the run, so Finally never runs after a failure.', `Move Terminate (Failed) to the end of "${finallyName}", inside a condition that checks whether "${catchName}" ran.`);
    } else if (!inCatch.some(isFailTerminate) && !inFinally.some(isFailTerminate)) {
      add('warning', 'no-terminate', catchName, 'Nothing marks the run as Failed after an error.', 'Without Terminate (Failed) the run shows as Succeeded even though the work failed. Put it at the end of Finally, behind a check on the Catch status.');
    }
    const allowedOutside = new Set(['InitializeVariable']);
    for (const [name, a] of Object.entries(top)) {
      if ([tryName, catchName, finallyName].includes(name) || allowedOutside.has(a.type)) continue;
      add('warning', 'outside-try', name, `"${name}" is outside the Try/Catch/Finally scopes.`, 'Only Initialize variable actions belong above Try. Move it into Try so failures are caught.');
    }
  }
  for (const [name, a] of topScopes) {
    if (!a.description) add('info', 'no-note', name, `Scope "${name}" has no note.`, 'Add a one-line note (the action "description") saying what the scope does.');
  }
}

// --------------------------------------------------------------- output
function short(s) { s = String(s); return s.length > 90 ? s.slice(0, 87) + '...' : s; }

// de-duplicate identical findings
const seen = new Set();
const unique = findings.filter(f => { const k = `${f.level}|${f.rule}|${f.where}|${f.message}`; if (seen.has(k)) return false; seen.add(k); return true; });
const order = { error: 0, warning: 1, info: 2 };
unique.sort((a, b) => order[a.level] - order[b.level]);
const counts = { error: 0, warning: 0, info: 0 };
unique.forEach(f => counts[f.level]++);

if (asJson) {
  console.log(JSON.stringify({ file, counts, findings: unique }, null, 2));
} else {
  const icon = { error: 'ERROR  ', warning: 'WARNING', info: 'INFO   ' };
  console.log(`lint-flow: ${file}`);
  console.log(`${counts.error} errors, ${counts.warning} warnings, ${counts.info} info\n`);
  for (const f of unique) {
    console.log(`${icon[f.level]} [${f.rule}] ${f.where}`);
    console.log(`        ${f.message}`);
    if (f.fix) console.log(`        Fix: ${f.fix}`);
  }
  if (!unique.length) console.log('Clean. Now run validate_flow and preflight_flow.');
}
process.exit(counts.error || (strict && counts.warning) ? 1 : 0);
