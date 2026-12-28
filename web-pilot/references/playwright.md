# Playwright tests: record a flow, generate the test, run it

Only when the user asks for a test. Nothing here runs on its own: `wp test` is
a separate set of commands, and no `wp` command starts one for you.

The trigger, in the agent's own words: *he asked for a test on a page, a flow,
or a bug* ("make a test for the login screen", "cover this with a Playwright
test", "write a test that does X"). If he asked to *check* something once, use
`wp snap` / `wp click` and report; do not leave a test behind.

## 1. Once per app: `wp test init`

```bash
wp test init              # --dry-run to look first
```

It checks each piece before touching it and prints `ok` / `added` / `warn`:

| Piece | What it does |
| --- | --- |
| `tests/` | creates the folder the runner looks in |
| `playwright.config.ts` | writes `testDir: './tests'` and `baseURL: '<the stored url>'` when there is no config at all |
| `.gitignore` | adds `.web-pilot/` |
| `@playwright/test` | reports whether it is installed; if not it prints the one command, and changes nothing |

A second run prints `nothing to change` and leaves every file byte-identical.
An existing `playwright.config.ts`/`.js`/`.mjs`/`.cjs` is reported `ok` and left
alone, whatever it says: the project's own test setup wins.

## 2. Record: `wp test record <name>`

```bash
wp test record login --success "Welcome"
wp snap
wp click #4
wp type #5 "a@b.io"
wp click --testid submit
wp test stop
```

- Every action that follows is recorded: click, type, key, scroll, open.
- Each step keeps the **selector** the action used (test id, id, role + name,
  label, placeholder, text or point), never the ref: refs do not exist in
  another run.
- Each step also keeps the words that appeared after it, at most two, which
  become assertions. The control you acted on is not one of them (its own value
  change is not a finding).
- One action per command while recording: `wp run` is refused, because a batch
  would give every step the same change to assert.
- `wp snap`, `wp find` and `wp state` are not recorded.
- `--success "words"` stores the one thing that must be on screen at the end.
  **Always pass it.** Without it the flow has no end-state check: replay then
  proves the steps ran, not that the app ended right, and `record`, `stop` and
  `replay` all say so. `gen` appends it as the last `expect`.
- `--start "words"` (or the first visible words of the current snap) is saved so
  `replay` can tell you it is on the wrong screen.

Flows live in `~/.web-pilot/flows/<name>.json` (`WP_STATE` moves the folder).
`wp test list` shows them, with `!no-success` on the ones that have no end-state
check.

## 2b. Fast live replay: `wp test replay <name>`

```bash
wp test replay login            # walks the flow on the live page (seconds)
wp test replay login --no-start-check --verbose
```

- Opens the flow's URL, checks the start words, then walks every step and
  checks each step's words plus the flow's `--success` text against the live
  page.
- A check means: the words are on screen, on an element that is not hidden.
- Keeps the browser and the page state: use it while developing, after a
  rebuild, to see whether the flow still holds.
- If the page is not on the flow's start screen it exits `1` with `err: not on
  the start screen (...)`.

### What a replay pass proves, and what it does not

It proves: every step's selector resolved and ran, the words recorded after
each step are on screen again, and the `--success` words are there at the end.

It does not prove: a value that is not on screen, a number that is not in
`--success`, state saved behind the page, or anything that changes a second
later. For those, put the value in `--success` or write a real `expect` in the
generated test.

## 3. Generate: `wp test gen <name>`

```bash
wp test gen login                 # --js for a plain-JS project, --force to overwrite
```

Writes `tests/<name>.spec.ts` in the project:

```ts
import { test, expect } from '@playwright/test';

test('login', async ({ page }) => {
  await page.goto('http://localhost:3000');
  await page.locator('#email').fill('a@b.io');
  await page.getByTestId('submit').click();
  await expect(page.getByText('Welcome')).toBeVisible();
});
```

How a recorded selector becomes a locator:

| Recorded | Generated |
| --- | --- |
| `--testid submit` | `page.getByTestId('submit')` |
| `--id email` | `page.locator('#email')` |
| `--role button --name Save` | `page.getByRole('button', { name: 'Save' })` |
| `--label Email` | `page.getByLabel('Email')` |
| `--placeholder Search` | `page.getByPlaceholder('Search')` |
| `--text Save` | `page.getByText('Save')` |
| `--x 200 --y 400` | a `// TODO` line, because a point is not a selector |
| the words after a step | `await expect(page.getByText('...')).toBeVisible();` |
| `--success` | the last `expect` |

A step that cannot be mapped (a click recorded by position) becomes a
`// TODO:` comment rather than a wrong line, so the file always compiles; the
command says how many steps it wrote and how many became a TODO.

The flow's own URL is written as the first `goto`, unless the first recorded
step is already a navigation.

## 4. Run: `wp test run <name>`

```bash
wp test run login                 # --verbose for the whole runner log
```

Runs `npx playwright test tests/<name>.spec.ts` in the project and prints one
line per fact:

```
pass login (3s)
fail login (4s): expect.toBeVisible: Timeout 5000ms exceeded
```

Exit code `0` pass, `1` fail, `2` usage or a missing file. Without `--verbose`
the runner log stays out of the context.

## Limits

- Needs `@playwright/test` and a browser: `wp test init` and `wp test run` say
  exactly what is missing.
- A flow is one path through the app. When the UI changes, re-record and
  regenerate instead of editing the generated file by hand.
- The generated test starts at the flow's URL and replays the steps. Anything
  the flow relied on that is not in the steps (a seeded database, a logged-in
  session) has to exist for the test too: put it in a `test.beforeEach` or a
  storage state, which is the project's own Playwright setup, not this skill's.
