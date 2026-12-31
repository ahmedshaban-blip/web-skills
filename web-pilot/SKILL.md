---
name: web-pilot
description: Drive a running web app (React, Next.js or plain HTML/CSS/JS) from the shell - see the page, click, type, scroll, wait, screenshot, batch steps - through the `wp` command, with numbered refs, one line per control and a diff instead of a whole page dump. Use when an agent must operate a web app and context cost matters.
---

# web-pilot
Before work, read [lessons.md](lessons.md), and `lessons.local.md` if it exists. Write every new lesson to `lessons.local.md`; the rules are in [LESSONS.md](../LESSONS.md).

`wp` drives a page that is already running in a browser it controls, and prints
the minimum an agent needs: the page as numbered lines, then only what changed
after each action.

## Setup, once per app

Ask the user two things, then write them down. `wp setup` never guesses:

```bash
wp setup ../my-app --dev "npm run dev" --url http://localhost:3000
```

Without `--dev` and `--url` it lists the candidate dev commands it found in
`package.json` and exits `3` with the two questions. Ask the user, then run it
again. It changes nothing in the project.

The browser side needs Playwright, once per project:

```bash
npm install -D playwright && npx playwright install chromium
```

A Chrome already on the machine is a browser: set `CHROME_PATH=/usr/bin/google-chrome`
(or let the bridge fall back to playwright's `channel: 'chrome'`), and the downloaded
Chromium is not needed. `wp setup` says whether it found playwright, and the one command
to run if not.

## Once per session

```bash
# start the dev server the user named, then:
wp use http://localhost:3000     # the app
wp snap                          # the page, numbered
```

The browser stays open between commands, so a dialog you opened is still open
on the next one. `wp stop` closes it. `wp use cdp:http://127.0.0.1:9222 <url>`
attaches to a Chrome the user is already running instead (headless is the
default).

## The loop

```bash
wp snap                          # the page, numbered
wp click #3                      # act, then only the change
wp type #4 "a@b.io"              # replaces the field's value; --submit presses enter
wp key enter                     # enter, tab, escape, arrows, a-z; --modifiers control,shift
wp scroll down 400               # or: wp scroll #5  (brings a control into view)
wp open /settings                # navigate, and see what changed
wp wait "Saved"                  # wait for words to appear, then settle
wp shot shots/home.png           # --full for the whole page
wp find save                     # matching lines, from the last snapshot
wp run "click #3; type #4 a@b.io; key enter"   # several steps, one diff
wp state                         # what this session remembers
```

## Refs and selectors

- A ref (`#3`) is a number, not a selector. Never type a CSS selector or a
  coordinate unless a ref cannot work.
- Already know the control? Skip the snap: every action takes `--testid`,
  `--id`, `--role` (+ `--name`), `--label`, `--placeholder`, `--text` or
  `--x/--y` instead of a ref, and needs no snapshot at all. `wp click
  --testid save`. The `ok` line names the selector, so a batch stays readable.
- An element keeps its number while it exists, even when its words change, and
  a screen that comes back after a navigation keeps the numbers it had. Numbers
  are never reused. A ref that is gone is an error, not a guess: `wp snap`
  again.
- Know words on the page and not a ref? `wp find <words>`.

## Reading the output

```
snap 19/19 @/board          19 lines for 19 controls; the path shows when it changed
#4 button "Sign in" testid=submit   the control, its words, its strongest handle
#2 input type=email "Email" id=email value="a@b.io"
#7 button "Delete" testid=del off   disabled     out = off screen
ok #4 testid=submit         the action ran
+ #9 status "Saved"         appeared      - #8 gone      ~ #2 value changed
=                           nothing changed
full 12                     most of the page changed: here is the new page
```

`wp run` reads the page after each step, so a step that fails or changes
nothing is named where it happened (`! step 2 (click) changed nothing`) and the
run stops there. Batching never hides a dead step.

Exit codes: `0` ok, `1` page or connection failure, `2` usage or bad ref,
`3` a question to ask the user. Every failure is one line on stderr starting
with `err:`.

## Tests, only when asked

He asks for a test when he says "make a test for the login screen", "cover this
with a Playwright test", "write a test that does X". Ask these once, before any
work, and keep the answers with the flow:

1. which app and which URL (when the repo serves more than one)
2. the dev-server command, if it is not the one already stored
3. what counts as success (what must be on screen for the test to pass)
4. a permanent test, or a one-off check (one-off: drive it, generate nothing)

Then:

```bash
wp test init                     # once per app: tests/, playwright.config.ts, .gitignore
wp test record login --success "Welcome"
wp snap                          # then the real flow, one action per command
wp click #4
wp type #5 "a@b.io"
wp test stop
wp test gen login                # writes tests/login.spec.ts
wp test run login                # pass login (3s)  /  fail login (4s): <reason>
```

Record every flow with `--success "words that must be on screen at the end"`.
Without it a replay has no end-state check and only proves the steps ran;
`record`, `stop` and `replay` all say so. `wp test replay login` re-walks a
recorded flow against the live page in seconds (no browser rebuild, no test
runner), and `references/playwright.md` has the whole flow: what a step
becomes in the generated file, the selector-to-locator table, and the errors.

Never start this on your own: a check he asked for once is `wp snap` plus a
report, not a test file.

## Rules that keep it cheap

1. One action per command, and do not snap again after it: the action already
   returned the change.
2. Know the sequence? `wp run` it: one command, one diff, no per-step page.
3. Snap at the start, and only when the change was `full` or a ref was
   rejected. `wp run` reads the page after every step, so a batch is safe.
4. Never pass `--raw` (the collected listing) unless a line looks wrong, and
   never echo the page back to the user: say what you did in one line.
5. Prefer `wp find` over a fresh snap when you know the words on the page.
6. Screenshots are for the user's eyes, not the model's: one when the result is
   visual, then look at it yourself before you call the work done.

## When it fails

- `err: no ref #12` - the page changed. `wp snap`.
- `err: no app selected` - no `wp use` yet.
- `err: timed out: locator.waitFor...` - the words never appeared: check the
  page, or wait for something that does appear.
- `err: nothing matched that selector` - the control is gone, hidden, or in an
  iframe (frames are outside this skill, see Limits).
- `err: Playwright is not installed here` - run the install line above.
- `err: browserType.launchPersistentContext: Executable doesn't exist ... chrome-headless-shell` -
  playwright is installed but has no browser of its own: set `CHROME_PATH` to a Chrome you
  already have, or run `npx playwright install chromium`.
- An error that keeps coming back after you changed or reinstalled anything - the bridge runs
  as a daemon in `~/.web-pilot/browser.json`, so an old copy can keep answering. It now
  restarts itself when the bridge file changes; if it ever does not, delete that file.
- `err: the browser stopped answering` - the browser died; the next command
  starts a new one, and the page state is gone: `wp snap` again.
- Anything else: `references/troubleshooting.md`.

## Limits

- One tab, one origin, the top document. Iframes, shadow DOM inside closed
  components, `<canvas>` and native browser dialogs (file pickers, permission
  prompts) are outside the snapshot.
- The snapshot lists what you can act on plus headings and live messages
  (`role=alert`, `role=status`). It does not read the page's content: for that,
  use `wp find` on a phrase you expect, or read the source.
- The page must be reachable at the URL the user gave. `wp` starts the browser
  and opens the app; it does not start the dev server (the user's command does,
  and `wp setup` stores it).
- A click is a real pointer event at the control's centre: what a user would
  hit is what gets hit.
- React, Next.js and plain HTML/CSS/JS all work the same way, because the
  snapshot comes from the DOM and the accessibility names, not from the
  framework. Next.js server actions and streamed responses settle before the
  delta is read; a page that updates later than the settle window shows up as
  `=` and needs `wp wait`.

## Files

`references/`: setup.md (dev server, browser, Playwright), commands.md (every
flag), playwright.md (the test flow), troubleshooting.md, token-budget.md.
`assets/session-prompt.md` is a prompt to hand an agent.
