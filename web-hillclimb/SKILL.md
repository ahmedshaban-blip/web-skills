---
name: web-hillclimb
description: Improve one web page or UI flow in reversible rounds using Playwright Chromium screenshots, independent screenshot reviews, interactive DOM state capture (modals, drawers, dropdowns, tabs), 0-token design lint, and blind A/B comparison. Holds a page that navigates away on its own (splash, intro, login or OTP redirect) instead of photographing the destination. Works across React, Next.js, Vue, Svelte, Astro, Angular, and vanilla HTML/CSS/JS. Use for visual and responsive UI iteration, not ordinary backend work or code refactors.
---

# Web UI hillclimb
Before work, read [lessons.md](lessons.md), and `lessons.local.md` if it exists. Write every new lesson to `lessons.local.md`; the rules are in [LESSONS.md](../LESSONS.md).

A framework-agnostic loop for any browser-served frontend stack (React.js, Next.js, Vue, Svelte, Astro, Angular, HTML/CSS/JS):

1. You capture the page (plus any configured Modals, Dialogs, Drawers, Dropdowns, or Tabs) across fixed viewports and themes using Playwright Chromium.
2. A **separate chat session** — the user's other model window — sees only the images plus a brief: it scores the page once at the baseline (`round 0`) and, in each later round, makes one blind before/after comparison.
3. The local script `scripts/hillclimb.py` runs 0-token design lint, blocks phantom rounds, tallies the reply, gates on named regressions (with a skeptic pass on contested rounds), and prints keep or revert.
4. You keep the change or revert the commits. Never patch a losing change forward.

You do the building. You never produce a score.

## Setup (ask once, then work)

Ask for these together and wait for the answers before capturing or editing.

### Send the gate exactly as written

The block below is the gate. Paste it as it is: every option on its own line, every option
carrying its number, nothing merged, nothing reworded, nothing reordered. Fill nothing in
and paraphrase nothing; a `Need from you:` line appears only where the thing is the user's
to supply.

```text
Setup — answer these together, and nothing is captured or edited until they are answered

1. The URL/route of the page under review.
   Need from you: the URL or route.
2. The page and the states to review (empty, loading, error, RTL if supported, plus any Modals, Drawers, Dropdowns, or Tabs inside the page).
   Need from you: which states matter.
3. Exclusions.
   Need from you: what must not change.
4. The complaint in your own words.
   Need from you: the complaint, in your words.
5. Target viewports (Chromium), fixed through the climb — one or more:
   5.1 `desktop` (1440×900) — default.
   5.2 `mobile` (390×844) — default.
   5.3 `tablet` (768×1024) — available, off by default.
   Need from you: the viewport set, or confirmation of the defaults.
6. Theme behavior — CSS `prefers-color-scheme`, captured as:
   6.1 `light`
   6.2 `dark`
   A custom in-app toggle may need a deterministic route/storage state.
   Need from you: the theme set, and the route/storage state when the toggle is custom.
7. Capture language/locale — the browser context and `manifest.json` record it per capture:
   7.1 `--locale en-US`
   7.2 `--locale ar-EG`
   Need from you: the locale, or confirmation of the default.
8. Reviewer — who judges the images, and how its reply comes back. Choose one:
   8.1 `manual` (default) — the brief and the images go to a fresh chat in another model window; you paste its reply back.
       Need from you: which model or window reviews.
   8.2 `api` — one automated vision call per pass. The provider comes from whichever key is set (`GEMINI_API_KEY`, `OPENAI_API_KEY`, `OPENROUTER_API_KEY`); `--api gemini|openai|openrouter` names one. With no key and no `--api`, the run stops with an actionable message instead of waiting for a paste.
       Need from you: only when no key is set in the environment.
   8.3 `subagent` — the orchestrator spawns a fresh, isolated read-only subagent per pass (no code, no diff, no round number, images + prompt file only), with its own `--subagent-model`.
       Need from you: the subagent model, if you want one other than the default.
9. **Criteria**: propose 3–5 for this page, each with a one-line meaning of success. Get agreement. Frozen for the whole climb.
   Need from you: agreement on the criteria.
10. **Budget**: 4 rounds by default.
11. Motion recording (optional, off by default) — choose one:
   11.1 `off` (default) — still screenshots only.
   11.2 `video` — Playwright records the page as a webm beside the stills.
   11.3 `filmstrip` — 8 successive screenshots side by side in one image.
   11.4 `gif` — 8 successive screenshots as an animated GIF.
   11.5 `apng` — 8 successive screenshots as an animated PNG.
   Need from you: which motion record you want, or confirmation of `off`.
```

