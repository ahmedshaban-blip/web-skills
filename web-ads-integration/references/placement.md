# Placement discovery

Read this when: Step 3, integration mode, on a site that has no ads yet.

## Cheap by design

This phase is where a token budget disappears. Keep it to one pass:

- **Inventory from the script and the routes, never from file contents.** `scripts/page_map.py` reads the framework, the router and the page files and returns one compact JSON. Do not grep for pages, do not open `node_modules`, `dist`, `.next` or a build folder.
- **Skip**: tests, stories, API routes, config, generated files, and anything that is not a page.
- **Open only the candidates**, at most about 40 lines each: the header, the main content area, the list or the form. **Once.** No second pass to confirm.
- **Produce the proposal from that one read.** If a page is still ambiguous, mark it "unknown, ask" instead of reading more.
- No full-file reads, no summarising the codebase, no re-reading to double-check.

## What each page can carry

| Page kind | Format | Why |
|---|---|---|
| article or content page | display, in-article | stable space around the text, out of the way of controls |
| feed, list or search results | in-feed | the layout can absorb an ad-shaped item |
| end of a flow, a level or an article | web interstitial | a natural break |
| a real thing to pay for: an extra read, a tool, a download | rewarded | the reader gets something back |
| every page, stuck to the viewport | anchor | it never moves the content, and it is dismissible |

**Never on**: a page with no content (error, not found, empty, maintenance, confirmation), a form or checkout, and legal or policy pages.

**Sign-in and sign-up** depend on the level, and the rule and its conditions live in `intensity.md`. Do not restate them here.

## The rules behind the table

- **Rewarded** only where there is something real to unlock, and only with an opt-in screen the user owns. Never on a page with nothing to unlock.
- **Web interstitial** at a natural break, never on the first navigation of a session, never on every click.
- **Display** where there is stable space, and never over content or a control.
- **In-feed** in a feed whose layout can absorb an ad-shaped item, at a stable index.
- **Anchor** is a viewport overlay, so it is excluded wherever it would sit on top of a control.
- One format per placement unless there is a reason for two, and then the reason is written down.

## The proposal

A three column table, then wait:

```text
| Page | Ad type | When it shows |
|---|---|---|
| /blog/[slug] | in-article | after the third paragraph, once the reader scrolls past it |
| /tools | rewarded | when the reader taps Export after using the free runs, and the reward is one more export |
| every page | anchor | fixed at the bottom, dismissible, never over a control |
```

- The third column carries the real trigger for anything that is not a static unit: the reader action that comes before it.
- A rewarded row names the reward, not only the format.
- Under the table, one line: the pages deliberately left without ads and the reason, so the user sees they were a decision and not an omission.
- Terse on purpose. This is the approval artifact and has to read in one glance, not a report.
- **Wait for approval.** No ad code is written before the user approves it, and the implementation plan in Step 5 builds on it.
