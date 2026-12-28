# Troubleshooting

## Playwright capture

| Symptom | Fix |
|---|---|
| `node` not found | Install Node.js 18+ and reopen the shell. |
| Playwright module not found | From the web project root run `npm install -D playwright`. |
| Chromium executable missing | Run `npx playwright install chromium`. |
| `net::ERR_CONNECTION_REFUSED` | Start the dev server, confirm its actual port, and pass the complete local URL. |
| Navigation timed out or blank image | Open the URL manually, check the server logs, use `--wait-selector` for a stable element, and check authentication/redirects. |
| Theme did not switch | Playwright emulates `prefers-color-scheme`; it does not operate a custom theme toggle. Set that UI state deterministically. |
| Screenshot differs between rounds | Fix content, fonts, locale, viewport, animation, clock, randomized content and loading state before comparing. |
| Full-page image too tall | Use the default viewport capture or target a specific page section/route. |

## A page that navigates away on its own

| Message | What to do |
|---|---|
| `TRANSIENT_SCREEN: a different page appeared ...s after the baseline` | The page under review redirected. The run holds it automatically when `--src` points at the source folder; the message names the frame it caught. |
| `no timer/navigation pair found under <src>` | The detection found nothing to hold. Widen `--src` to the repo root, or pass `--allow-transient` when the destination page is what you actually want to review. |
| `candidate N has no single statement to guard` | The navigation is inside JSX or spans several lines. The run tries the next candidate and then the freeze path; if all fail, wrap the call by hand in `if (typeof window !== "undefined" && window.__hillclimbHold) {} else ...;`. |
| `Pausing would lose the race here: the timer fires about 0.9s ...` | The timer is under two seconds. Use a hand guard, start the dev server with `HILLCLIMB_HOLD=1`, or drive the clock with `page.clock.install()` and `fastForward(ms)`. |
| `a hold guard is already in the source, so the running page is still the old build` | An earlier run was killed before cleanup. Run `hc hold --revert`, let the dev server reload, capture again. |
| `hc status` prints `cleanup: N transient hold(s)` | The same thing, before the next round. `hc hold --revert` puts the files back exactly as they were. |

## PENDING or no verdict

A reply was missing a required field, so no decision was made. Nothing needs to be scored by hand. Ask the same review chat for the exact Output JSON block using the same images, save its full reply, and retry the command from `next`.

| Message | What to do |
|---|---|
| `no parseable JSON block` | Ask for the template's Output block verbatim. |
| missing criterion score | Re-ask with the same screenshots; never type the score yourself. |
| score not whole number 0–10 | Ask for an integer score. |
| finding lacks evidence | Ask which screenshot, theme, viewport and location. |
| comparison labels invalid | Ask for exactly `A`, `B` or `same`. |

## The climb stalls

- Same scores each round: criteria may be vague or the change may not be visible; sharpen the success definitions and make one focused change per round.
- Two consecutive losses: pause as designed, report what lost, propose a different direction and wait for user approval.
- `same` repeatedly: the change may be invisible or capture conditions may differ. Inspect screenshots before blaming the reviewer.
- Want to change criteria mid-climb: start a new run directory; prior rounds are no longer directly comparable.