### Rules for the gate

- Never merge two options into one line, never reword an option, never change the order,
  never drop the numbering, and never add an option that is not in the template.
- Keep the option names exactly as written: `desktop`, `mobile`, `tablet`, `light`, `dark`,
  `en-US`, `ar-EG`, `manual`, `api`, `subagent`, `off`, `video`, `filmstrip`, `gif`, `apng`.
- A `Need from you:` line appears only where the answer is the user's. Anything the agent
  does itself (starting the dev server, installing Playwright, capturing, linting, running
  `hc`, writing the run directory) is never put on the user.
- If the user answers some items and not others, ask again only for the missing ones, under
  their original numbers.

### Self-check before sending

All five must hold. If one fails, do not patch the text by hand: paste the template again.

1. Every option sits on its own line.
2. Every option carries its number from the template.
3. No two options share a line.
4. No `Need from you:` line asks for something the agent does itself.
5. The option names match the template exactly.

Then:

```sh
run=".web-hillclimb/<page>"
python3 <skill-dir>/scripts/hillclimb.py plan "$run" --screen "<page>" --url "http://localhost:3000/<route>" \
  --criteria "visual-hierarchy,responsive-layout,readability" --viewports desktop,mobile --themes light,dark \
  --locale en-US --rounds 4 --reviewer-mode manual
```

The review chat must be fresh for every pass, receive images and prompt only, and never receive source code, diffs, round numbers, or hints. Confirm captures contain no private or production data.

## Requirements

Run the site's existing dev server yourself (`npm run dev`, `next dev`, `vite`, etc.). In the web project install Playwright and Chromium once:

```sh
npm install -D playwright
npx playwright install chromium
```

Python 3.9+ and Node.js 18+ are required. Pillow is optional (recommended for downscaling, 2-color diff heatmaps, percent-changed calculation, and the masked fingerprint behind the transient-screen check; without it that check falls back to exact bytes and the DOM). The freeze used to hold a page needs nothing extra: the Chrome DevTools Protocol comes with Playwright. Add `.web-hillclimb/` to `.gitignore`.

## Discovering & registering interactive states (0 tokens)

If the page contains interactive controls (buttons opening a Modal, Dialog, Drawer, Dropdown, Popover, or Tab), discover and register them at 0 tokens before the baseline capture:

```sh
hc discover --url "http://localhost:3000/dashboard" --viewport desktop
hc state add "filter-modal" --pick 2 --reset escape
hc state add "mobile-drawer" --pick 1 --viewports mobile --reset escape
hc state add "details-panel" --text "Show details" --reset click_again
hc state add "row-menu-dialog" --text "Delete draft" --pre-tap "text=More options" --reset escape
hc state add "filtered-list" --text "Apply" --fill "css=#search=cairo" --reset escape
```

`--pre-tap` (repeatable) clicks a prerequisite control before the trigger, for a state nested inside a menu, a section or another dialog. `--fill` (repeatable) types into a field first, for a state that only exists after input; it takes `TARGET=TEXT`, split on the last `=`, so a prefixed target keeps its own (`--fill "css=#search=hello world"` fills `hello world` into `css=#search`). Targets are `text=Label`, `testid=id`, `css=<selector>`, or a bare CSS selector. If a prerequisite is not found the run says which one and skips that state instead of capturing the wrong thing.

**Interactive state safety:** Before registering a button whose label suggests a mutating or destructive action (e.g. `Delete`, `Logout`, `Submit`), confirm with the user whether it opens a safe confirmation dialog first. If it does, register it with `--reset escape` or `--reset "click:[data-testid='cancel']"` — never automate clicking the destructive confirm action. The guard is enforced at 0 tokens: `hc state add` refuses `--reset none` and `--reset click_again` when the trigger matches a destructive keyword (`Delete`, `Remove`, `Logout`, `Sign Out`, `Erase`, `Destroy`, `Deactivate`, `Wipe`, `حذف`, `تسجيل الخروج`, `خروج`), and prints a safety note on the dismiss it did accept.

## Pages that navigate away on their own (transient screens)

A splash, an intro, an OTP or success redirect, or an auth guard that pushes `/login` once the session resolves: the page is gone before the second screenshot. The timer and the navigation usually live in different files (a hook arms a timer, the page navigates on what the hook returns), so detection indexes the whole source folder and connects the two ends:

```sh
hc preflight src            # flags [transient-screen] and names both file:line ends
hc start --src src          # the same check at capture time, then hold the page
```

