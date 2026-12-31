---
name: web-performance-optimization
description: "Audit or optimize the performance of a web app, and prove every cause. Use when a page or a site is slow, janky, heavy or expensive to load, or when the user asks for a performance audit, Core Web Vitals work, a smaller bundle, fewer or faster requests, a memory or frame rate investigation, or a fix plan: React.js, Next.js or plain HTML/CSS/JS. It opens with a mode gate (audit, or optimize after an audit), then a scope (one page, or the whole site), then one detection pass that returns compact JSON. The audit is a catalogue of cases by domain, each tagged page-level or site-level and by framework, each saying how to detect it and what proves the cause; a case that does not apply is reported as not run, never as a failure. The report leads with a verdict and three findings of three plain lines, then an appendix. Audit mode never edits code: it reports, orders by impact, and asks. No version is pinned and no metric threshold is stated unless it was read from the official source that day."
---

# Web Performance Optimization
Before work, read [lessons.md](lessons.md), and `lessons.local.md` if it exists. Write every new lesson to `lessons.local.md`; the rules are in [LESSONS.md](../LESSONS.md).

A mode gate, a scope, one detection pass, an audit, a report, an approval. Never skip a gate, never report a symptom as a cause, and check each completion criterion before moving on.

## Step 0 - Mode, before anything else

Nothing comes before this question.

**Audit mode, or optimize mode?**

- **Audit mode** measures, reads the project, proves causes and reports. It **never edits code**: it reports, then asks whether to fix.
- **Optimize mode** starts with the same audit and the same report, and only after approval applies a fix plan, then re-measures the same cases the same way and reports the delta. There is no optimize without an audit: a fix without a proven cause is a guess.

**Done when**: the user has named one mode.

## Step 1 - Scope, before detection

Ask **one page, or the whole site**, unless the prompt already answers it. A prompt that names a page is one page; "the app", "the site", "everything" is the whole site. When you skip the question, say in one line which scope you took and why.

Scope decides what the script scans and how deep the audit goes:

- **One page**: the page, the layout and providers it renders inside, and the shared chunks that page loads.
- **Whole site**: every route, the shared shell, the build output, the host configuration and the headers.

Scope is also the main saving: a page audit reads the files that page reaches, and a site audit reads the build report instead of every file.

**Done when**: the scope is written down, with the reason it was not asked when it was not asked.

## Step 2 - Detect, in one pass

Run the script once, from the project root:

`python3 <skill-dir>/scripts/perf_map.py --root . --out .perf/map.json`

It returns compact JSON: the framework and router, the versions it read from the manifest, the pages with their route, file, line count, rendering strategy and flags, the site-level files, the signals it found per file with the case each feeds, and the counts. Do not grep for pages or routes afterwards: the map is the inventory.

A client-rendered app has no route files, so for a Vite or CRA project the map reports the root component its entry mounts as the one page: `index.html` names the module, the module calls `createRoot`, and the component it imports is the page. When the map reports one page that is the root component, that is the app, not a missing route. Folders that hold tool output rather than source are skipped (`.agent`, `.perf`, `.claude`, `.cursor`), so a preview a previous step generated is never mistaken for the app's page. A file name only counts as a page when the word is whole: `ProductPage.tsx` and `product-page.tsx` are pages, `Review.tsx` and `Overview.tsx` are not.

Then write one scratch file, `.perf/run.json`, with the map, the scope, the profile the numbers will be measured at, and every threshold you read from the official source in this run (`vitals.md`). Every later step reads that file instead of going back to the code, so each file is read once in the whole run.

**Done when**: the map exists, the scratch file exists, and the profile is named.

## Step 3 - The audit

Read `audit.md` before the first case: it carries the tags, the two-line rule replaced by the five-field rule, the ordering, and the case index. Then read only the domain files the scope reaches.

1. **Prove the largest problem first.** Start from the trace and the build report, not from the case list: find the biggest cost, then walk the cases that explain it.
2. **Read the code to establish causality.** A measurement says something is slow; the code says why. Where a cause can be proven by reading, read it. Where it needs a measurement, name the measurement and what it would show, then run it.
3. **Attribute every finding to one case, one location and one piece of evidence.** A case that does not apply is not run, with its tag as the reason.
4. **Keep the ceilings**: one finding is five short fields, a pass is one line, a not-run case is one line.

**Done when**: every case in scope has a line, every problem has its five fields, and every finding is ordered by impact.

## Step 4 - The report, and the approval

Write the report to the two layers in `report.md`. Layer one is what the person reads: one sentence of verdict, then at most three findings of three short lines each, the moment they feel, why it happens and the fix, all in the language the conversation is in and with no field names on the page. Layer two is the appendix: every finding with its five data points in this order, Symptom, You will notice, Cause, Location, Evidence, then one line per case, then the counts. Findings are ordered by impact, and the question closes layer one. Audit mode ends there.

