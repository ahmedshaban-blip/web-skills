# Every command

`wp` keeps one browser open and talks to it over a local socket, so the page
(and anything you opened on it) is still there on the next command.
`WP_STATE` moves the state file, `WP_TIMEOUT` changes the default 30 s,
`WP_BRIDGE` points at a different bridge command, `WP_NODE` at a different
`node`.

| Command | What it prints | Behind it |
| --- | --- | --- |
| `wp use <url>` | `tgt=...` | remembered, no browser call |
| `wp use cdp:<endpoint> <url>` | `tgt=...` and `cdp=...` | attach to a Chrome the user runs |
| `wp setup [dir] --dev CMD --url URL` | `ok url=...`, `ok dev=...`, the Playwright line | reads `package.json`, writes nothing |
| `wp setup [dir]` (no answers) | the candidate dev commands, the two questions, exit `3` | reads `package.json` |
| `wp snap` | `snap 19/19` and one line per control | collect, number, compact |
| `wp snap --bounds` | adds `@x,y,wxh` per line | same |
| `wp snap --raw` | the collected listing as JSON | same, unparsed |
| `wp click <ref>` | `ok #3 testid=save` + the change | a real pointer click |
| `wp click --testid T` / `--id` / `--role R --name N` / `--label` / `--placeholder` / `--text` / `--x --y` | same, no snapshot needed | a locator |
| `wp type <ref> "text"` | `ok #4 id=email` + the change | fills the field |
| `wp type <ref> "text" --submit` | `ok ... +enter` | fill, then Enter |
| `wp key <name> [--modifiers control,shift]` | `ok key enter` + the change | a real key event |
| `wp scroll down\|up [px]` | `ok scroll down 400` + the change | wheel at the page centre |
| `wp scroll <ref>` | `ok #5 into view` | `scrollIntoViewIfNeeded` |
| `wp open <url\|/path>` | `ok open /settings` + the change | navigate |
| `wp wait "<words>"` | `ok wait "Saved"` + the change | wait for visible text, then settle |
| `wp shot <file> [--full]` | `shot <file> 1280x800` | a PNG on disk |
| `wp find <words>` | matching lines, or `none` | reads the last snapshot |
| `wp run "<step; step>"` | one `ok` line per step, then one combined diff | the same commands, one process |
| `wp state` | `browser=...`, `tgt=... refs=... age=... last=... path=...` | reads the state file |
| `wp state --check` | `changed=N` | re-reads the page, prints no lines |
| `wp stop` | `browser stopped` / `no browser was running` | closes the browser |
| `wp test init [dir]` | one `ok`/`added`/`warn` line per piece | writes `tests/`, `playwright.config.ts`, `.gitignore` |
| `wp test record <name> [--success "..."] [--start "..."]` | `rec <name>` | starts recording |
| `wp test stop` | `saved <name>: N steps` | writes `~/.web-pilot/flows/<name>.json` |
| `wp test gen <name> [--js] [--dir D] [--force] [--dry-run]` | `wrote tests/<name>.spec.ts: N steps, M lines` | writes the test |
| `wp test run <name> [--verbose]` | `pass <name> (3s)` or `fail <name> (4s): <reason>` | `npx playwright test` |
| `wp test list` | one line per recorded flow | reads the flows folder |
| `wp test replay <name> [--no-start-check]` | `pass <name> (2s)` or `fail <name> (2s): <reason>` | walks the flow on the live page |
| `wp --help` | usage | - |

## Flags

| Flag | Where | What |
| --- | --- | --- |
| `--verbose` | actions, run, test run | the selector on every `ok` line; the runner's log |
| `--bounds` | snap, actions | show boxes; off by default because they cost the most |
| `--raw` | snap | the collected listing, unparsed |
| `--no-verify` | run | do not flag a step that changed nothing |
| `--settle MS` | any | how long the page may take to stop changing (default 1200) |
| `--timeout S` | any | the browser timeout for one command (default 30) |
| `--viewport WxH` | use, any | the window size (default 1280x800) |
| `--headed` | use, any | show the browser window |
| `--cdp ENDPOINT` | use, any | attach to an existing Chrome |
| `--locale xx-XX` | any | the browser locale |
| `--project DIR` | any | where to resolve Playwright from |
| `--dry-run` | setup, test init, test gen | print what would be written |
| `--force` | test gen | overwrite an existing test file |
| `--js` | test gen | write `.spec.js` instead of `.spec.ts` |
| `--success` / `--start` | test record | the end-state words and the start-screen words |

## Selectors instead of a ref

Every action accepts a selector directly, when there is no snapshot or the
control is not in it:

```
--testid T        data-testid (also data-test, data-cy, data-qa)
--id I            the element id
--role R          the ARIA role, with --name N to pin the accessible name
--label L         the field's label
--placeholder P   the field's placeholder
--text T          visible text
--x X --y Y       a point in the viewport
```

A ref is translated to the strongest selector the control has: test id, then
id, then role + name when that pair is unique, then text when that text is
unique, then the control's centre. Nothing is guessed: when none of those
exist the command refuses and tells you what to do.

## run

```bash
wp run "click #3; type #4 ahmed@x.io; key enter"
wp run "click #3" "type #4 hi"          # one argument per step
wp run "click #3; snap; click #12"      # snap between steps after a navigation
```

- One command, one final diff against the page you started from.
- The page is read after **every** step, so a step that fails, or that changes
  nothing, is named where it happened: `! step 2 (click) changed nothing`.
  The per-step reads cost latency, not output: only warnings print.
- A failing step stops the run, prints the steps that ran, what changed so far,
  and exits `1`.
- `snap` as a step refreshes silently; use it when the next step targets the
  new page.

## Behind the wrapper

```bash
wp click #3
# becomes one JSON request to the browser daemon:
{"cmd":"click","selector":{"testid":"save"},"url":"http://localhost:3000",...}
```

The daemon is `scripts/wp_bridge.mjs --serve`: one Playwright browser, an HTTP
socket on `127.0.0.1`, and no state of its own beyond the open page. It is
started by the first command that needs a page and closed by `wp stop` (or when
the machine restarts). `~/.web-pilot/browser.json` holds its port.

Things the bridge does that `wp` does not wrap (call it directly with
`curl -s localhost:<port>/cmd -d '{...}'` if you need them): `eval` (run a
snippet and get the value back), `goto-if-needed`, and `shot --full`.