Detection is local, covers the whole repo, and runs no model call. Timer side: `setTimeout`, `setInterval`, `requestAnimationFrame`, `onAnimationComplete` / `onTransitionEnd` / `animationend` / `transitionend`, `sleep()` / `delay()` helpers, and `<meta http-equiv="refresh">`. Navigation side: `router.push` / `router.replace` / `navigate()` / `<Navigate>` / `redirect()` / `location.href` / `location.assign` / `location.replace` / `history.pushState` / `window.open` / `goto()`. It links them through the same file, one call hop in either direction (a function called in one file and defined in the other), or a symbol both files share inside one feature folder. Each finding names the timer's `file:line`, the navigation's `file:line` and the link between them, so a timer in `hooks/useSplash.ts` and a `router.push` in `app/splash/page.tsx` are reported as one page, not two unrelated warnings. A counter that ticks is not transient: nothing navigates.

**Runtime confirmation (automatic, 0 tokens).** After the settled baseline the capture takes a second frame about 1.5s later and compares it: a masked fingerprint (with Pillow, the content band downscaled to 64×64 and quantized; without it, exact bytes) plus the DOM and accessibility snapshot taken at both moments. A frame that moved but kept the same DOM tree, or kept half its labels, is a change inside the page (a spinner turning into content) and is left alone. A frame whose labels are gone, or whose tree changed after an unlabelled first frame, is a different page.

**Auto-hold, on by default.** When that happens the capture holds the page itself instead of photographing the destination, with no human step in between:

- **Find the callback.** It ranks the timed callbacks it can connect to the navigation: same file first, then the same function, then a one-hop link. It tries up to three, nearest first.
- **Hold, reload, come back, re-capture.** For each candidate it wraps the timed navigation in a one-line guard:

  ```js
  if (typeof window !== "undefined" && window.__hillclimbHold) { /* hillclimb: temporary hold */ } else router.push('/home');
  ```

  The capture sets `window.__hillclimbHold` before any page script runs, so the guard holds with no rebuild and no restart. A server-side `redirect()` gets `process.env.HILLCLIMB_HOLD === "1"` instead, which needs the dev server started with `HILLCLIMB_HOLD=1`. Every edit is recorded in `<run>/transient_hold.json`. Then it waits for the dev server, reloads the page, re-enters the route, waits for the frame to settle and re-captures the baseline.
- **Prove it holds.** After the reload it takes the same second frame again. If the page still navigates, that candidate is reverted and the next one is tried; the run says which candidate won and why.
- **Nothing guardable** (the navigation sits in JSX, or the timer spans several lines): it freezes the page instead, over CDP — `Page.setWebLifecycleState: frozen`, screenshot, back to `active`, with `Debugger.pause` as the fallback. The freeze is only around each shot: every click, scroll and state change before it happens while the app is running, so Modals, Drawers and multi-slice scroll capture keep working. The one condition left is timing: the state has to be reached before the timer fires, which is why a short timer is handled differently.
- **A timer shorter than about two seconds** is never frozen around: the freeze has to be issued, confirmed and screenshotted inside that window, so it would lose the race. The run says so plainly and stops rather than half-doing it. Three answers that do work for a splash or a fast redirect: guard the callback by hand with the same one-line guard, start the dev server with `HILLCLIMB_HOLD=1` when the redirect happens on the server, or drive the clock instead of racing it — `page.clock.install()` then `fastForward(ms)` lands the exact millisecond with no timer running. A server-rendered splash is painted before hydration, so a plain screenshot at `domcontentloaded` lands it with no hold at all.
- **It stops only when it cannot know:** no timer/navigation pair under `--src`, no page to reload into, a timer too short to freeze around, or every candidate and the freeze path failing. Then it prints both `file:line` ends and what it tried, and changes nothing.

**Cleanup is automatic, and still a command.** A capture run reverts every guard it made when it ends, including when it stops early, so the project is left exactly as it was found (`transient_hold.json` keeps the record, marked reverted). `hc hold` lists anything still pending from a run that was killed outright and `hc hold --revert` puts it back; `hc status` reminds you while any hold is still in the source.

`--no-hold-check` turns the second frame off; `--allow-transient` keeps the capture anyway; `--no-auto-hold` goes back to the step-by-step stop (guard, let the dev server reload, capture again by hand).

## The loop

Preferred: the `hc` wrapper (`hc` on macOS/Linux, `hc.cmd` on Windows):

