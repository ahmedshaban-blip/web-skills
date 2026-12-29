---
name: web-ads-integration
description: "Integrate ads into a web app, or audit an integration that already exists. Use when the user wants to add, configure or monetize ads on a site: Google AdSense or Google Ad Manager on React.js, Next.js or plain HTML/CSS/JS, with display, in-feed, in-article, anchor, vignette, web interstitial or rewarded units, plus the consent platform and ads.txt. It opens with a mode gate (integration, or an audit of an existing integration), then a framework choice, then an ad intensity level. It pins no versions: every framework version and every vendor API is read from the project and the vendor's own page at run time. It states plainly where the web differs from mobile: AdSense publishes no test ad units, site approval gates serving, AdSense has no rewarded format, and the interstitial equivalent is a vignette or an Ad Manager web interstitial."
---

# Web Ads Integration

A mode gate, a framework choice, an intensity level, then the work. Never skip a gate, never skip a step, and check each completion criterion before moving on.

## Step 0 - Mode, before anything else

Nothing comes before this question. Ask it first, before Discover, before the interview, before reading a single file.

**Integration mode, or audit mode?**

- **Integration mode** builds the integration end to end. Continue at Step 1.
- **Audit mode** inspects an existing ad integration and verifies it: one named page, several pages, or every page. It operates on a site that **already has ads**; if Discover finds no ad code, say so and stop, because an audit of an empty site is an integration the user did not ask for. Ask the scope next and audit only what the user named.
- Audit mode's cases, report and rules are in `references/audit.md`; read it before the first check. It **never edits code**: it reports, then asks whether to fix.

**Done when**: the user has named one mode, and in audit mode the scope too.

## Scope, said plainly

