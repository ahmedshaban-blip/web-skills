# Setup: the dev server, the browser, Playwright

## 1. The dev server: ask, never guess

`wp` does not start the app. The user's own dev server does, because it is the
only thing that knows the project's environment, ports and proxies.

```bash
wp setup ../my-app
```

It reads `package.json` and lists what it found, then exits `3`:

```
setup: /home/me/my-app
  candidate dev server: npm run dev   (vite)
  candidate dev server: npm run start   (react-scripts start)
ask the user, then run:
  wp setup . --dev "npm run dev" --url http://localhost:3000
question 1: which command starts the dev server?
question 2: which URL does it serve?
```

Ask those two questions, then run the command with the answers. Both are stored
in the state file and reused by `wp test init`, `wp test gen` and `wp test run`.

| Line | Meaning |
| --- | --- |
| `ok url=...` | stored |
| `ok dev=...` | stored |
| `playwright: ok (playwright)` | found in `node_modules` |
| `playwright: warn (missing ...)` | not installed; the line names the command |
| `would store: ...` | `--dry-run`: nothing was written |

`wp setup` changes nothing in the project. The only command that writes into a
project is `wp test init`, and it says `added` for every file it creates.

## 2. Playwright, once per project

```bash
npm install -D playwright
npx playwright install chromium
```

`wp` resolves Playwright from the project folder it is told about (the folder
`wp setup` stored, or `--project DIR`, or the current directory). A project
that has no Playwright gets one clear line and exit `1`, not a stack trace.

Python 3.9+ and Node.js 18+ are required. The Python side is the standard
library only; nothing is installed globally.

## 3. Two ways to have a browser

**Headless, opened by `wp` (the default).** The first command that needs a page
starts one Chromium with a profile under `~/.web-pilot/profile`, so cookies and
local storage survive across sessions (a login stays a login). The browser
stays open between commands, so an opened dialog is still open on the next one.

```bash
wp use http://localhost:3000
wp snap
```

**The user's own Chrome.** When the app needs the user's real session, or the
user wants to watch, start Chrome with a debugging port and attach:

```bash
google-chrome --remote-debugging-port=9222 --user-data-dir=/tmp/chrome-wp
wp use cdp:http://127.0.0.1:9222 http://localhost:3000
```

`wp stop` closes the browser it opened. It never closes the one the user
started (the connection just drops).

**Headed, opened by `wp`.** `wp use http://localhost:3000 --headed` (or
`--headed` on any command) shows the window on the user's screen.

## 4. Which URL

`wp use` takes the app's URL and normalizes it: `localhost:3000` becomes
`http://localhost:3000`. `wp open /settings` resolves a path against it, so the
host is typed once.

Two apps in one repo (a marketing site and a dashboard) are two targets: `wp
use` each URL once and `wp state` shows which one is current.

## 5. Where the state lives

`~/.web-pilot/state.json`: the target, its refs, the last snapshot, the stored
dev command and the project folder. `~/.web-pilot/browser.json`: the daemon's
port. `~/.web-pilot/flows/`: recorded flows. `~/.web-pilot/profile/`: the
browser profile.

Override the folder with `WP_STATE=/path/state.json`. Delete it any time; the
next `wp snap` starts a fresh numbering.

Add `.web-pilot/` to the project's `.gitignore` if anything ever writes there
(`wp test init` does it for you). Screenshots go wherever `wp shot` is told to
put them.
