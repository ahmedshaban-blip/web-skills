---
name: web-ads-integration
description: "Integrate ads into a web app, or audit an integration that already exists. Use when the user wants to add, configure or monetize ads on a site: Google Ad Manager with Open Bidding, Google AdSense, Amazon Publisher Services, Ezoic or a house ad server on React.js, Next.js or plain HTML/CSS/JS, with display, in-feed, in-article, native, multiplex, anchor, vignette, web interstitial or rewarded units. It opens with a mode gate, then a framework, a network and an intensity level. Every network it names ships a route file or a bid file, each route declares the formats it serves, and no version is pinned: each is read from the project and the vendor page at run time. Every cause of an ad not appearing is prevented in the code and checked by a pre-flight. It says where the web differs from mobile: AdSense has no test ad units and no rewarded format, site approval gates serving, the interstitial equivalent is a vignette or an Ad Manager web interstitial, and App Open is an app format with no web equivalent."
---
# Web Ads Integration
Before work, read [lessons.md](lessons.md), and `lessons.local.md` if it exists. Write every new lesson to `lessons.local.md`; the rules are in [LESSONS.md](../LESSONS.md).

A mode gate, a framework choice, a network choice, an intensity level, then the work. Never skip a gate, never skip a step, and check each completion criterion before moving on.

**First principle: the network is an adapter, never the page.** One core defines the contract, and every network is one file behind it: a route that fills slots, or a bid source beside a route. Swapping a network, adding a second one, or moving off AdSense is one file plus its entry in `prerequisites.md`, never a change to the core or a page. **Second principle: read, do not remember.** Every fact about a vendor is read on the day, from that vendor's own page: the API, the console steps, the policy, whether a product is beta or invitation-only. Nothing written here replaces that read.

## Step 0 - Mode, before anything else

Nothing comes before this question. Ask it first, before Discover, before the interview, before reading a single file.

**Integration mode, or audit mode?**

- **Integration mode** builds the integration end to end. Continue at Step 1.
- **Audit mode** inspects an existing ad integration and verifies it: one named page, several pages, or every page. It operates on a site that **already has ads**; if Discover finds no ad code, say so and stop, because an audit of an empty site is an integration the user did not ask for. Ask the scope next and audit only what the user named.
- Audit mode's cases, report and rules are in `references/audit.md`; read it before the first check. It **never edits code**: it reports, then asks whether to fix.

Done when the user has named one mode, and in audit mode the scope too.

## Step 1 - Framework, before the rest

Ask this before Discover, and take one or several answers: **React, Next.js, plain HTML/CSS/JS.** Nothing starts until the user answers; the answer decides which adapter, which reference and which audit cases apply.

- **React**: a component over the core, mounted on the client only.
- **Next.js**: a client component plus the tag mounted once in the layout, with the server boundary stated, and which router the user is on.
- **Plain HTML/CSS/JS**: a module script and a slot element per page.
- **More than one**: one adapter per framework, and the plan says so. **Something else** (Vue, Svelte, Astro, a site builder): this skill's adapters do not cover it, so offer the plain HTML route inside that framework and let the user choose.

## Step 2 - Network, before the level

Ask which network or networks, and offer the routes with what each one costs:

- **Ad Manager, with Open Bidding.** One GPT integration, and every partner that bids inside Ad Manager arrives with no partner code on the site. The route to recommend when there is more than one network. `mediation.md`.
- **AdSense.** The simple route: one script, units created in the account, Auto ads available, Google decides what fills. AdSense has no rewarded format and no test ad units.
- **Ezoic.** Their own auction and their own layout engine, one JavaScript integration, their scripts on the page.
- **A house ad server.** The site's own endpoint and the site's own sponsors.
- **Amazon Publisher Services** is a bid source, not a route: it bids into the Ad Manager route. It ships, and its own documentation calls the current Web SDK beta.

Name the shape before building it: **one route**; **one mediator with the other networks inside it** (recommended for several networks); or **separate routes for separate sites**, because two routes on one page is two auctions and the core throws on the second. `networks.md` has the route table, the format matrix with a source per row, and the networks that ship no code here and why.

Done when the route, the shape and any bid source are named, and the user has heard what each one costs.

## Step 3 - Ad intensity, before placement discovery