```sh
hc lint [--path src] [--strict]                    # 0-token web design lint; writes lint.json
hc preflight src [--strict]                        # 0-token static check, incl. timed navigation (both file:line ends)
hc hold [--revert]                                 # list / remove the transient-screen guards a run inserted
hc discover [--url URL] [--limit 25]               # 0-token Playwright DOM discovery
hc state list | add | remove | clear               # manage interactive UI states
hc start --url "http://localhost:3000" --screen "Home" --criteria "visual-hierarchy,responsive-layout,readability" --viewports desktop,mobile --themes light,dark
hc start                                           # capture + delta filter + prompt + clipboard
hc start --strict-delta | --all-states             # override default delta filter (changed states + base viewport context)
hc start --api openai                              # optional user-chosen vision API (refuses same model family)
hc start --reviewer-mode subagent --subagent-model pro   # isolated fresh subagent per pass (dispatch block)
hc start --reviewer-mode api                       # provider inferred from whichever key is set
hc start --src src                                 # let a self-navigating page be held instead of captured wrong
hc start --no-auto-hold                            # ...or stop at the first self-navigation and do the steps by hand
hc start --allow-transient                         # capture the destination page anyway
hc start --no-hold-check                           # skip the second-frame confirmation
hc start --scroll N                                # capture N extra viewport slices down the page
hc start --settle-ms 1200                          # wait longer for the page to settle before each shot
hc start --storage-state .auth/state.json          # saved cookies + localStorage, for a page behind a login
hc start --motion gif                              # also record motion: off | video | filmstrip | gif | apng (8 frames, Pillow only)
hc start --settle-ceiling-ms 3000                  # how long to wait for a page that never stops moving (default 3000)
hc start --no-server-wait                          # skip the dev-server probe before capturing
hc start --load-timeout 8000 --dom-quiet-ms 300    # ceiling for network idle + DOM stability, and the quiet window
hc start --label final                             # optional final score reusing last kept captures
hc finish 0 --clip                                 # baseline score (the only per-round score)
hc finish <round> --compare --clip                 # blind A/B verdict -> keep or revert
hc finish <round> --skeptic <reply-file>           # contested round: skeptic follow-up -> keep or revert
hc settle "<decision>"                             # record a settled design decision
hc next | hc status | hc logs
hc size <image> [max_side]                         # downscale one capture (default 1100px) to <name>@<side>.png
hc html [round] [--summary] [--embed] [--open]     # Slider + Hold + 2-Color Diff report (auto-summarizes 0 vs final at end)
```

**A capture waits for the page, not for a fixed number of seconds.** Two conditions, in order, and the wait ends the moment both hold:

1. **The server answers.** A dev server compiles a route on its first request (Next.js especially), so `hc start` / `hc shots` requests the URL first and prints `dev server : answered in 0.3s (http://localhost:3000/dashboard)`. No answer after 5s prints `no answer after 5.0s (…) - capturing anyway` on stderr; `--no-server-wait` skips this step.
2. **The page has settled.** Playwright waits for `networkidle`, then samples the viewport every `--pixel-poll-ms` (200ms) and calls the page ready as soon as what a person sees stops moving for `--dom-quiet-ms` (500ms): `page ready : light/desktop network idle + DOM quiet in 1.3s`. A page whose DOM keeps ticking (a clock, a ticker, a live region) settles on the pixels instead: `network idle + pixels stable`. A page that genuinely never stops moving stops waiting at `--settle-ceiling-ms` (3s) and says `still animating after 3.1s - captured anyway`; that is a fact about this page, not a claim about your edit. `--load-timeout` (default 20000) is the ceiling for the network wait alone.

`--wait-selector` still runs first and stays an additional condition, and `--settle-ms` is an extra pause for anyone who wants one (it is 0 by default now).

