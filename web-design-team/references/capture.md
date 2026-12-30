# Capture, before the council

Read this when a page is finished and the council is about to sit.

The council never votes blind. Capture is a stage of the pipeline, it comes before the vote, and its output is what the five members look at: the render matrix from [matrix.md](matrix.md), the audit report from [audit.md](audit.md), and any cell that is missing named as an open item.

## The one question

Ask it once, in one message, numbered, with a default:

```
The page is ready for review. How should it be captured?
1. The built-in render matrix on the running dev server - the default
2. A live URL through web-hillclimb, for the real rendered page
3. Both
```

Option 1 is the default: it is the same matrix every run, it needs no second tool, and it is the one the audit already produces. Option 2 is for a page whose real environment matters: production data, a CDN, a third-party script that only exists there. If he picks 2 or 3, ask for the URL in the same message and proceed.

## What the matrix is

Three viewports, two themes, two locales: 360, 768 and 1440, light and dark, en and ar. A screenshot and a DOM snapshot per cell, then the DOM checks, axe, the state matrix and the performance budget. All of it is in [matrix.md](matrix.md); this page only decides which route produces it.

## Route 1: the built-in matrix

`node scripts/audit.mjs --url http://localhost:3000/<page> ...` renders every cell with Playwright, runs the DOM checks and axe, and writes the report. If Playwright is not installed the cells are `skipped` with the reason, and the council is told that before it sits: a page that could not be rendered is not a page that passed.

## Route 2: web-hillclimb capture

- Ask for the URL, and use `web-hillclimb`'s own capture commands to photograph the real page at the same three viewports and both themes. Its commands and flags are its own; read its skill rather than restating them here.
- The climb loop is **not** part of capture. Capture is the images; the score and the blind before and after comparison are the optional stage in [hillclimb.md](hillclimb.md), after the council.
- If Playwright or the browser turns out to be unavailable, say so, name what is missing, and fall back to the built-in matrix only with his agreement.

## What the council receives

- The images from the matrix, the audit summary, and the list of cells that are missing.
- Nothing else. The council does not vote on a description of the page.

## Re-capture after a fix

When a member fails an item, the fix is followed by another capture before that item can pass. It is scoped, not the whole matrix: only the cells the change touched, on the same route as the first capture. If the fix moved a global token, every cell that uses that token is re-captured, and the verdict says so. The rules, including the two-round cap, are in [council.md](council.md).

## No capture, no council

If the capture stage did not run, the council does not sit, and that is said plainly rather than worked around. Capture is mandatory; the climb stays optional.
