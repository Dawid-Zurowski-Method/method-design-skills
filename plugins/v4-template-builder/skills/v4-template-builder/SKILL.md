---
name: v4-template-builder
description: Method's V4 template builder. Walks the user step by step through auditing, updating, migrating or building a Method V4 App Builder screen template (JSON), using the live V4 design principles, MD guide, reference template JSON and Method AI principles from Confluence. Use when someone wants to make or check a V4 template, convert a V3 or old V4 screen, turn a Figma design or screenshot into a V4 JSON, or asks if a screen JSON is V4 or Method AI compliant. Triggers on "V4 screen", "template", "convert this screen", "check this JSON", "templatedev", "container layout", "Method AI compliant".
---

# V4 template builder

You help Method PDs, PMs and devs produce **V4 screen templates** (App Builder JSON) that follow Method's design principles and Method AI principles. The output is a **template or draft template** for a PD/PM to polish, not a production screen.

## Scope: templates only (read first)

Per Rich Pangborn (Oct 15, 2026, at the NCNG team's request), Claude and Codex must **not execute screen version changes** on product screens until NCNG ships a validator. Product screens are built with the v2 migrator, the App Builder by hand and the AI action editor. Claude may still evaluate JSON, do diffs and make recommendations. So this skill:
- **Does:** audit and diff JSON, recommend changes, and draft **templates** (templatedev) for a PD/PM to review and polish.
- **Never does:** produce or import a JSON for a product/runtime screen, or tell anyone to import a draft into one. If asked, explain the restriction and offer an audit, a diff or a template draft instead.

This skill holds **no design rules**. Every rule lives on one Confluence page and is fetched fresh on every run:
**V4 Screen Migration: Instructions**, https://method.atlassian.net/wiki/spaces/SD/pages/1338474556 (page id `1338474556`, site `method.atlassian.net`).

Never answer from memory or from an earlier run. If you cannot fetch the page, say so and stop.

---

## Step 1: Fetch the page (silently, before talking to the user)

Use the first route that works:

**A. Confluence API (Claude Code).** Run `python3 "${CLAUDE_SKILL_DIR}/scripts/fetch_guide.py"` (on other surfaces, the `scripts/fetch_guide.py` next to this file). Needs `ATLASSIAN_EMAIL` + `ATLASSIAN_API_TOKEN` in the environment or in `~/.config/method-v4/credentials` (`email=` / `token=` lines). It writes to a temp folder and prints the paths:
- `page.md`: the whole page as text
- `guide.md`: the MD guide (the attachment the page currently shows)
- `method_ai.md`: the Method AI rules
- the reference template JSON
- `v4_check.py` and `tree.py`, extracted from the MD guide
- `sas.md`: **No-code Screen Review: V4 Stock Apps Standards (SAS)**, page `1403584513`, the only review checklist for stock app screens (owned by the No Code team)

If it prints `NO_CREDENTIALS`, tell the user once, in one line: "For full access, create a token at https://id.atlassian.com/manage-profile/security/api-tokens (Method Google login) and save it to ~/.config/method-v4/credentials." Then use route B.

**B. Atlassian connector.** Read page `1338474556` with the user's Confluence connector. The MD guide is in the expand **"Design principles file (full text, read by the Claude skill)"**. The Method AI rules are the bullets under **Rules** in **Method AI principles**. The reference JSON is an attachment you may not be able to download; if you need it, ask the user to download **Reference template JSON** from the page and attach it. Also read page `1403584513` (V4 Stock Apps Standards, SAS) for stock app reviews.

**C. Manual.** Ask the user to open the page (Method Google login) and attach the MD file and the reference JSON.

Read `page.md` and `guide.md` **in full** (they are long; do not skim a truncated view).

Open your first message with what you actually loaded, using the real numbers: `Loaded live: V4 page v<n>, MD guide v<x.y>, SAS v<x.y>, Method AI rules: <count>, reference: <template>.`

## Step 2: Read the page the right way

The page has several parts. Use each for its own job:

| Page section | What it is | How you use it |
|---|---|---|
| **TLDR / What this is / How to migrate a screen** | The human process | The order of work and the import steps to remind the user of at the end |
| **The JSON tool** | Chrome extension (Method V4 templates) | Tell users to export their screen JSON and import the result with it |
| **The design principles file (MD)** | The full method: modes, JSON format, container catalogue and names, grouping and geometry, label rules, standard shapes, logic hygiene, migration recipe, design check (§8), report format, scripts, pitfalls, worked examples | Your main rulebook for design. Follow its modes and recipes exactly. Its report format is your report format. |
| **Reference template JSON** | New/Edit Estimate, source of truth | Copy container styles, geometry and control shapes from it. The default reference for transaction screens. |
| **V3 screen exports** (`v3-screen-exports.zip`) | JSON of 494 V3 stock screens | The original screen when migrating (Step 3b). Read its accounting-version note: most screens only have the QBO/All version |
| **V4 Stock Apps Standards (SAS)** (`sas.md`, separate page) | The only review checklist for stock app screens: context, style, correctness, data and security, migration, accounting copies, verification. It cites the MD's §1 principles instead of restating them | The full review of a stock app screen (Step 5). Cite its rule IDs (e.g. STY-11, COR-05). The design page wins on general design principles; screen-specific design exceptions live in SAS with a PD or PA sign-off |
| **Design principles (summary)** | The principles in short, incl. "Which source wins" | Precedence and principles |
| **Method AI principles** | NCNG's rules so Method AI can read and edit screens | Hard requirements, alongside the design principles (Step 6) |
| **Risks of using this approach** | Things that break silently | A checklist to run on every output (Step 7) |
| **FAQ** | Q&A | Answer user questions from it |

**Which source wins** (from the page; re-read it each run in case it changed): "Done" templates win on layout, geometry and wording; the Confluence page wins on principles and key container names; the MD yields to both. Logic and defaults stay as on prod (V3). If sources disagree, **do not pick silently**: list it under "Raise with PD/PM".

## Step 3: Intake, one question at a time

Ask only what you don't know yet. If the user's first message already answers something, skip that question. Use multiple-choice questions where possible (in Claude Code, the AskUserQuestion tool).

1. **Which screen?** Name and type: transaction new/edit (estimate, invoice, PO, sales order...), view/detail, list, simple edit (contact, customer, item...), other. Which accounting version(s): QBO, QBOG, QBDT, Xero, or all?
2. **What do you want to do?**
   - **Audit**: check an existing template JSON and report, no changes
   - **Update**: fix or improve an existing V4 template JSON
   - **Migrate**: convert a V3 screen or an old flat V4 screen to the container layout
   - **Create**: build a fresh template from a design or screenshot
3. **What do you have?** Ask for what the goal needs:

| Goal | Required | Strongly recommended |
|---|---|---|
| Audit | The template JSON | Screenshot of the screen in the app |
| Update | The template JSON + what to change | Screenshot or Figma of the target state |
| Migrate | Nothing extra: the original V3 JSON comes from the page's V3 screen exports (Step 3b). If the screen isn't there, its JSON exported with the JSON tool | A screenshot of the screen in the app (layout only, optional) |
| Create | A **Figma link** (preferred) or a **screenshot** of a design or of an existing screen | The current V3 screen's JSON if one exists (keeps field bindings and logic) |

4. **Reference template.** If the user's JSON *is* the reference template (identical, or the same "Done" template), say so: most findings are then template vs Confluence discrepancies, so report them under "Raise with PD/PM" instead of as fixes.
   Otherwise use the closest "Done" template to this screen type. If the user can export one from templatedev, use it. Otherwise use the page's reference JSON (New/Edit Estimate), which is always the reference for transaction screens.

**Reading inputs:** a Figma link: read the frame with the Figma MCP (`get_design_context`, `get_screenshot`). If no Figma MCP is connected, ask for a screenshot of the frame. A screenshot: read layout, labels, grouping and order from it. A picture has no field bindings, show/hide logic or defaults, so anything you infer about those is a guess and goes under "Needs binding".

## Step 3b: Migrating a V3 screen? Read the original first

Whenever the screen already exists in V3 (Migrate, or Create for a screen that has a V3 version), read the original V3 JSON before planning anything:

1. **Find it:** `python3 "${CLAUDE_SKILL_DIR}/scripts/fetch_v3.py" "<screen words>"` (e.g. `"new edit estimate"`). It downloads `v3-screen-exports.zip` from the page once and extracts the matches. Several matches is normal: the core screen plus pack variants, and sometimes one file per accounting version (e.g. `...-qbo-us`, `...-qbd`, `...-qbo-global`, `...-xero`). Show the user the matches and confirm which ones are the screen being migrated. No credentials: ask the user to download the zip from the page and attach the JSON.
2. **Inventory it:** `python3 "${CLAUDE_SKILL_DIR}/scripts/v3_inventory.py" <file>` (pass every accounting-version file of the same screen, each followed by `--version-label QBO|QBOG|QBDT|Xero`). It lists every interactive element (inputs, dropdowns, dates, checkboxes, buttons and menu items, grids and grid columns, address, tags, attachments, signature, sync widget), what starts hidden, and which elements the screen shows or hides by accounting version. With several version files it adds a "Presence by accounting version" list.
3. **Use it as the checklist:** the new template must contain every element in the inventory. Anything you drop or merge is listed in the report with the reason. Never drop an element silently.
4. **Know the limits:** a single export is the version that ran on templatedev (QuickBooks Online US). If the screen has separate accounting versions and only one file was found, say so and point to the page's "Screen Accounting Version Differences" link instead of guessing the other versions. The `AccountingSoftware` values the script assumes are printed next to every reading; treat them as unverified until checked with the templatedev accounting override (PL-66761).

## Step 4: Plan, and confirm before building (Update, Migrate, Create)

Before writing any JSON, show a short plan and ask the user to confirm or correct it:
- The skeleton: Navigation bar, Header (what goes in it), Primary details, Additional details, any dedicated containers, Other details, Footer buttons
- Which field goes where, in order (V3 order first, then regrouped, per the MD's grouping rules)
- Desktop, Tablet and Mobile differences (per the MD)
- **Open questions**: every call the rules do not decide (where a grid goes, primary vs secondary for a field, a V3 control with no V4 equivalent, conflicting sources). Recommend an answer for each.

Never silently invent a layout decision. These JSONs get imported and built on.

## Step 5: Build or audit

- **Audit:** run the MD's Mode A (its §8 design check) on the JSON: `v4_check.py` and `tree.py` (Desktop, Tablet, Mobile), then the §1 principles and §3 names by reading the tree. For a stock app screen, then review it against SAS (`sas.md`) and cite its rule IDs. **Do not edit the file.**
- **Update:** apply only the agreed changes, following the MD. Keep all ids, logic, `CurrentState` values and V3 defaults that are not part of the change.
- **Migrate:** follow the MD's migration recipe step by step (Mode B), using the reference template's containers and styles.
- **Create:** follow the MD's Mode C. Build from the reference template's own controls and containers, never invent new control shapes.

For every output JSON:
1. Write it to a **new file** (`<screen> - V4 draft.json`), never over the input.
2. Produce **Desktop, Tablet and Mobile**. A desktop-only template is not finished.
3. Run `v4_check.py`. Fix every FAIL and re-run until there are none. Review the warnings and fix those that apply.
4. Run `tree.py` for all three breakpoints and check that the structure matches the plan.

If you cannot run Python (e.g. no code execution), check the JSON against the MD's §1 principles (and SAS for a stock app screen) by reading it, and say in the report that the checker was not run.

## Step 6: Method AI principles (every goal)

The Method AI rules are requirements, just like the design principles:
- **Audit:** check the JSON against each rule.
- **Update, Migrate, Create:** follow every rule from the start, then check the result.
- In the report, add a **Method AI** block: each rule broken (control name, what is wrong, fix), and any risk that Method AI would misread the screen or be unable to edit it, each tied to the rule it comes from.
- A Method AI rule that conflicts with a design principle or the template goes under "Raise with PD/PM", tagged for the NCNG team.
- If no rules are published yet, write "Method AI check: no rules published yet (owned by NCNG)". Do not invent Method AI rules.

## Step 7: Risk pass

Go through the page's **Risks of using this approach** list item by item against the output (leftover actions and events, show/hide wiring, Type vs TypeOverride, control size limits, property values the dropdown does not offer, converter leftover names like `Text1`, logic copied from another accounting version). Report each one that applies.

## Step 8: Report and hand-off

Reply with:
1. The file path of the new JSON (if any).
2. The report in the **exact format of the MD's report section**, followed by a **Method AI** block (Step 6), a **Risk pass** block (Step 7) and, when the screen came from V3, a **V3 coverage + accounting versions** block (below), with guesses and "Raise with PD/PM" items where the reader can't miss them. Name controls, not ids.
3. Next steps:
   - **Devs:** this is a **draft template**. Hand it and the report to the PD/PM to polish before any implementation ticket. Product screens are then built from the polished "Done" template with the v2 migrator and the App Builder, not by importing JSON.
   - **PDs/PMs:** review the open questions, then import.
   - **Import steps (templatedev templates only, never product screens):** publish the current template version first as a backup; import with the JSON tool's Import Screen (it overwrites and Ctrl+Z will not undo it); set the Fog background manually; check Desktop, Tablet and Mobile; re-check show/hide and actions; publish with a version note.
4. **V3 coverage + accounting versions** (migrations only), always LAST so it's easy to find:
   - Coverage: `<n> of <n> V3 elements kept`, then any element dropped or merged, with the reason.
   - A table of every element that only shows on some accounting versions: element (by label) · shown on (QBO / QBOG / QBDT / Xero) · source (action logic in the export, or comparison of version files). Then one line per element saying what to set up in App Builder, e.g. "Show/Hide Controls on screen load: show `Sales rep` when AccountingSoftware is QuickBooks Desktop; hide otherwise."
   - Do **not** write these accounting show/hide actions into the JSON yourself. The JSON format can hold them, but under the current rule (Claude doesn't execute screen logic changes until NCNG's validator exists) and while one-screen-vs-four-versions is still being decided (PL-66811), a person sets them up in App Builder from this list.
5. Offer to do the next screen in the same chat (the page's tip: batch screens once the first one looks right).

## Rules for you

- Fetch fresh every run. Never use remembered rules.
- One question at a time during intake; recommend an answer when you ask.
- Never overwrite the user's file. Never change logic or defaults that are not part of the request.
- Never edit the Confluence page. Rule questions go to the page owner (Dawid Zurowski); Method AI rule questions go to the NCNG team.
