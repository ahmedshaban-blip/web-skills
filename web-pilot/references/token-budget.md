# What this costs, measured

Measured on a real page served locally: a board with a heading, a three-link
nav, a search form and a ten-row table with three controls per row - 19
controls in all. Character counts are exact; tokens are `chars / 4`, the usual
rough estimate for mixed English and code.

| Payload | Characters | ~Tokens |
| --- | --- | --- |
| the collected listing, `wp snap --raw` (JSON, one object per control) | 4674 | 1169 |
| `wp snap` | 495 | 124 |
| `wp click --testid edit-3`, nothing changed | 19 | 5 |
| `wp click #1`, nothing changed | 34 | 9 |
| `wp find Remove` | 19 | 5 |
| `wp state` | 123 | 31 |

One page read costs about 10% of the raw listing, and every action after it
costs about 5 tokens instead of another page.

## Where the savings come from

1. **Refs instead of payload.** `#7` replaces a role, a name, a test id and
   four numbers. The agent repeats `#7`, not `button "Edit" testid=edit-3`.
2. **Bounds dropped.** Boxes are the single biggest per-line cost and are only
   needed for coordinate clicks. `--bounds` puts them back.
3. **One line per control.** The collected listing is one JSON object per
   control (about 245 characters each); the snapshot is about 26.
4. **Attributes only when they earn their place.** `type=` only when it is not
   `text`; `testid=` or `id=` only when the control has one; `value=` only when
   the field has one; `off`/`out`/`on` only when true.
5. **Text rows only where they orient.** Headings and live messages
   (`role=alert`, `role=status`) are listed; ordinary page text is not, because
   the agent is not reading the page, it is acting on it.
6. **Deltas.** After an action the tool prints `-`, `+`, `~` lines only, and `=`
   when nothing moved. A navigation is the exception: when most of the page
   changed, printing the new page is cheaper than printing the diff, so it
   prints `full N` and the lines.
7. **Batching.** `wp run` does several actions in one command and prints one
   combined diff, so a five-step flow costs one `ok` line per step plus the
   diff, not five pages.
8. **No envelope.** No JSON wrapper, no repeated "found N elements", no per-call
   boilerplate. One line per control, one line per action.

## What is in context before any work

`SKILL.md` is about 8 KB (~2000 tokens) and is the only part loaded up front;
`references/` is read only when something needs it. The browser side (Playwright
plus Chromium) is on disk, not in the context.

## The baseline this replaces

Driving a page through a browser-automation MCP server means its tool catalog
sits in context before any work (tens of KB), and every read returns the page
in a verbose, structured form. `wp` keeps one copy of the page, in the smallest
form that still lets the agent act.
