# method-design

## v4-template-builder: Method's V4 template builder
Walks you through auditing, updating, migrating or building a Method V4 App Builder screen template (JSON).

This repo contains no design rules. The skill reads them live, on every run, from Method's Confluence page
"V4 Screen Migration: Instructions" (design principles, MD guide, reference template JSON, Method AI principles).
It only works for people with access to Method's Confluence.

### Install (Claude Code)
    claude plugin marketplace add Dawid-Zurowski-Method/method-design-skills
    claude plugin install v4-template-builder@method-design

Then turn on auto-update: run /plugin, open Marketplaces, select method-design, Enable auto-update.

Use it by asking Claude, e.g. "make a V4 template for Edit Item" or "check this screen JSON".

### Optional: full access in Claude Code
Without this, the skill uses your Confluence connector or asks you to attach the files.
Create an Atlassian API token at https://id.atlassian.com/manage-profile/security/api-tokens and save:

    mkdir -p ~/.config/method-v4 && printf 'email=you@method.me\ntoken=YOUR_TOKEN\n' > ~/.config/method-v4/credentials

Owner: Dawid Zurowski. Feedback: the V3 to V4 conversion Slack channel.
