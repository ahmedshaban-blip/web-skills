# When something goes wrong

`wp` prints one line starting with `err:` and exits non-zero. Exit `1` is the
page or the connection, `2` is how you called it, `3` is a question for the
user.

| Line | Cause | Fix |
| --- | --- | --- |
| `err: no ref #12 (last snap had 19 refs)` | the page changed, or the state file is from another session | `wp snap` |
| `err: no app selected` | no `wp use` yet | `wp use http://localhost:3000` |
| `err: Playwright is not installed here` | the project has no Playwright | `npm install -D playwright && npx playwright install chromium` |
| `err: bridge not found: node` | Node is not on PATH | install Node 18+, or set `WP_NODE` |
| `err: timed out: ...` | the words never appeared, or the page is stuck | check the page, `wp snap`, or wait for words that do appear |
| `err: nothing matched that selector` | the control is gone, hidden, or in an iframe | `wp snap`, then act on a ref |
| `err: the browser stopped answering` | the browser died | the next command starts a new one; `wp snap` again |
| `err: net::ERR_CONNECTION_REFUSED` | the dev server is not running, or the URL is wrong | start the user's dev command |
| `err: unknown flag --x` | a typo | `wp --help` |

## No error, but the result is wrong

**The page is thin or empty.** The snapshot lists what you can act on plus
headings and live messages. A page whose content is text (an article, a table
of plain cells) has little to act on: use `wp find` for a phrase, or read the
source.

**A click says ok and nothing happens.** In order: the control is `off`
(disabled), or `out` (off screen, scroll to it), or a cookie banner covers it,
or the control opens something after a delay longer than the settle window:
`wp wait "the words"`.

**Two controls share one name.** `wp` will not use `--text` for an ambiguous
name; it clicks the centre of the ref's box instead. If that is wrong, use
`--testid` or `--role ... --name ...` with an ancestor in the text.

**A field cannot be typed into.** It has no test id, no id, and no unique
label: click it, then `wp type --x .. --y ..`? No: give it a label or an id in
the app, or use `--placeholder`.

**Refs jump around between runs.** The state file was deleted, or another
target is in use. Refs are per target (`tgt=...` in `wp state`).

**The delta is `=` but the page did change.** The change happened after the
settle window (a poll, a streamed response, a long animation). `wp wait
"words"` is the fix; `--settle 3000` widens the window for one command.

## Tests

| Line | Cause | Fix |
| --- | --- | --- |
| `err: no recorded flow 'x'` | the flow was never saved | `wp test record x`, act, `wp test stop` |
| `err: nothing was recorded` | `wp test stop` with no action in between | record at least one action |
| `err: ... exists; pass --force` | the test file is already there | regenerate with `--force`, or edit the file and stop using `gen` for it |
| `err: @playwright/test is not installed` | the project has no runner | `npm install -D @playwright/test` |
| `fail <name> (...): ...` | the test ran and the page did not match | a real finding: fix the app, or re-record the flow |
| `// TODO` in the generated test | a step had no selector a locator can use | give the control a `data-testid`, then re-record |

A generated test that fails because the app changed is doing its job. A
generated test that fails because a step lost its selector shows up as a `TODO`
line, not as a wrong action.

## Cost regressions

If a snap suddenly costs thousands of characters, the page has a huge number of
controls (a long unvirtualized list, a table with a button in every row). Use
`wp find` for the control you want, and `wp click --testid` on it directly.