- **Google AdSense** (display, in-feed, in-article, multiplex, plus Auto ads) and **Google Ad Manager** (GPT in-page slots, web interstitial, rewarded, native) are both implemented end to end here.
- **React, Next.js and plain HTML/CSS/JS** are three adapters over one core, not one adapter with a flag. `architecture.md` has the contract.
- **Out of scope**: mobile app SDKs, AMP pages (they need AdSense's AMP code, not this one), server-side ad insertion, and any network not named here. **Other networks** (Ezoic, Mediavine, Raptive, Amazon Publisher, a house ad server) are **planned, no implementation ships**: they inject their own script and own the slot, so the work is a script plus a policy review, not code from here.
- **No version is pinned here**: read the framework's version from the project, and the vendor's current API from the vendor's own page, every time (`versions.md`).

## Step 1 - Framework, before the rest

Ask this before Discover, and take one or several answers: **React, Next.js, plain HTML/CSS/JS.** Nothing starts until the user answers; the answer decides which adapter, which reference and which audit cases apply.

- **React**: a component over the core, mounted on the client only.
- **Next.js**: a client component plus `next/script`, with the server boundary stated. The app router and the pages router are different enough to say which one the user is on.
- **Plain HTML/CSS/JS**: a script tag and a slot element per page.
- **More than one**: one adapter per framework, and the plan says so.
- **Something else** (Vue, Svelte, Astro, a site builder): say that this skill's adapters do not cover it, offer the plain HTML route inside that framework, and let the user choose.

## Step 2 - Ad intensity, before placement discovery

Ask which level the user wants, and say what each one costs them, not just its name:

- **Intensive**: the highest revenue, ads in as many places as possible, and the reader's experience is the price.
- **Normal**: revenue and reader experience balanced.
- **Light**: less revenue, a comfortable read.

The level changes frequency, never the safety rules; `intensity.md` has the per-format table for each one.

**Invariant at every level**: no ads before consent resolves, no ads on a page with no content, no ad over a control, no ad that shifts the layout under the reader, and no rewarded unit without an opt-in screen. A level raises frequency and never lifts a rule.

Asked here because it decides how deep discovery goes and what the plan proposes; asking afterwards means analysing the same pages twice. Done when the user has named one level and it is written into the plan.

## Step 3 - Discover

1. `package.json`: the framework and its version, the router, existing ad or consent packages, and the scripts that build and start it.
2. Config files: `next.config.*`, `vite.config.*`, the router file, and `index.html` for a plain site.
3. Existing ad code: a search for the AdSense script, `gpt.js`, `googletag`, `adsbygoogle`, a consent platform's loader, and `public/ads.txt`.

### 3b. Placement discovery, before any code
Run `python3 scripts/page_map.py --root . --out .ads/page_map.json` for the inventory: one call, compact JSON, framework, pages, routes and candidates. Do not grep for pages, and open only the candidates it returns.

For a site with no ads yet, propose where they go: `placement.md`. Print the three column table (page, ad type, when it shows) with the trigger as the reader's action, and one line naming the pages left without ads and why, scaled by the level the user chose. **Wait for approval**; no ad code before it.

Write what you find into one scratch file, `.ads/run.json`: the page map, the values the user gave you, the versions you read, and each decision with its reason. Every later step reads that file instead of going back to the code, so each file is read once in the whole run.

**Done when**: the page list, the framework and router, the existing ad and consent code, a flag for an existing ads.txt, the scratch file, and an approved placement proposal.

## Step 4 - Interview

Ask all questions **before writing any code**, in this order. Skip a question only when the prompt or Discover already answers it, and say in one line which question you skipped and why.

### 4a. AdSense, Ad Manager, or both
Ask it before the format list. `decisions.md` has the decision test. The answer decides whether the user needs an account review, a line item, or both.

### 4b. Network and formats
Which of display, in-feed, in-article, anchor, vignette, web interstitial, rewarded. Name only the formats that route really has: rewarded and the web interstitial are Ad Manager, anchor and vignette are AdSense Auto ads.

### 4c. Placement, trigger and refresh caps
For each format: which pages, where, and which action triggers it. The refresh cap and any frequency cap are **the user's choice**: ask for the numbers and do not propose defaults.

### 4d. IDs, from the checklist
Print `prerequisites.md` for the route the user chose and walk it in order. It says what each value is, the exact page to open, and what to paste back. A missing value stops the step; never invent one or leave a placeholder.

### 4e. Consent and ads.txt
The consent platform (a Google-certified CMP where the regions require one), the regions served, and whether ads.txt is already published.

### 4g. Policy gates
Run the gates in `policy-gates.md` now, before the plan. Site approval and ads.txt come before any placement.

**Done when**: route, formats, placements, triggers, caps, IDs, consent and ads.txt answers, and the policy gates all have answers.

## Step 5 - Plan

Write a plan artifact listing every file to create or modify, with what changes and why, and the versions you read today with the date. Present it and **wait for explicit approval** before writing code; state which frameworks and formats are implemented and which are only planned.

## Step 6 - Execute

In this order, from the approved plan.

1. **The script, once.** The vendor tag in one place, loaded once per page (`architecture.md`).
2. **Consent before any request.** The gate the page already has, or the CMP the user chose; no request goes out while it is unresolved (`consent.md`).
3. **The core.** `ads_core.js` from `examples/ads_core.js`: the formats, the slot registry, the gate, and the one initialization.
4. **The adapter.** One per framework: `examples/html_ads.html`, `examples/react_ads.jsx`, `examples/next_ads.jsx`, all over the core. `frameworks.md` has the rules for each.
5. **The slots and pages**, then **ads.txt** at the site root.

A rewarded trigger calls the rewarded path and nothing else: the reward fires from the slot's granted event, and the opt-in screen is the user's. The per-format table is in `frameworks.md`.

**Done when**: every file in the approved plan exists, and every slot call matches its format.

## Step 7 - Verify and summarize

- Open the pages in a browser with the console and the vendor's own inspector, read what came back (`verification.md` has what a fill and a failed fill look like), then write `report.md`'s template. Done when every line of the template has an answer.
- **Ceilings, always**: placement plan one line per page, audit report one line per case, walkthrough one page. No prose reports anywhere.

## Hard rules

- **The mode gate comes first**, then the framework, then the intensity level. No step, question or file read precedes them, and nothing starts until each is answered.
- **No version is pinned anywhere.** Not in prose, not in a snippet, not in a table. Read it today.
- **Audit mode never runs on a site with no ads**, never edits code on its own, and asks no level: it reads which level the site behaves like and reports it.
- **Consent before the first ad request**, and no ad request from a page that has not resolved consent in a region that requires it.
- **The vendor tag loads once**, from the vendor's own domain, never from a copy, a bundler alias or a second loader.
- **Slots are destroyed when their page unmounts**, and one element never carries two slots.
- **A slot reserves its height before the ad fills**, so nothing shifts under the reader.
- **Refresh and frequency caps are the user's numbers.** No default, no recommendation.
- **No invented ID and no real-looking placeholder.** A missing value stops the plan.
- **No code before plan approval**, and no ad code before the placement proposal is approved.
- **Never remove an existing dependency**, and take the page inventory from the script and the routes, not from reading every file.
- **A network or format this skill does not implement is labelled as planned**, in the plan and in the walkthrough.
- **Each rule lives in one file**, the others point at it, and when a value is unknown you ask the user rather than searching the project to infer it.

## References

Open one when its row says so. Costs are approximate.

| File | Read this when | Cost |
|---|---|---|
| [decisions.md](references/decisions.md) | Step 4a: AdSense, Ad Manager or both, and what each route really covers | about 0.8k |
| [architecture.md](references/architecture.md) | Step 5 and Step 6: the core, the adapter contract and the one script loader | about 0.7k |
| [frameworks.md](references/frameworks.md) | Step 6: per-format wiring and the React, Next.js and HTML rules | about 1.1k |
| [consent.md](references/consent.md) | Step 4e and Step 6: the CMP, the regions, and the gate before any request | about 0.8k |
| [prerequisites.md](references/prerequisites.md) | Step 4d: every ID, the exact page, and what to paste back | about 0.9k |
| [placement.md](references/placement.md) | Step 3b: which page carries which format, cheaply | about 0.8k |
| [intensity.md](references/intensity.md) | Step 2: what each level changes, and what it never changes | about 0.9k |
| [policy-gates.md](references/policy-gates.md) | Step 4g: gates that stop a plan before any ad code | about 0.7k |
| [verification.md](references/verification.md) | Step 7: proving ads serve, and what a failed fill looks like | about 0.8k |
| [versions.md](references/versions.md) | any step that touches a dependency or an API: read it today | about 0.6k |
| [report.md](references/report.md) | Step 7: the walkthrough template | about 0.3k |
| [audit.md](references/audit.md) | Step 0 audit mode: the cases, the report, and the no-edit rule | about 1.9k |

All twelve are about 10.3k tokens. A typical run loads SKILL.md, `architecture.md`, `frameworks.md` and `report.md`, about 5k tokens. `consent.md` and `prerequisites.md` are added when they apply, `audit.md` only in audit mode, and `placement.md` plus `intensity.md` only when a placement plan is built.
