# Capture a web page reliably

The app must be running and reachable at a stable URL. The script does not start the framework's dev server. Install Playwright in the web project once:

```sh
npm install -D playwright
npx playwright install chromium
```

Then, from the project root, start the capture:

```sh
hc start --url "http://localhost:3000/" \
  --screen "Home" --criteria "hierarchy,responsive,readability" \
  --viewports desktop,mobile --themes light,dark
```

Use the actual URL and port from your dev server (e.g. Vite `5173`, Next.js `3000`, Astro `4321`). Keep the server running during capture.

## Discovering & capturing interactive states (Modals, Drawers, Dropdowns, Tabs)

When a page has interactive triggers, discover them via Playwright DOM inspection (0 tokens) before the baseline capture:

```sh
hc discover --url "http://localhost:3000/" --viewport desktop
hc state add "filter-modal" --pick 1 --reset escape
hc state add "mobile-nav" --pick 2 --viewports mobile --reset escape
hc state add "faq-item" --text "How does billing work?" --reset click_again
hc state list
```

Priority selector resolution: `data-testid` / `data-test` / `data-cy` -> `id` -> `aria-label` / visible text -> normalized viewport coordinates `rel`.

During blind comparison rounds (`Rounds >= 1`), `hc start` automatically stages only the captures that changed relative to the kept round **plus** the base `<theme>/<viewport>.png` so the judge keeps full theme/typography context (pass `--strict-delta` for changed images only, or `--all-states` for all images).

## Viewports and themes

| Name | CSS pixel size |
|---|---:|
| `desktop` | 1440 × 900 |
| `tablet` | 768 × 1024 |
| `mobile` | 390 × 844 |

The browser emulates `prefers-color-scheme` for `light`/`dark`. For custom in-app theme toggles, arrange a deterministic URL/storage state.

By default, screenshots capture the viewport. Use `--full-page` for the full scrollable document, `--scroll N` to capture N extra viewport slices down a long page (each slice: scroll, settle, pause, shot, resume), `--settle-ms` to wait longer before each shot, and `--wait-selector "main"` for delayed routes.

## Second frame and freeze mode

Every base capture is followed by a second frame about 1.5s later (`--no-hold-check` turns it off). The pair is compared by a masked fingerprint plus the DOM/accessibility snapshot from both moments, and the verdict lands in `manifest.json` under `transient`: `stable`, `same-screen-change` or `different-screen`. That is what decides whether the image you are about to send a reviewer shows the page you agreed on.

When the page cannot be held by a source guard, the capture runs with `pauseMode` instead: the page is frozen over CDP (`Page.setWebLifecycleState: frozen`, falling back to `Debugger.pause`) for each screenshot and released immediately after it. Interactions, scrolling and state changes happen while the page is running normally, so Modals, Drawers and multi-slice captures still work. In this mode the image is the viewport (a full-page shot cannot be taken from a frozen page) and `manifest.json` records `"paused": true`.

The freeze is a last resort with one known limit: the state has to be reached before the timer fires. A timer under about two seconds is never frozen around; the run stops and prints the three routes that do work (a hand guard, `HILLCLIMB_HOLD=1`, or `page.clock.install()` with `fastForward`).

## Repeatability

- Same URL/route, browser engine, viewport dimensions, locale, content, theme, and state in every round.
- Use deterministic fixture data; avoid live production data, rotating banners, clocks, and transient toasts.
- Never send secrets or private customer data to a reviewer.
- Original shots stay untouched under `shots/<label>/`; resized copies live under `upload/<label>/`.

## Inspect, manifest, and evidence folders

After every capture, before any image reaches the reviewer:

1. **Inspect every screenshot.** Reject and recapture (same label, same paths) when you find: a blank or half-loaded page, a spinner or skeleton still visible, broken layout, wrong viewport/theme, or an interactive state that did not open (or opened the wrong one).
2. **Read `shots/<label>/manifest.json`.** It is neutral evidence metadata: label, timestamp, url, themes, viewports, states, language, capture engine, full-page flag, and one entry per image (`file`, `theme`, `viewport`, `state`, `width`, `height`). Confirm it matches what you agreed to capture.
3. **Keep evidence folders immutable and path-matched.** Every round uses the same `<theme>/<viewport>.png` layout, so rounds compare like-for-like. Never edit or delete a captured original; stage uploads into `upload/<label>/` instead. Strip private data and version clues from the page before capture, not after.

Set the page language once at plan time with `--locale` (e.g. `en-US`, `ar-EG` for RTL); it applies to the browser context, is saved in `config.json`, and is recorded as `language` in every manifest.

## A page behind a login

Pass `--storage-state <file>` on `plan` or `start`: a Playwright `storageState` JSON (`{ "cookies": [...], "origins": [...] }`) that the browser context loads before the first `goto`. Write it once from a signed-in session (`await context.storageState({ path })` in a throwaway Playwright script, or Playwright codegen) and keep it out of git. The path is remembered in `config.json`; without it the context starts clean.

## States that need a step first

`hc state add` registers one trigger. When the state sits behind another control, or only appears after typing, add the prerequisites:

```sh
hc state add "row-menu-dialog" --text "Delete draft" --pre-tap "text=More options" --reset escape
hc state add "filtered-list" --text "Apply" --fill "css=#search=cairo" --reset escape
```

`--pre-tap` and `--fill` are repeatable and run in the order given, before the trigger, on every capture. Targets are `text=Label`, `testid=id`, `css=<selector>`, or a bare CSS selector. A prerequisite that cannot be found is reported and that state is skipped, so a wrong frame is never captured in its place.

## The wait before the capture

Two conditions, and the wait ends as soon as both hold:

1. The dev server answers a request for the configured URL (`dev server : answered in …`). That request is what makes a dev server compile the edited route. No answer in 5s is reported and the capture continues anyway; `--no-server-wait` skips it.
2. The page itself is quiet: Playwright `networkidle`, then no DOM mutation for `--dom-quiet-ms` (default 500), reported as `page ready : … network idle + DOM stable in …`.

`--load-timeout` (default 20000) is the ceiling for step 2, not a sleep. `--wait-selector` runs before both and stays an extra condition; `--settle-ms` is an optional extra pause and defaults to 0.

## The DOM fingerprint

Every base capture hashes its visible structure and labels into `rounds/<label>/dom.json` and compares with the nearest earlier numeric round. Identical fingerprints print `DOM UNCHANGED: …` — the page the reviewer is about to see may not contain the edit. A CSS-only change produces the same warning, so it is a warning and never a block; if you changed markup and see it, fix the build and capture again rather than judging the images.
