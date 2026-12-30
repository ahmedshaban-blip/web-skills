# The audit layer

Read this when a page is being evaluated rather than built.

Ten stages, in this order. The heavy work is local; the model reads the summary, not the images.

## 1. The brief

`references/understanding.md`. Without it the audit refuses to run.

## 2. The source scan

`node scripts/audit.mjs --src src` runs `scripts/lib/slop.mjs`: hex literals, arbitrary Tailwind values, Inter as the font, gradients, glow shadows, ALL-CAPS eyebrows, monospace labels, glassmorphism, emoji icons, arrows in button text, middle dots, lorem, fake window chrome. Every hit carries `file:line`. It produces tells only: the Design Critic judges them against the brief, and a page with no written concept fails whatever the scan says.

## 3. The Tailwind adapter

`--tailwind tailwind.config.js` reads the project's own spacing scale, then flags classes that leave it (`p-13`) and arbitrary values (`gap-[7px]`). Without a config the default scale is used and the report says so. Detail: [tokens-audit.md](tokens-audit.md).

## 4. The token file

`--tokens tokens.json` audits the scales, the colour roles, the token-pair contrast, the orphans and the duplicates. Detail: [tokens-audit.md](tokens-audit.md).

## 5. The render matrix

The capture stage decides which route produces it; see [capture.md](capture.md). Everything below is the built-in route.

`--url http://localhost:3000/page` with Playwright: 360, 768 and 1440, both themes, both locales, a screenshot and a DOM snapshot per cell. Detail: [matrix.md](matrix.md).

## 6. Accessibility, measured

axe-core through Playwright on every cell: alt text, labels, landmarks, heading order, ARIA, target size, focus visible. A real tab-order pass and one at 200% zoom. Contrast stays measured from the tokens, so it is checked in both themes.

## 7. The state matrix

loading or skeleton, empty, error, long text, offline, RTL. A missing state is an automatic finding, and the skeleton's blocks are compared with the page's, so a mismatch fails. Detail: [matrix.md](matrix.md).

## 8. The performance budget

LCP, CLS, INP and long tasks, plus frame drops from a Playwright trace for the animation. The budget is stated before the run, not after. Detail: [matrix.md](matrix.md).

## 9. The report

`--out .audit/report.json`, schema `web-design-audit/1`: the repro block (commit, url, viewports, themes, locales, node, playwright, axe), the brief, every check with `measured`, `judged` or `skipped` and a reason, the findings with their evidence, the grades with their basis, `estimated`, and `diff` against `--prev`.

A re-run on the same commit, viewports, themes and locales must produce the same measured numbers. If it does not, the difference is a finding about the tooling, not a grade.

## 10. The summary

`node scripts/audit.mjs ...` prints at most 20 lines: the summary line, the worst findings with their evidence, one line when the grade is an estimate, and one line per skipped check. That summary is what the model reads. A screenshot is opened only when a finding needs eyes on it.

## Degrading, never pretending

Playwright and axe are optional. Without Playwright the render matrix, the DOM checks, the state captures and the performance trace are `skipped` with `playwright is not installed`, and the summary says which. Without axe the accessibility checks are `skipped` the same way. A skipped check is never reported as passed, and a grade built only on the source scan says so.

## What this layer is not

It is not a replacement for `design-auditor`'s A-F product grade, and it does not restate `web-performance-optimization`'s catalogue: it runs the checks this skill's standards require and hands real measurement work to those skills when the question is bigger than one page.
