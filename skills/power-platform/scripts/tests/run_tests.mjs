// Run from the skill folder: node scripts/tests/run_tests.mjs
// Checks that the linter passes the reference flow and catches every planted bug
// in the bad one. Add a fixture each time a real flow slips through.
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const here = path.dirname(fileURLToPath(import.meta.url));
const linter = path.join(here, '..', 'lint_flow.mjs');

// Run the linter in JSON mode; it exits 1 when it finds errors, so read stdout either way
function lint(file) {
  try {
    return JSON.parse(execFileSync('node', [linter, file, '--json'], { encoding: 'utf8' }));
  } catch (e) {
    return JSON.parse(e.stdout);
  }
}

let failed = 0;
const check = (ok, msg) => { console.log(`${ok ? 'PASS' : 'FAIL'}  ${msg}`); if (!ok) failed++; };

// The reference flow in references/ is the standard, so it must lint clean
const good = lint(path.join(here, '..', '..', 'references', 'reference-flow.json'));
check(good.findings.length === 0, `reference flow is clean (${good.findings.length} findings)`);

const bad = lint(path.join(here, 'fixtures', 'bad-typical-ai-flow.json'));
const rules = new Set(bad.findings.map(f => f.rule));
for (const r of [
  'reference-spaces', 'interpolated-array', 'variable-missing', 'unknown-function', 'reference-missing',
  'expression-syntax', 'runafter-scope', 'runafter-status', 'variable-race', 'variable-init-nested',
  'hard-coded-value', 'null-unsafe', 'no-filter', 'pagination', 'secure-inputs', 'until-limit',
  'default-name', 'no-try-catch', 'utc-display', 'empty-createarray', 'note-too-long',
]) check(rules.has(r), `bad flow triggers ${r}`);

console.log(failed ? `\n${failed} failed` : '\nAll passed');
process.exit(failed ? 1 : 0);
