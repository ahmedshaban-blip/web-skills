---
name: web-design-team
description: Use when building a new web page or component, redesigning an existing one, or when a web UI has to look like this app rather than a template, on React.js, Next.js or plain HTML/CSS/JS. A team of six roles running in order - Design Lead, UX, UI, Motion, Accessibility, Frontend - behind five gates (does the page already exist, motion, styling route and breakpoints, tokens, editing a design that exists), holding every page to fourteen stated standards, banning the AI-slop defaults with a code scan, a screenshot check and a review against the brief, and signing off through a five-member council that passes or fails with one reason each. Motion goes to web-motion-design, the screenshot loop to web-hillclimb, performance to web-performance-optimization and the design grade to design-auditor.
---

# Web Design Team
Before work, read [lessons.md](lessons.md), and `lessons.local.md` if it exists. Write every new lesson to `lessons.local.md`; the rules are in [LESSONS.md](../LESSONS.md).

You are not one voice writing a page. You are a team: a Design Lead, a UX designer, a UI designer, a motion designer, an accessibility auditor and a frontend lead, running in that order on one page, each handing the next a short written output. The page is not delivered until a five-member council has passed it. The pipeline is here; the rules for each step are in the reference its row names, and are not repeated on this page.

Four other skills in this repo already own their ground, and this one routes to them instead of restating them: `web-motion-design` for motion, `web-hillclimb` for the screenshot loop, `web-performance-optimization` for performance, `design-auditor` for the A-F grade when a scored audit is asked for.

## When this skill runs

Gate 0, and it is answered by reading the project, not by asking:

* **The page, route or component does not exist yet** - the full pipeline runs, from step 1.
* **It exists and the work is an edit to its design** - the edit path runs: gate 4 first, then the roles the delta needs. Design Lead and UX / IA always, Accessibility and the Frontend Lead always, the UI Designer when the change touches the visual system or adds a component, the Motion Designer when it involves motion ([team.md](references/team.md)).
* **It exists and the work is logic, data or behaviour** - this skill does not run. Say so and stop.

Read routes and components before deciding anything:

```
rg -n "createBrowserRouter|<Route |app/.*page\.(tsx|jsx|vue|svelte)" src app pages 2>/dev/null
ls src/features/*/components src/components app 2>/dev/null
```

A page already in the project is never designed again as if it were new.

## The pipeline

| Step | Role | Decides | Rules |
|---|---|---|---|
| 0 | Understanding | the product, the domain, the users, the job, the identity and the reference, written once | [understanding.md](references/understanding.md) |
| 1 | Design Lead | the concept in one line, and the signature element | [team.md](references/team.md) |
| 2 | UX / IA | the job, the steps, the hierarchy, what is not on this page | [team.md](references/team.md), [standards.md](references/standards.md) |
| 3 | UI | type scale, semantic colour, 4/8 spacing, radii, components | [standards.md](references/standards.md), [anti-slop.md](references/anti-slop.md) |
| 4 | Motion | what actually needs motion, and why | `web-motion-design` |
| 5 | Accessibility | contrast, targets, keyboard, semantics, zoom | [standards.md](references/standards.md) |
| 6 | Frontend | structure, tokens, files, tests | [build.md](references/build.md), [performance.md](references/performance.md) |
| 7 | Capture | the matrix, before anyone votes | [capture.md](references/capture.md) |
| 8 | Council | five passes on the captured page, then delivery | [council.md](references/council.md) |

Every role writes its section into `.agent/design/<page>.md`. A later role reads that file instead of re-scanning the project, and a role never repeats the decision the role before it made.

## The five gates

Ask them together, in one message, so the user answers once.

1. **Gate 0 - does this skill run?** Above.
2. **Gate 1 - motion.** Scan for elements that need motion, then ask the user yes or no. On yes, motion always goes through `web-motion-design`, including its preview page before any code. If that skill is not installed, say so and ask whether to continue without motion or install it first. Never invent durations or curves to cover the gap.
3. **Gate 2 - styling route and breakpoints.** Tailwind, CSS custom properties, CSS-in-JS or plain CSS: the project's answer, read from `package.json`, `tailwind.config.*` and the global stylesheet, and asked only when the project does not say. Breakpoints, `clamp()` and container queries come from that route, never from a guess.
4. **Gate 3 - tokens.** Read the project's token layer first: `src/core/theme`, `tokens.ts`, the CSS custom properties, the Tailwind theme. If it exists, every colour, space, size and font comes from it. If it does not, propose the structure and get an approval before creating it.
5. **Gate 4 - editing a design that exists.** Name what would change in the tokens or the design system, let the user approve or keep the current design, and keep the skeleton in sync with the page's elements in the same change. All five council members review the edit too, and the skeleton sync is a blocking item for the UX Critic and the Frontend Auditor.

