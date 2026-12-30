# Performance, and where it goes

Read this when checking a page for jank, dropped frames or memory leaks.

A slow page reads as a broken page. This skill checks the things a design decision can break; the full audit belongs to `web-performance-optimization`, which owns the detection pass, the case catalogue and the measured numbers. Do not restate its catalogue here, and do not run a second audit beside it.

## What this skill checks before delivery

- **Layout shift.** Space reserved for images and embeds (`width` and `height`, or `aspect-ratio`), fonts preloaded or swapped without a reflow, nothing injected above content after paint.
- **The first paint.** A skeleton that matches the real layout instead of a spinner that collapses into content, and no full-page fade that hides a slow load.
- **Interaction cost.** The action the page exists for answers without a long task: no synchronous work in a click handler, no layout read after a write in a loop.
- **Lists.** Virtualised or paginated when the data is unbounded, keyed by a stable id, and no `map` over a thousand rows into the DOM at once.
- **Images.** Sized and served at the size they are drawn, with a modern format and a `srcset` where the layout is fluid. A 2000px image in a 400px slot is a finding.
- **Leaks.** A `setInterval`, `setTimeout`, `requestAnimationFrame`, `IntersectionObserver`, `ResizeObserver`, `MutationObserver`, `addEventListener` or subscription created in a component and never cleaned up. In React that is the effect's return function; in plain JS it is the teardown you wrote. A store subscription that only ever grows, and a cache that is never evicted, are the same finding.
- **Bundle.** A dependency pulled in for one function, an icon library imported whole, a component library imported from the barrel when a single import exists.

## How to report it

One line per finding, each labelled:

- **measured** - from a real run (a Lighthouse or Web Vitals number, a performance profile, a memory snapshot), with the number.
- **suspected from reading** - with the `file:line` that makes it suspect.

Say what the finding costs the user. A performance claim without a measurement is labelled suspected, never stated as fact.

## When to hand it over

Hand the page to `web-performance-optimization` when the question is a real measurement rather than a design check: LCP, INP or CLS against a target, a bundle budget, a regression between two builds, or a whole site rather than one page. Its audit mode reports before it fixes, and its own gate decides the mode.
