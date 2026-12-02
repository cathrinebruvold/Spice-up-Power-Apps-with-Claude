# The demos

In the session the audience picks the order from the hub slide. Each demo has the prompt I typed, word for word, and what to look for. Run them in a dev environment.

## 01 Skills: teach Claude how I build apps

**Prompt**

> read my last three apps and turn how I build screens into rules for my skill

**What to look for**
- Claude reads the apps' YAML and writes down the patterns it finds: control names, colours in `App.Formulas`, layout and spacing.
- The result goes into `SKILL.md` and a reference file, not into one long prompt you have to paste every time.
- Compare it with [`skills/modern-power-apps/SKILL.md`](../skills/modern-power-apps/SKILL.md), which is where mine ended up after many rounds.

**Tip:** In Studio, right-click a screen in the tree view and choose **Copy code**. That gives Claude the screen's YAML with every property and formula, which is far more useful than a screenshot.

## 02 Apps: from a prompt to an imported solution

**Prompt**

> build the app the room just picked, as a solution I can import

**What to look for**
- Claude asks one round of questions first: layout, publisher and prefix, data, colours.
- It writes the screens as pa.yaml, checks them with `validate.py`, and packs one unmanaged solution zip.
- Import it with **Solutions > Import solution** in make.powerapps.com, open the app and run **App checker**.

**If something breaks:** paste the exact App checker message or import error back to Claude. That's the loop the skill was built from.

## 03 CLI and MCP: Claude Code editing my app in Studio

Set up first with the [canvas plugin setup guide](../guides/canvas-mcp-setup.md). Open the app in Studio with co-authoring on, then connect the agent:

```
/canvas-apps:configure-canvas-mcp
```

**Prompt**

> In my Canvas App, add a search box above the gallery on the Browse screen. Show me the plan first.

**What to look for**
- Watch Studio, not the terminal: the change appears there while the agent works.
- Click **Save** in Studio afterwards. The agent's changes are only kept once you save.
- One change per prompt works best. Check it, save, then ask for the next.

## 04 Debugging: a screenshot gets guesses, Monitor gets the fix

A real bug from building my Inventory Manager app: every Copilot setting on the governance screen showed 0 %. The full walkthrough is in [`debugging-with-monitor.md`](debugging-with-monitor.md).

**Prompt 1, with a screenshot only**

> Every setting on the Copilot governance screen shows 0 % and Off everywhere. Here's a screenshot. What's wrong?

**Prompt 2, with the evidence from Monitor**

> Here's the raw response from Monitor for FetchCopilotSettingsSummary. Still 0 % everywhere. Fix it.

**What to look for:** the first answer is three sensible guesses, all wrong. The second is one fix, because Claude can see what the API actually returned.

## Questions worth asking the room

- Who has used a coding agent like Claude, Copilot or Cursor for anything in Power Platform? Keep your hand up if you've used one for Power Apps specifically.
- Who has opened someone else's app, found a 40-line Power Fx formula and closed it again?