Ask which level the user wants, and say what each one costs them, not just its name: **Intensive** (the highest revenue, and the reader's experience is the price), **Normal** (revenue and reader experience balanced), **Light** (less revenue, a comfortable read). `intensity.md` has the per-format table for each one.

**Invariant at every level**: no ads before consent resolves, no ads on a page with no content, no ad over a control, no ad that shifts the layout under the reader, and no rewarded unit without an opt-in screen. A level raises frequency and never lifts a rule.

Asked here because it decides how deep discovery goes and what the plan proposes; asking afterwards means analysing the same pages twice. Done when the user has named one level and it is written into the plan.

## Step 4 - Discover

1. `package.json`: the framework and its version, the router, existing ad or consent packages, and the scripts that build and start it. Then the config files: `next.config.*`, `vite.config.*`, the router file, and `index.html` for a plain site.
2. Existing ad code: a search for the AdSense script, `gpt.js`, `googletag`, `adsbygoogle`, `ezstandalone`, `_aps`, a consent platform's loader, and `public/ads.txt`.

**4b. Placement discovery, before any code.** Run `python3 scripts/page_map.py --root . --out .ads/page_map.json` for the inventory: one call, compact JSON, framework, pages, routes and candidates. Do not grep for pages, and open only the candidates it returns.

For a site with no ads yet, propose where they go: `placement.md`. Print the three column table (page, ad type, when it shows) with the trigger as the reader's action, and one line naming the pages left without ads and why, scaled by the level the user chose. **Wait for approval**; no ad code before it.

Write what you find into one scratch file, `.ads/run.json`: the page map, the values the user gave you, the versions you read, and each decision with its reason. Every later step reads that file instead of going back to the code, so each file is read once in the whole run.

Done when the page list, the framework and router, the existing ad and consent code, a flag for an existing ads.txt, the scratch file, and an approved placement proposal all exist.

## Step 5 - Interview

Ask all questions **before writing any code**, in this order. Skip a question only when the prompt or Discover already answers it, and say in one line which question you skipped and why.

**5a. The route, confirmed.** Already answered in Step 2. Confirm it in one line and say what it means for the code: one route file, and a bid file if the user has an APS account. `decisions.md` has the decision test.

**5b. Formats, placement, trigger and caps.** Which of display, in-feed, in-article, native, multiplex, anchor, vignette, web interstitial, rewarded. Name only the formats the chosen route declares: `networks.md` has the matrix, and the core refuses a format its route does not serve. For each format: which pages, where, and which action triggers it. The refresh cap and any frequency cap are **the user's choice**: ask for the numbers and do not propose defaults.

**5d. IDs, from the checklist.** Print `prerequisites.md` for the route the user chose and walk it in order. It says what each value is, the exact page to open, and what to paste back. A missing value stops the step; never invent one or leave a placeholder.

**5e. Consent and ads.txt.** The consent platform (a Google-certified CMP where the regions require one), the regions served, and whether ads.txt is already published.

**5g. Policy gates.** Run the gates in `policy-gates.md` now, before the plan. Site approval and ads.txt come before any placement. Then ask the ad-block question once, never silently: which of the four policies, which action is gated, the notice frequency and the retry, each with the default and the reason in `ad-block-detection.md`.

Done when route, shape, formats, placements, triggers, caps, IDs, consent and ads.txt answers, and the policy gates all have answers.

## Step 6 - Plan

Write a plan artifact listing every file to create or modify, with what changes and why, and the versions you read today with the date. Present it and **wait for explicit approval** before writing code; state which routes, networks and formats are implemented and which are not.

## Step 7 - Execute

In this order, from the approved plan.

1. **The route file.** One: `examples/adsense_route.js`, `examples/admanager_route.js`, `examples/ezoic_route.js` or `examples/house_route.js`. It owns its tag, and its `loadTag` is the only place a script element is created.
2. **The bid file**, only when the user has the account: `examples/aps_bids.js` beside the Ad Manager route.
3. **The core.** `examples/ads_core.js`, with `examples/ads_gate.js`, `examples/ads_show.js` and `examples/ads_diag.js` beside it: the slot registry, the consent and readiness gate that replays a request that arrived early, the show path with one method per format, and the log `adsCore.diagnose()` reads.
4. **The adapter.** One per framework: `examples/html_ads.html`, `examples/react_ads.jsx`, `examples/next_ads.jsx`, all over the core. `frameworks.md` has the rules for each.
5. **The slots and pages**, then **ads.txt** at the site root.

A rewarded trigger calls the rewarded path and nothing else: the reward fires from the slot's granted event, and the opt-in screen is the user's. The per-format table is in `frameworks.md`.

Done when every file in the approved plan exists, every format asked for is one its route declares, and every slot call matches its format.

## Step 8 - Verify and summarize

- **The pre-flight, then the log, before any code.** Run `python3 scripts/preflight.py --root .`: one line per case in `no-show.md`, and a FAIL is a cause of an ad not appearing that the code still has, which you fix or name. Read `adsCore.diagnose()` and `window.__adsLog`: they say what each slot did and why it did not render, and `no-show.md` maps that line to the cause. A project with no ad code gets one line, `NOT RUN | no ad integration in this project`, and no cases: a pre-flight over code that does not exist would invent failures. A route file is allowed to call its vendor's API, because the route owns its tag; only a page or an app component calling it directly is the fault.
- Open the pages in a browser with the console and the route's own inspector, read what came back (`verification.md` has what a fill and a failed fill look like), then write `report.md`'s template. Done when every line of the template has an answer.
- **Ceilings, always**: placement plan one line per page, audit report one line per case, walkthrough one page. No prose reports anywhere.

## Hard rules

- **The mode gate comes first**, then the framework, then the network, then the intensity level. No step, question or file read precedes them, and nothing starts until each is answered.
- **The app's logic is never touched.** The work is additive: ad code plus one connection point, and no edit to flow, navigation, state, routing or business logic. Reach the app the way it already reaches its own objects, never with a new provider, DI registration or singleton, and never a refactor outside the ad surface even when it looks wrong: say it in the walkthrough instead. **An ad never blocks the app**: a slot that is not ready or fails is skipped, and the reader's action completes. `never-touch-the-app.md` has the rule, the case that produced it, and the diff guard.
- **No version is pinned anywhere.** Not in prose, not in a snippet, not in a table. Read it today.
- **Every named network ships code**, a route file or a bid file with the formats it serves declared in it, and **A format is the route's limit, not the network's**: state which formats a route serves, with the source, and never write that a network lacks a format its own documentation lists.
- **One route per site.** Two tags on one page is two auctions, and the core throws on the second route.
- **Audit mode never runs on a site with no ads**, never edits code on its own, and asks no level.
- **No ad request before consent resolves** in a region that requires it, on any route. **The vendor tag loads once**, from the vendor's own domain, never from a copy, a bundler alias or a second loader.
- **Slots are destroyed when their page unmounts**, one element never carries two slots, and a slot reserves its height before the ad fills.
- **Refresh and frequency caps are the user's numbers**, with no default and no recommendation. **No invented ID and no real-looking placeholder**: a missing value stops the plan.
- **No code before plan approval**, no ad code before the placement proposal is approved, and **never remove an existing dependency**: take the page inventory from the script and the routes, not from reading every file.

- **No request is dropped.** A define or a show that arrives before consent, or before the tag, is queued and replayed, and every slot says why it did not render. Silence is a defect, not a state.
- **A test ad that renders means the code is sound, and the pre-flight proves the code carries the preventions**: what is left is demand, approval, ads.txt or a line item, and the walkthrough says so instead of changing code.
- **Fill is not promised**: the code is guaranteed to work, the network decides whether an ad is served, and the plan and the walkthrough say so. **Each rule lives in one file**, the others point at it, and an unknown value is a question for the user, not an inference from the project.

## References

Open one when its row says so. Costs are approximate.

| File | Read this when | Cost |
|---|---|---|
| [decisions.md](references/decisions.md) | Step 5a: which route, and what each one really covers | about 1.1k |
| [networks.md](references/networks.md) | Step 2: the routes, the formats with their sources, the shapes, and what ships where | about 1.9k |
| [mediation.md](references/mediation.md) | Step 2 chose Ad Manager with partners inside: Open Bidding, the group, ads.txt, the warnings | about 0.9k |
| [architecture.md](references/architecture.md) | Step 6 and Step 7: the core, the route and bid contract, and the one loader | about 1.3k |
| [frameworks.md](references/frameworks.md) | Step 7: per-format wiring and the React, Next.js and HTML rules | about 1.5k |
| [consent.md](references/consent.md) | Step 5e and Step 7: the CMP, the regions, and the gate before any request | about 0.9k |
| [prerequisites.md](references/prerequisites.md) | Step 5d: every value, the exact page, and what to paste back, per route | about 1.5k |
| [placement.md](references/placement.md) | Step 4b: which page carries which format, cheaply | about 0.8k |
| [intensity.md](references/intensity.md) | Step 3: what each level changes, and what it never changes | about 0.9k |
| [policy-gates.md](references/policy-gates.md) | Step 5g: gates that stop a plan before any ad code | about 0.7k |
| [ad-block-detection.md](references/ad-block-detection.md) | Step 5g and Step 7: the three techniques, why two must agree, the four policies, and the policy reading | about 1.3k |
| [no-show.md](references/no-show.md) | Step 8 and audit mode: every cause of an ad not appearing, what you see, the prevention, and the check | about 2.9k |
| [never-touch-the-app.md](references/never-touch-the-app.md) | Step 6 and Step 7: the additive rule, the app's own access pattern, and the diff guard | about 0.9k |
| [verification.md](references/verification.md) | Step 8: proving ads serve on each route, and what a failed fill looks like | about 1.2k |
| [versions.md](references/versions.md) | any step that touches a dependency or an API: read it today | about 0.8k |
| [report.md](references/report.md) | Step 8: the walkthrough template | about 0.4k |
| [audit.md](references/audit.md) | Step 0 audit mode: the cases, the report, and the no-edit rule | about 2.3k |

All seventeen are about 21.4k tokens. A typical run loads SKILL.md, `networks.md`, `architecture.md`, `frameworks.md`, `no-show.md`, `never-touch-the-app.md` and `report.md`, about 12.7k tokens. `consent.md` and `prerequisites.md` are added when they apply, `mediation.md` only on the mediator route, `audit.md` only in audit mode, and `placement.md` plus `intensity.md` only when a placement plan is built.
