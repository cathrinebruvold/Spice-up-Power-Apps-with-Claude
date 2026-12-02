# The skills

A skill is a folder Claude reads when it needs it. `SKILL.md` says when to use it and how. The `references/` folder holds my conventions in more detail, and `scripts/` holds checks and builders Claude can run. Claude reads only the name and description until a task needs the rest.

| Skill | Use it for | What it can hand you |
|---|---|---|
| [`modern-power-apps`](modern-power-apps/) | Canvas apps and custom pages: new screens, fixes, redesigns, colours and layout | pa.yaml to paste into Studio, a new `.msapp` built without Studio, or the app packed into a solution |
| [`power-platform`](power-platform/) | Publisher and prefix, Dataverse tables and choices, model-driven apps, cloud flows, environment variables, solution packaging | One unmanaged solution zip to import, flow JSON that passes the linter, and what you still need to do in the portal |

The two work together. Ask for "an app on a new table" and Claude asks one round of questions covering both, then builds.

## Install

**Claude Code**: copy the skill folders into your personal skills folder, or into a project:

```bash
# For you, in every project
mkdir -p ~/.claude/skills
cp -r skills/modern-power-apps skills/power-platform ~/.claude/skills/

# Or for one project only (commit it and your team gets it too)
mkdir -p .claude/skills
cp -r skills/modern-power-apps skills/power-platform .claude/skills/
```

Start Claude Code again, then ask for something like "Build me a screen to approve expense claims, as pa.yaml I can paste".

**Claude apps**: zip a skill folder (the folder itself, with `SKILL.md` inside it) and upload it as a custom skill in Claude's settings.

## What the scripts need

- Python 3 for `validate.py`, `build_new_app.py`, `pack_solution.py` and `build_solution_zip.py` (`pack_solution.py` also uses Pillow)
- Node.js for the flow linter, `lint_flow.mjs`, and its tests
- The Power Platform CLI (`pac`) only if you want to import from the terminal. Otherwise import the zip in make.powerapps.com.

## Before you use them

- **They're written for me.** The instructions say "Cath", use my two layouts and my naming conventions, and mention two helper skills that aren't in this repo: `customer-safe` (keeps customer data out of the chat) and `dev-project-folders` (where projects live on my Mac). Claude works fine without those, but read `SKILL.md` and change anything that isn't how you build. That's the point: a skill should describe *your* conventions.
- **Publisher prefix:** the skills always ask for one. Use your own.
- **Dev environments only.** Import into a dev or sandbox environment and test before anything moves on.
- **What's been tested** is written down in `power-platform/references/solution-zip.md`. If a column type isn't listed as tested, check the import before you rely on it.

## Make them yours

A skill works best when it describes how *you* build. Before you rely on these, go through `SKILL.md` and its references and change:

1. **The name.** Replace "Cath" with you, or with "the maker".
2. **Layouts and colours.** `modern-power-apps` has my two layouts (a clean list and a brand top bar) and my colour tokens. Swap in your own, or your client's design system.
3. **Control names.** Mine use a type and screen prefix (`conLRow`, `lblLTitle`). Use your team's convention.
4. **Publisher prefix and naming.** The table in `power-platform/SKILL.md` shows my patterns. Put yours in.
5. **Flow standards.** `power-platform/references/flow-standards.md` has my rules: Try/Catch/Finally, verb + noun action names, environment variables. Keep what you agree with.
6. **Folders.** Remove the lines about `~/Projects` and the two helper skills that aren't in this repo, or point them at your own.
7. **What's tested.** Clear `solution-zip.md`'s tested list and fill it in as you prove things in your own tenant.

Then try three or four of your usual requests and fix whatever Claude gets wrong. Every fix you write down makes the next build better.

## How they got better

Most rules in these skills came from something breaking once. A few examples:

- A colon or `#` in a single-line formula breaks the YAML, so `validate.py` checks for it.
- `known_properties.json` lists real property names, so Claude can't invent one.
- Every control in a new app is cloned from a real Studio control in `base.msapp`, which is why the built apps open.
- `lint_flow.mjs` checks for the mistakes generated flows usually make: default action names, no Try/Catch, `createArray()` with no arguments, notes over 260 characters. Run `node scripts/tests/run_tests.mjs` in `power-platform/` to see it at work on `bad-typical-ai-flow.json`.

When something breaks for you: capture the exact error (App checker, Monitor, the import message), fix it, then decide where the lesson goes. A one-line rule in `SKILL.md`, detail in a reference, or a check in a script. Prefer the script.
