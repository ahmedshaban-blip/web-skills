# Removed skill rules

Skills carry no line cap, so a rule leaves a `SKILL.md` only because the rule was
wrong, never because the file was full. Growth is by promotion: the detail moves
into a reference and a pointer line stays behind.

This file is where a rule that leaves a `SKILL.md` is declared.
`tools/validate-lessons.mjs` compares every `SKILL.md` with its version on the
base branch and fails on a rule that disappeared without an entry here.

## What counts as a rule

A list item (`* `, `- `, `1. `) or a table row. Headings, prose and fenced code
are structure and are not compared.

A rule that is only reworded is still the same rule and needs no entry: the check
recognises it when at least 70% of its words survive in one line of the new file.
Below that, declare it.

## Format

| Skill | Rule that left | Where it went | Why | Date |
| --- | --- | --- | --- | --- |
| `skill-name` | the old line, enough of it to identify | `references/file.md` when it moved, or `reworded: <old> -> <new>` | one short reason | YYYY-MM-DD |

## Declarations

| Skill | Rule that left | Where it went | Why | Date |
| --- | --- | --- | --- | --- |
| `web-hillclimb` | The URL/route, page and states to review (empty, loading, error, RTL if supported, plus any Modals, Drawers, Dropdowns, or Tabs inside the page), exclusions, and the user's complaint. | the gate template in `SKILL.md` (`### Send the gate exactly as written`), items 1-4 | the setup question is now a numbered line in a verbatim template the agent pastes unchanged | 2026-12-31 |
| `web-hillclimb` | Target viewports: defaults are Chromium `desktop` (1440×900) and `mobile` (390×844); `tablet` (768×1024) is available. Keep these fixed through the climb. | the gate template, item 5 (`5.1`-`5.3`) | same options, now one numbered line each | 2026-12-31 |
| `web-hillclimb` | Theme behavior: CSS `prefers-color-scheme` (`light,dark`). Custom in-app toggles may need a deterministic route/storage state. | the gate template, item 6 (`6.1`-`6.2`) | same options, now one numbered line each | 2026-12-31 |
| `web-hillclimb` | Capture language/locale (`--locale en-US`, `--locale ar-EG`); the browser context and `manifest.json` record it per capture. | the gate template, item 7 (`7.1`-`7.2`) | same options, now one numbered line each | 2026-12-31 |
| `web-hillclimb` | Reviewer identity/window, 3–5 criteria with concrete success definitions, and a budget (4 rounds by default). | the gate template, items 8-10 | the three questions stay, each on its own numbered line | 2026-12-31 |
| `web-hillclimb` | - different → `dom fingerprint: 2 of 4 capture(s) differ from round 1` | removed: the DOM fingerprint and its per-round comparison are gone, `rounds/<label>/dom.json` with them | the warning was noise: a CSS-only change left the fingerprint identical and the agent read a false alarm | 2026-12-31 |
| `web-hillclimb` | - identical → `DOM UNCHANGED: all 4 capture(s) have the same structure and labels as round 1. If you changed the markup, the edit did not reach the page: check the dev server and capture again before judging these images. A CSS-only change looks exactly like this.` | removed: no `DOM UNCHANGED` warning is printed any more; the smart wait (`networkidle` + DOM quiet) is unchanged | same reason: it claimed the edit never reached the page when only the styling had changed | 2026-12-31 |
| `web-hillclimb` | 2. **The page is quiet.** Playwright waits for `networkidle`, then a `MutationObserver` waits for the DOM to stop changing for 500ms, and the run prints `page ready : light/desktop network idle + DOM stable in 0.8s`. `--load-timeout` (default 20000) is only the ceiling: a warm page is ready in well under a second, a slow one gives up at the deadline and says `gave up after 20.0s (network never went idle or the DOM kept changing)`. | reworded: the wait is now `networkidle`, then a pixel-stability sample every `--pixel-poll-ms` with `--dom-quiet-ms` as the window and `--settle-ceiling-ms` as the ceiling for a page that never stops moving | the DOM alone made a ticking page burn the whole 20s ceiling on every capture; the pixels are what a person sees | 2026-12-31 |
| `clean-arch-react` | - If any check fails, route back to [clean-arch-router](../clean-arch-router/SKILL.md). | reworded: the gate now stops and reports the failing check, because no such skill exists in this repository | a fallback that cannot be followed is worse than none | 2026-12-31 |
| `clean-arch-react` | - an approval markdown file exists under [`plans/`](../../../plans/) | `plans/<feature>-clean-arch.md` inside the project, committed with it | the old path resolved outside the repository and could not be created by an unprivileged user | 2026-12-31 |
| `clean-arch-react` | - the user explicitly approved that plan | reworded: approval is a line in the plan and a message from that owner, and an unattended run never approves its own plan | "explicitly approved" had no defined evidence | 2026-12-31 |
| `clean-arch-nextjs` | - If any check fails, route back to [clean-arch-router](../clean-arch-router/SKILL.md). | reworded: the gate now stops and reports the failing check, because no such skill exists in this repository | same dead fallback as its React sibling | 2026-12-31 |
| `clean-arch-nextjs` | - an approval markdown file exists under [`plans/`](../../../plans/) | `plans/<feature>-clean-arch.md` inside the project, committed with it | the old path resolved outside the repository | 2026-12-31 |
| `clean-arch-nextjs` | - the user explicitly approved that plan | reworded: approval is a line in the plan and a message from that owner, and an unattended run never approves its own plan | "explicitly approved" had no defined evidence | 2026-12-31 |