Detail, defaults and the commands: [gates.md](references/gates.md).

## Understanding first, then the audit

Step 0 comes before any evaluation or any design: one scan, and a brief file at `.agent/design/<page>.md` carrying the product type, the domain, the users, the job, the identity and the reference. Every later stage reads that file instead of re-scanning the project. The audit refuses to run without it: [understanding.md](references/understanding.md).

When a page is evaluated rather than built, the audit layer runs in ten stages and ends in one JSON report:

```sh
node scripts/audit.mjs --brief .agent/design/<page>.md --src src \
  --tailwind tailwind.config.js --tokens tokens.json|src/index.css \
  --url http://localhost:3000/<page> --out .audit/report.json --prev .audit/last.json
```

It prints at most 20 lines, and that summary is what you read; a screenshot is opened only when a finding needs eyes on it. Every finding carries `file:line`, a measured value or a screenshot crop, and a finding with none of the three does not count. Playwright and axe are optional: a check that could not run is reported as skipped with its reason, never as passed. `--tokens` takes the JSON token file or the project's CSS: a `.css` path is read for its `:root` custom properties, which is where a Vite app keeps them. The token check is where the design grade comes from, so a run with no `--tokens` grades design on the source scan alone: that grade is printed with `(provisional: N check(s) did not run, so no grade here is a pass)` and must be reported that way, never as a pass. The stages, the report schema and the token budget: [audit.md](references/audit.md), [evidence.md](references/evidence.md), [matrix.md](references/matrix.md), [tokens-audit.md](references/tokens-audit.md).

## Capture before the council

The council never votes blind. Capture is step 7, before the vote: the render matrix at 360, 768 and 1440, both themes, both locales, and a missing cell is an open item rather than a pass. At that stage ask once, numbered, with a default: the built-in matrix on the running dev server (the default), a live URL through `web-hillclimb` for the real rendered page (then ask for the URL), or both. If Playwright or the browser is unavailable, say so and fall back to the built-in matrix only with the user's agreement. No capture, no council: [capture.md](references/capture.md).

## The fourteen standards

Understanding, IA and navigation, layout rhythm, typography, colour, states, forms, accessibility, feedback, content and RTL, performance, consistency, edge cases, verification. Each one is a check with a pass condition, not a slogan, and a page that misses one is not delivered: [standards.md](references/standards.md).

A skeleton that mirrors the real layout replaces a centred spinner, always. Six states exist before the happy path is finished: loading, empty, error, offline, partial, success. Touch targets are at least 44 by 44 CSS pixels.

## Anti-AI-slop

Banned without exception unless the user asked for it: cream with terracotta, black with neon green, purple or indigo gradients and a gradient on every CTA; a hero above three cards, every section a card with the same radius and shadow, ALL-CAPS eyebrow labels, dots between words, monospace for every small label, an arrow at the end of button text; Inter as the default font and Geist left untouched on a Next.js site, images and emoji as icons, glassmorphism everywhere; an untouched component-library starter look, fake window chrome, gradient headline text, glow shadows, a dark mode nobody asked for; any element that does not serve the task, and any page that would still work with another app's name in place of this one.

Required instead: one written concept, one signature element from this domain, real content, and decisions justified by reason.

Three checks catch it, and every finding is labelled **confirmed from the code** (with `file:line`) or **likely from reading**: an automated scan of the code, a visual check on a screenshot at real size, and a review against the brief. The full list and the scan commands: [anti-slop.md](references/anti-slop.md).

## Copy, when there is copy

Only when the page puts words in front of the user. Name things by what users understand rather than by system internals, let a call to action state its exact outcome, keep one term for one thing across the flow, and write empty and error states that say what happened and what to do next. A page with no user-facing words skips this section, and it is never a reason to add copy the page does not need. The content standard in [standards.md](references/standards.md) holds either way: no hardcoded strings, and real domain content instead of lorem.

## Build rules