**`hc html` writes the page a person actually reads.** `hc html <round>` writes `<run>/review-<round>.html` for one round; `hc html --summary`, or no label once the climb is complete, writes `<run>/review-summary.html` for the whole climb. The page carries, as far as the data goes: a **Scores** table (baseline against the final, or against the target round, when both carry a score), the **Progression Timeline** (each round's outcome, blind pick, skeptic verdict and reason; summary mode, or `--all-rounds` on a single round), a **Captures** section that pairs each kept/candidate image with a slider, a press-and-hold and a 2-color diff, then **Reviewer Notes**, **Open Findings**, **Regressions** and **Strengths to Keep**. `--embed` inlines the images so the one file can be shared as it is; `--open` opens it in the browser.

**A page behind a login** is captured with `--storage-state <file>`, a Playwright `storageState` JSON (cookies + localStorage) that the browser context loads. Without the flag the context starts clean, exactly as before, and a protected route captures as its login page.

**Inspect every capture before it reaches the reviewer.** After `hc start` / `hc shots`, open each PNG and reject blank pages, loading spinners, broken layouts, or the wrong interactive state; recapture failures into the same label so paths stay identical across rounds. Every capture writes a neutral `manifest.json` (state, language, theme, viewport, capture settings) next to the images. Originals are immutable evidence under `shots/<label>/`; only resized staging copies live under `upload/<label>/`. Never send private data or version clues.

## Decision rule

- **Keep** only if the reviewer picked the new capture in the blind comparison **and** named no regression in it. A named regression in the new capture is a hard block. `same` and ties revert.
- Blind comparison alternates sides per round (odd rounds: `A=new, B=kept`; even rounds: `A=kept, B=new`). `hc logs` warns on possible position bias after 3 consecutive identical folder picks.
- A contested round (`same`, or new picked with exactly 1 named regression) gets one **skeptic** pass on the same images (`hc finish <round> --skeptic`).
- To save vision tokens without losing theme context, `start` / `brief` on rounds `>= 1` automatically stages only changed captures **plus** the base `<theme>/<viewport>.png` for any changed state (use `--strict-delta` or `--all-states` to override).
- Stop early on `clean same`, pause after **two consecutive losses**, or stop at budget and run optional `--label final`.

Optional automation: `--api gemini|openai|openrouter` dispatches the brief to a vision API (`GEMINI_API_KEY` / `OPENAI_API_KEY` / `OPENROUTER_API_KEY`). Set `HILLCLIMB_ORCHESTRATOR` (e.g. `gemini`, `codex`, `claude-code`) and the script refuses a judge from the same model family.

**Reviewer mode** is chosen once and stored in `config.json` (`--reviewer-mode manual|api|subagent` on `plan` or `start`, `hc plan` prints the active one):

- `manual` (default) — the prompt is copied to the clipboard and the run prints the one `hc finish` command to paste the reply into.
- `api` — `--api` wins; without it the provider comes from whichever key is set, and with no key the run stops with an actionable message instead of printing the paste instructions. One automated call per pass, the reply is saved for you.
- `subagent` — instead of the paste instructions the run prints a `SUBAGENT REVIEWER DISPATCH` block (`prompt_file`, `images_dir` or `folder_A`/`folder_B`, `save_reply_to`, `then`). The orchestrator MUST launch a **fresh, isolated read-only subagent per pass**, hand it **only** the prompt file and the image paths — no code, no diff, no round number, no hints — save its JSON reply to `save_reply_to`, then run the `then` command. `--subagent-model` (e.g. `pro` vs `flash`) separates the judge tier from the builder.

Before final reporting, manually test keyboard/focus, 200% zoom, responsive breakpoints, `prefers-reduced-motion`, loading/error/empty states, and changed interactions ([references/behavior-pass.md](references/behavior-pass.md)).

## Rules that do not change

- You never write, guess, average or "sanity-check" a score.
- One reviewer per climb: the review chat is fresh for every pass, and a different model or window means a new run directory and a new baseline.
- Lint runs before every capture (0 tokens, inside `start`); the judge only sees what remains.
- The reviewer sees images and the brief only: no code, no diff, no round number, no hint.
- Evidence folders are immutable per round; never overwrite `shots/<label>/`.
- Viewports, themes and locale stay fixed through the climb; a change in content, theme, font scale or device is flagged in the report, never compared silently.

## Files

| File | Holds |
| --- | --- |
| `scripts/hillclimb.py` | plan, discover, state, Playwright capture (second frame, freeze mode, scroll slices), transient-screen detection and auto-hold, lint, prompt, tally, blind compare, skeptic, diff, HTML comparator. |
| `assets/score.md` | Baseline & optional final scoring prompt. |
| `assets/compare.md` | Evidence-first blind A/B prompt (`regressions` before `better`). |
| `assets/skeptic.md` | Skeptic follow-up prompt for contested rounds. |
| `references/capture.md` | Playwright setup, viewports, themes, interactive states, manifest, and evidence-folder rules. |
| `references/behavior-pass.md` | Checks screenshots cannot prove. |
| `references/reporting.md` | Report shapes. |
| `references/troubleshooting.md` | Setup, capture, and PENDING reply fixes. |
| `references/unscored.md` | Manual checklist if no image-capable reviewer is available. |
