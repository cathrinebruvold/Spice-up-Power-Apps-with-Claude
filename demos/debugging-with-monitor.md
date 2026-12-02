# Debugging with Monitor: evidence beats screenshots

Claude can build and fix a lot, but when all it has is a screenshot, it guesses. Monitor gives it the evidence, and then the fix is quick and right.

This is a real bug from building my Inventory Manager app in November 2026.

## What happened

The Copilot governance screen lists all 45 Copilot and agent settings in the tenant and shows the share of environments that have each one switched on. Every single setting said 0 %, "Off everywhere 45", including Basic Copilot feedback, which is on by default.

I showed Claude a screenshot. It gave me three sensible guesses: the collection is empty, the lookup doesn't match, or the "on" value is wrong. All three were wrong, and it said it couldn't tell which one without seeing the formulas or the data.

Then I opened Monitor, copied the response of the API call and gave it to Claude. The API itself was returning `enabledPercentage: 0` for every setting, even the ones with `defaultValue: true`. No formula fix would have changed that.

Claude read the connector docs and found `ListCopilotSettings` in the Power Platform for Admins V2 connector, which returns each setting's real value for one environment. It rebuilt the screen to call it once per environment, in parallel inside `ForAll`, and count where each setting is on (respecting `invertValue`). Monitor then showed one call per environment, all at the same time, and the real percentages appeared.

## Try it yourself

1. In Studio: **Advanced tools > Open monitor**. A new tab opens, connected to your Studio session.
2. Do the thing that goes wrong in the app (here: refresh the screen).
3. In Monitor, filter on the call's name, click the row and open the **Response** tab.
4. Copy the response, or the first few items if it's long, and paste it to Claude with what you expected to see.

> Here's the raw response from Monitor for FetchCopilotSettingsSummary. Still 0 % everywhere. Fix it.

The **Details** tab shows duration and status, and a failing call shows up in red.

## Before you paste

A Monitor response can contain your tenant ID, environment IDs, URLs and user names. Use a demo tenant, or remove those values before you paste anything into a chat or a screenshot.

## The point

Same screen, same API, same Claude. The only thing that changed is that I gave it the evidence instead of a screenshot. That works for App checker too: paste the exact error list, not a description of it.