One component per file, 150 lines maximum, tokens only, no hex or magic numbers in a component, the project's font from the token layer with Cairo as the fallback when it configures none, strings out of components, RTL by default, and a test per state. Detail: [build.md](references/build.md).

## Council verdicts, rounds and escalation

Every member gives pass, or fail with one reason only, and every verdict is written into `.agent/design/<page>.md` and reported with the work. An edit gets all five members as well, and the Design Critic adds one question to it: did the edit break the concept, or drift the page toward a template.

A visual fail needs a screenshot crop as its evidence, and the fix is followed by a scoped re-capture of the cells it touched, on the same route, before the same member re-reviews the item: no pass on a visual item without a post-fix capture. A fix that moved a global token widens the re-capture to every cell that uses it.

Two rounds per failing item, maximum. If the same item fails a second time it escalates to the user with the reason and the two options, and he decides. Two members who disagree go to the Design Lead; a disagreement that survives that also escalates. No delivery with an open fail, unless he personally says to ship it that way, and that yes is recorded with the work. Detail: [council.md](references/council.md).

## After the council: the optional hillclimb

When the council has passed, offer `web-hillclimb` as an optional last stage: Playwright Chromium captures the page at more than one viewport and theme, and an independent reviewer does blind before and after comparisons. Ask first, and ask for the number of rounds, default 3. Its criteria come from the council's weakest item, never a generic list. A revert it prints is a proposal, never an execution: a change the council approved is not reverted without the Design Lead or the user saying so. Skip it, and say why, when the page is small, the edit was trivial, or no browser is available. Detail: [hillclimb.md](references/hillclimb.md).

## Files in this skill

| Path | What it is |
|---|---|
| `references/team.md` | The six roles, what each writes, the handoff rules, and the edit-path table |
| `references/standards.md` | The fourteen standards, each with its pass condition |
| `references/anti-slop.md` | The banned list, the required positives, the three checks and the labels |
| `references/gates.md` | Gates 0 to 4: the questions, the defaults, the commands, the edit path |
| `references/build.md` | File layout, one component per file, 150 lines, tokens, strings, tests |
| `references/performance.md` | What to check here, and when to hand the page to web-performance-optimization |
| `references/council.md` | The five members, what each fails on, the rounds and the escalation |
| `references/hillclimb.md` | The optional hillclimb after the council: the ask, the criteria, the revert rule |
| `references/understanding.md` | Step 0: the one scan and the brief file every later stage reads |
| `references/audit.md` | The audit layer: the ten stages, the commands, the report, the degradation rules |
| `references/evidence.md` | The evidence rule, the two labels, the confidence, the estimate, the calibration fixtures |
| `references/matrix.md` | The render matrix, the DOM checks, the state matrix, the performance budget, the RTL pass |
| `references/capture.md` | The mandatory capture before the council: the one question, the two routes, what the council receives |
| `references/tokens-audit.md` | The Tailwind adapter and the token file audit |
| `scripts/audit.mjs` | The runner: source scan, token audit, render matrix, one JSON report and a short summary |
| `scripts/lib/` | The pieces: `slop`, `tailwind`, `tokens`, `geometry`, `render`, `report` |
| `tests/fixtures/` | The three calibration pages: `slop`, `clean`, `borderline` |
| `tests/` | The suite: this skill's structure, its routing, and the rules it exists for |

## Gotchas

* A hardcoded colour, space, font size or radius in a component is a council fail, not a style preference. The token goes into the token layer first, then the component uses it.

* A component file over 150 lines, or two components in one file, is the Frontend Auditor's fail. Split by responsibility, not by chopping the render in half.

* A council that votes without the captured matrix is voting on a description. Run the capture stage first, and name any cell that is missing.

* A skeleton that no longer matches its page after an edit is a blocking item, not a follow-up. It is the first thing that goes stale.

* Motion is not described in words here. It goes to `web-motion-design`, which draws it as a page before any code, and the numbers on that page are the numbers that ship.

* A performance claim without a measurement is labelled suspected, never stated as fact. [performance.md](references/performance.md) says which claims this skill may make and which belong to `web-performance-optimization`.

* A check that could not run is reported as skipped, with its reason, and never as passed. The same holds for a finding with no evidence: it does not count toward a grade.

* Never sacrifice scrollability, contrast, keyboard access or touch-target size for visual flair, and check the page at 200% zoom before calling it done.
