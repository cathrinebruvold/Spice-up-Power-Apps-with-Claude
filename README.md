# Spice up Power Apps Development with Claude

Everything from my session at Power Summit Prague 2026: the slides, the two Claude skills I use every week to build Power Apps, and a setup guide for Microsoft's canvas apps plugin.

![The "Pick a door" slide: four demos the audience chooses between](images/hub-slide.jpg)

I'm Cathrine Bruvold (Cath), Head of Power Platform at Point Taken and Microsoft MVP in Power Apps.

## What's in here

| Folder | What you'll find |
|---|---|
| [`slides/`](slides/) | The deck from the session (PowerPoint). Play it in Slide Show: the hub slide is clickable and the demo slides type out their prompts. |
| [`skills/`](skills/) | My two Power Platform skills: `modern-power-apps` for canvas apps and custom pages, `power-platform` for Dataverse, flows and solutions. |
| [`guides/`](guides/) | How to set up Claude Code (or GitHub Copilot CLI) with the canvas apps plugin so the agent edits your app live in Studio. |

## The session in one paragraph

Building canvas apps one control at a time in Power Apps Studio gets old fast. These days I describe the screen I want, Claude writes the YAML and I paste it straight in, or it builds the whole solution and I import it. The session covers four things: how a skill teaches Claude the way I build apps, going from a prompt to an imported solution, connecting Claude Code to Studio through MCP, and why a Monitor response gets you a fix when a screenshot only gets you guesses.

## Start here

1. **Try a skill.** Copy a folder from [`skills/`](skills/) into your own skills folder (see [`skills/README.md`](skills/README.md)), then ask Claude for a screen.
2. **Watch the agent work in Studio.** Follow the [canvas plugin setup guide](guides/canvas-mcp-setup.md).
3. **Make the skills yours.** Change the conventions in `SKILL.md` to match how you build. The checklist is in [`skills/README.md`](skills/README.md#make-them-yours).

## Useful links

**Mine**
- [Canvas plugin setup guide](https://claude.ai/artifact/4nn6Y5trHAyaQJMH2cb1Do): interactive, step by step for Mac or Windows
- [PowerAppsYAML](https://github.com/cathrinebruvold/PowerAppsYAML): my earlier Power Apps YAML repo

**Microsoft**
- [power-platform-skills](https://github.com/microsoft/power-platform-skills): Microsoft's agent plugins for canvas apps, model-driven apps, Power Pages, flows and more
- [dataverse-skills](https://github.com/microsoft/dataverse-skills): the Dataverse plugin
- [Power CAT labs](https://github.com/microsoft/apps-agents-workshop/tree/main/labs): hands-on labs for apps and agents

**Agents**
- [Claude Code plugins](https://code.claude.com/docs/en/discover-plugins)
- [GitHub Copilot CLI plugins](https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/plugins-finding-installing)

## A word of warning

Use a dev or sandbox environment. The skills build unmanaged solutions for you to import and test, and nothing here is meant to point at production. Check what the agent did before you save or import, and keep customer data out of your prompts.

## Questions

Find me after the session, or open an issue in this repo.
