# Set up the canvas apps plugin

**Open the guide: [Canvas MCP Setup Path](https://claude.ai/artifact/4nn6Y5trHAyaQJMH2cb1Do)**

Microsoft's canvas apps plugin lets a coding agent edit your app in Power Apps Studio while you watch. You type in a terminal, the agent plans the change, and the plugin's MCP server talks to the Studio tab you have open. With co-authoring on, the changes show up in Studio as the agent makes them.

Getting there has a lot of small steps, so I made an interactive guide. You answer a few questions and it gives you the exact steps for your computer, with commands you can copy, and you tick each step off as you go:

- Set up from scratch, or carry on with a project you already have
- Mac or Windows, VS Code or a plain terminal
- A plain folder or a GitHub repo (your own account or your company's organisation)
- Claude Code or GitHub Copilot CLI
- What you're building: canvas app, Dataverse tables, both, model-driven app, code app, Power Pages, flows, MCP App tools for Copilot or mobile

It also covers the bits that trip people up: one app folder per app, reconnecting after a restart, saving in Studio, and keeping project rules in `AGENTS.md`.

## The short version

For a canvas app with Claude Code, once the tools are installed:

1. In make.powerapps.com, open the app in **Edit** mode, and turn on **Settings > Updates > Co-authoring**.
2. Start Claude Code in your project folder and install the plugin. Paste these one at a time:

   ```
   /plugin marketplace add microsoft/power-platform-skills
   /plugin install canvas-apps@power-platform-skills
   ```

3. Connect to the app. Copy the Studio address when the agent asks for it, and sign in with the same account as the Studio tab:

   ```
   /canvas-apps:configure-canvas-mcp
   ```

4. Ask for one change at a time, check it in Studio, then click **Save**.

The canvas plugin needs the .NET 10 SDK, because its MCP server runs on .NET. The guide checks what you already have and installs only what's missing.

## Sources

The guide is based on Microsoft's [power-platform-skills](https://github.com/microsoft/power-platform-skills) and [dataverse-skills](https://github.com/microsoft/dataverse-skills) plugins and the [Power CAT labs](https://github.com/microsoft/apps-agents-workshop/tree/main/labs). I checked it against them on 26 November 2026. The plugins change often, so if a step doesn't match, the plugin's own README wins.
