# The render and state matrices

Read this when the page is rendered for review: the cells, the DOM checks, the states, the performance budget and the RTL pass.

## The render matrix

Every cell is one screenshot plus one DOM snapshot. The default is three viewports, two themes and two locales: twelve cells.

| Axis | Values | Why |
| --- | --- | --- |
| Viewport | 360, 768, 1440 | phone, tablet, desktop; the two ends catch most layout failures |
| Theme | light, dark | a token pair that passes in one theme can fail in the other |
| Locale | en, ar | the RTL pass is a render, not a review of the code |

`node scripts/audit.mjs --url <page> --viewports 360,768,1440 --themes light,dark --locales en,ar`

## The DOM checks

Run on the snapshot of every cell, by `scripts/lib/render.mjs` and `scripts/lib/geometry.mjs`:

- **Horizontal scroll**: `scrollWidth` beyond `innerWidth` is a P0. A page that scrolls sideways on a phone is broken.
- **Off viewport**: an element whose box crosses the viewport edge.
- **Clipped text**: a text node whose `scrollWidth` or `scrollHeight` exceeds its box.
- **Overlap**: two element boxes intersecting, above a small-area threshold so borders and icons do not spam it.
- **Spacing histogram**: the gaps between siblings, counted against the token scale. A gap off the scale is reported with the nearest step, so the fix is named.
- **Font families**: more than two families on one page is a P2.

## The state matrix

Six states, each captured at the smallest viewport and both themes:

| State | How to reach it | What is checked |
| --- | --- | --- |
| loading | a route with the data delayed | the skeleton mirrors the page: same blocks, same places |
| empty | a query that returns nothing | it invites an action, not an apology |
| error | a forced failure | it says what happened and what to do |
| long text | the longest real string, not lorem | no clipping, no layout jump |
| offline | the network cut in the browser | the page says so and keeps what it had |
| RTL | the locale cell | logical properties, mixed Arabic and Latin, numbers and dates |

A missing state is an automatic finding from the UX Critic, not an opinion. The skeleton comparison is the same check the council runs: the blocks in the skeleton against the blocks in the page.

## The performance budget

Stated before the run, then measured with a Playwright trace:

- LCP, CLS, INP and long tasks for the page's own job.
- Frame drops for the animation the page ships, from the trace.
- The bundle the page pulls, if the build can report it.

A number without a budget is trivia. If the project has no budget yet, propose one from the page's job and record it in the brief file before measuring.

## The RTL and i18n pass

- `dir` on the document, and no layout that depends on left and right.
- Logical properties: `margin-inline`, `padding-inline`, `inset-inline`, `text-align: start`.
- Mixed Arabic and Latin in one line, without the line breaking apart.
- Numbers, dates and currency through the formatter, not string concatenation.
- Icons that carry direction mirrored, icons that do not, not.
