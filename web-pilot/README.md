# web-pilot

Drive a running web app from the shell - React, Next.js or plain HTML/CSS/JS -
with the fewest tokens: the page as numbered lines, and only what changed after
each action. One command, `wp`.

## Install

Three routes. The first is the one to use.

**1. The installer, from the clone root (recommended).**

```bash
git clone https://github.com/ahmedshaban-blip/web-skills
cd web-skills/web-pilot
./wp-install.sh --antigravity      # or --claude, or --project ~/code/my-app
./wp-install.sh --check
```

It copies the whole skill and puts `wp` on your PATH.

**2. `gh skill install` (generic).**

```bash
gh skill install ahmedshaban-blip/web-skills web-pilot/SKILL.md --agent antigravity
```

Needs GitHub CLI 2.90.0 or later; `gh skill` is in public preview.

**3. Manual.** Copy this folder into your skills directory
(`~/.gemini/config/skills/web-pilot/` for Antigravity, `~/.claude/skills/` for
Claude Code, `.agents/skills/` in a project) and make sure `scripts/` comes
with it.

## Requirements

Python 3.9+ and Node.js 18+. In the web project, once:

```bash
npm install -D playwright
npx playwright install chromium
```

## Setup, once per app

```bash
wp setup .                       # lists the candidate dev commands, asks two questions
wp setup . --dev "npm run dev" --url http://localhost:3000
```

It never guesses the dev command or the URL: with no answers it prints what it
found in `package.json` and exits `3` so the agent asks. It changes nothing in
the project.

## Every session

```bash
npm run dev                      # the command the user named
wp use http://localhost:3000
wp snap
```

Then `wp click #3`, `wp type #4 "a@b.io"`, `wp run "click #3; type #4 hi"`.
The browser stays open between commands, so a dialog you opened is still there
on the next one. `wp stop` closes it.

`SKILL.md` is the page an agent reads; it is 179 lines.

## Tests, only when asked

```bash
wp test init                     # once per app: tests/, playwright.config.ts, .gitignore
wp test record login --success "Welcome"
wp test stop && wp test gen login && wp test run login
```

`references/playwright.md` has the whole flow: recording rules, the
selector-to-locator table, the generated file, and the errors.

## What it costs

On a page with 19 controls: the collected listing is 4674 characters, `wp snap`
495, and each action after that 19. Method and the full table:
`references/token-budget.md`.

## What is in the repo

- `SKILL.md` - what an agent reads. `README.ar.md` (Arabic overview),
  `START-HERE.ar.md` (first run), `INSTALL-ANTIGRAVITY.ar.md` (install).
- `scripts/web_pilot.py` - the `wp` command, Python 3 stdlib only.
  `scripts/wp_bridge.mjs` - the browser side: one Playwright browser, one HTTP
  socket, no state of its own. `wp`, `wp.cmd`, `wp-install.sh` are the wrappers
  and the installer.
- `references/` - setup, every flag, the test flow, troubleshooting, the
  measured token numbers. `assets/session-prompt.md` - a prompt to hand an agent.
- `test/` - 72 tests, no browser and no dev server needed.

Nothing here is framework-specific: the page is read from the DOM and the
accessibility names, so React, Next.js, Vue, Svelte and plain HTML behave the
same.
