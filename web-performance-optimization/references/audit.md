# Audit mode: the rules, the tags, the case index

Read this when: Step 0 answered audit mode, before the first case.

## What an audit is

- It measures, it reads the code, and it proves causes. It **never edits code**.
- It reports, then asks. A yes starts optimize mode: its own plan, its own approval, its own re-measurement of the same cases.
- It reads the project to establish causality, not only to measure. Where a cause can be proven by reading, read it. Where it needs a measurement, name the measurement, say what it would show, then run it.
- **A case that does not apply is not run, never a failure.** Every case carries its tags, and a case outside the project's framework or scope is reported as not run with the reason.

## A symptom is not a finding

Every problem is five fields, in this order. The second is for the person who owns the product, the rest are for the person who owns the code.

1. **Symptom**: the category in two or three words.
2. **You will notice**: the moment they will recognise, with its trigger, in plain words, with no metric name and no jargon: "on first open the hero takes a moment to appear", "when you scroll to the plans table the page stutters", "this heading jumps down a second after the page shows", "after an hour in the dashboard it gets slower until you reload".
3. **Cause**: the mechanism, what actually happens and why it produces that moment.
4. **Location**: the file and line, or the component, hook, query, effect or config key.
5. **Evidence**: what proves this is the cause rather than a guess: the trace, the panel, the build report, the numbers, or the code path itself.

These five fields are the record, and the record lives in the appendix. What the person reads is the three lines in `report.md`: the moment they feel, the reason, and the fix. Write the five fields first, then write the three lines from them, and check that the first line is a moment they would recognise rather than a measurement.

A pass is one line and says what was measured. A not-run case is one line and says why.

## Order and ceilings

- **Order by cause and impact, not by case order.** The biggest real problem is the first of the three findings in layer one, whatever its case id.
- **Three findings in layer one at most.** The rest are appendix rows, and one line in layer one says how many are there.
- One line per case in the case list, in the appendix, for the record.
- No prose report, no essay, no restating the method.

## What counts as a finding

Anything wrong that costs the user something belongs in the report, whether or not they asked about it:

- **Speed they feel**: a wait on first open, on a tap, on a scroll, on a route change.
- **Memory that grows** over a session until the tab is reloaded.
- **Bytes shipped** they pay for on a metered connection.
- **Battery and CPU** spent on animation, timers or work that never stops.
- **Network cost**: requests they did not need, payload they did not use, a poll that never stops.

## The tags

Every case row carries tags in its Applies column:

- `page` - checked on a page the scope named.
- `site` - checked once for the whole site: the build, the host, the headers, the shell.
- `next`, `react`, `html` - the framework the case needs. `react` covers a plain React app, `next` covers both routers, `html` covers a plain HTML/CSS/JS site.

A case tagged `next` is not run on a plain React app, and one tagged `html` is not run on a component framework. Report it as not run, with the tag as the reason.

## The domains

Each domain is one file, and each case says how to detect it and what proves the cause. Read a domain's file only when the scope reaches it.

| Domain | Cases | Read when |
|---|---|---|
| Delivery and network | N1 to N9 | always: every page waits on the network |
| Loading and the critical path | L1 to L10 | always |
| Core Web Vitals | V1 to V7 | always |
| JavaScript and hydration | J1 to J12 | the project ships JavaScript |
| Framework: Next.js and React | F1 to F13 | `next` or `react` |
| Images | I1 to I9 | the page shows an image |
| CSS and fonts | C1 to C9 | always |
| Frames and jank | R1 to R12 | always, and always in optimize mode after a change |
| Memory | M1 to M8 | a session, a route change, a long-lived screen |
| Data and requests | A1 to A12 | the page fetches anything |
| Caching and delivery state | K1 to K9 | `site` scope, or any repeat visit |
| Third-party scripts | T1 to T8 | the page loads a script from another domain |
| Mobile and low-end devices | P1 to P6 | always: a phone is the default target |
| Build and deploy | B1 to B10 | `site` scope, or the first audit of a project |
| DevTools-observable checks | X1 to X9 | always: this is how the other cases are proven |

## Case ids are stable

Ids do not move between audits, so two reports can be compared line by line. When a case is retired, its id is retired with it and the replacement gets a new one. Never reuse an id for a different check.

## What an audit does not do

- It does not fix, refactor, reformat or "while I was there" anything.
- It does not ask which metric to improve before it has measured: it measures, then reports.
- It does not report a case as passing from reading alone when the case needs a browser. It says "not run, needs a browser".
- It does not carry a threshold from memory. See `vitals.md`.
- It does not turn a guess into a finding. No evidence, no line.