**Done when**: the report is delivered and the question is asked. A yes starts Step 5; anything else closes the audit.

## Step 5 - Optimize, only after approval

Only in optimize mode, only after the user answered the question, and only for the findings they approved.

1. Write the plan: each finding, the file and line, the change, and the measurement that will prove it worked. Present it and **wait for approval** if the change is larger than the fix the report named.
2. Make the smallest change that removes the cause. No refactor, no renaming, no "while I was there", and nothing the report did not name.
3. One finding at a time, or one group that shares a cause, so a regression can be attributed.
4. Never remove an existing feature to make a number smaller.

**Done when**: every approved finding is fixed and every fix has a before and after measurement on the same profile.

## Step 6 - Verify and summarize

- Re-run the same cases the same way, on the same device and throttle, and report the delta in `report.md`'s shape.
- Open the page and use it: the numbers moving is not the same as the page feeling better.
- **Ceilings, always**: three findings of three lines in layer one, five data points per finding in the appendix, one line per case, and layer one on one page.

**Done when**: every fixed finding has a before and after, every remaining finding is still listed, and nothing was measured two different ways.

## Hard rules

- **The mode gate comes first**, then the scope, then detection. No case, question or file read precedes them.
- **Audit mode never edits code.** It reports, then asks.
- **A symptom is not a finding.** Five fields or it is not written: symptom, what the user will notice, cause, location, evidence. Those five are the appendix record; the three lines the person reads are written from them.
- **The report speaks the person's language**, and carries none of this file's field names when that language is not English.
- **No cause, no finding.** If the evidence does not prove the mechanism, say what would prove it and leave it open.
- **No version is pinned anywhere**, and no metric threshold is stated that was not read from the official source in this run (`vitals.md`, `versions.md`).
- **A case that does not apply is not run, never a failure**, and the tag is the reason.
- **Order by impact**, never by case id.
- **Costs beyond speed count**: memory that grows, bytes shipped, battery spent, requests that never stop.
- **One detection pass, one scratch file, one profile.** Nothing is read twice, and nothing is compared across two profiles.
- **A finding lives in one file**, the others point at it, and a rule that belongs to another skill is linked, not restated.

## References

Open one when its row says so. Costs are approximate.

| File | Read this when | Cost |
|---|---|---|
| [audit.md](references/audit.md) | Step 3, before the first case: the tags, the finding shape, the order and the case index | about 1.4k |
| [report.md](references/report.md) | Step 4 and Step 6: the report, the severity words, the delta | about 1.5k |
| [vitals.md](references/vitals.md) | any case that touches a metric or a threshold: read the set and the boundaries today | about 1.1k |
| [versions.md](references/versions.md) | any step that touches a framework, a package, a browser API or a tool | about 0.7k |
| [network.md](references/network.md) | always: delivery, headers, compression, redirects, resource hints | about 0.8k |
| [loading.md](references/loading.md) | always: the critical path and what blocks the first paint | about 0.9k |
| [javascript.md](references/javascript.md) | the project ships JavaScript: bundles, splitting, hydration, long tasks | about 1.1k |
| [frameworks.md](references/frameworks.md) | the project is Next.js or React: the framework's own decisions | about 1.2k |
| [data.md](references/data.md) | the page or the render fetches anything: waterfalls, duplicates, polls, bursts | about 1.3k |
| [runtime.md](references/runtime.md) | always, and after every change: dropped frames, forced layout, re-renders | about 1.1k |
| [memory.md](references/memory.md) | a long session, a route change, a live screen, or a tab that grows | about 0.8k |
| [caching.md](references/caching.md) | site scope, a repeat visit, a deploy that some users did not get | about 0.8k |
| [images.md](references/images.md) | the page shows an image, and always when the largest element is one | about 0.7k |
| [css-fonts.md](references/css-fonts.md) | always: render-blocking CSS, unused CSS, font loading and subsetting | about 0.7k |
| [third-party.md](references/third-party.md) | the page loads a script from another domain | about 0.7k |
| [mobile.md](references/mobile.md) | always: the phone is the target, and the profile is the evidence | about 0.5k |
| [build.md](references/build.md) | site scope, or the first audit: what the build ships and what the host does | about 0.8k |
| [devtools.md](references/devtools.md) | always: the panels that prove the other cases, and what to record | about 0.7k |

All eighteen are about 16.7k tokens. A typical audit loads SKILL.md, `audit.md`, `vitals.md`, `data.md`, `runtime.md` and `report.md`, about 8.8k tokens. The domain files are added only when the scope reaches them, and `versions.md` only when a version or an API is named.
