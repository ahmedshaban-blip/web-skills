# Brand reveal

First paint, the hero, logo and wordmark reveals, and the rules that keep a brand moment from costing a Core Web Vital.

## Contents

- [1. Decision table](#1-decision-table)
- [2. Rules](#2-rules)
- [3. Code](#3-code)
- [4. Never](#4-never)
- [5. Scope](#5-scope)

## 1. Decision table

| Interaction | Web pattern | Calm | Medium | Bold |
|---|---|---|---|---|
| **First paint** | Critical CSS, a skeleton that matches the layout, no blocking preloader | Content visible, no entrance | Content visible, one 220 ms fade of the section below the fold | Content visible, hero content staged after first paint |
| **Hero entrance** | `@keyframes` on the elements around the hero, never on the LCP element itself | No entrance | 450 ms fade + 16px rise, 35 ms stagger, max 3 | 700 ms fade + 26px rise, 55 ms stagger, max 4 |
| **Logo path draw** | `stroke-dasharray` + `stroke-dashoffset`, inline SVG | Static logo | 1200 ms draw | 1800 ms draw with a 60 ms per-path offset |
| **Logo mask reveal** | `clip-path: inset()` wipe across the mark | Static logo | 600 ms | 900 ms |
| **Wordmark stagger** | Per-glyph spans, `animation-delay: calc(var(--i) * 20ms)` | Static wordmark | 400 ms fade + 8px rise, 20 ms apart, max 8 glyphs | 600 ms fade + 16px rise, 25 ms apart, max 8 glyphs |
| **Logo shine sweep** | A gradient pseudo-element translated across the mark | Do not use | One sweep, 700 ms, once per session | One sweep, 1000 ms, on hover only |
| **Preloader** | Only when the app genuinely cannot render before data; capped at 2 s, then show the app | Do not use | Do not use | Logo + 900 ms minimum, exits into the header |
| **Preloader exit** | Opacity + scale on the overlay, header fades in underneath | 200 ms | 400 ms | 500 ms |
| **Font swap** | `font-display: swap` with a metric-matched fallback; never animate the swap | No motion | No motion | No motion |

## 2. Rules

1. **The web has no splash screen.** A preloader is a choice, and it is usually the wrong one: a skeleton that matches the layout is faster and never blocks the first paint.
2. **Never animate the LCP element.** If the hero heading or image is the largest paint, it is visible from the first frame; animate what surrounds it.
3. **A preloader has a hard cap.** Two seconds, then the page shows itself, whether or not the data arrived. A preloader that waits on a request is a white screen with a logo on it.
4. **A brand moment happens once.** Per session at most, and never on a route the user visits repeatedly.
5. **Total reveal budget: 900 ms calm, 1400 ms medium, 1900 ms bold.** After that, the page is being withheld.
6. **Skip on interaction.** A click or a key press during the reveal goes straight to the end state.
7. **The logo must exist without JavaScript.** SVG inline, visible by default, animated by a class that is added on load.
8. **Fonts are not animated.** A FOUT with a metric-matched fallback is the correct answer; a text fade-in is not.
9. **Reduced motion.** One 100 ms fade of the final composition, no draw, no stagger, no preloader animation. See `references/motion.md` §7.

## 3. Code

### Hero that does not touch the LCP element

```css
.hero-copy > * {
  animation: hero-in var(--motion-enter) var(--ease-out) both;
  animation-delay: calc(min(var(--i), 3) * var(--motion-stagger));
}
@keyframes hero-in {
  from { opacity: 0; transform: translateY(var(--motion-distance)); }
  to   { opacity: 1; transform: none; }
}
@media (prefers-reduced-motion: reduce) { .hero-copy > * { animation: none; } }
```

### Preloader with a hard cap

```js
const started = performance.now();
const MIN = 900;
const MAX = 2000;

Promise.race([ready(), new Promise((r) => setTimeout(r, MAX))]).then(() => {
  const wait = Math.max(0, MIN - (performance.now() - started));
  setTimeout(() => document.documentElement.dataset.ready = 'true', wait);
});
```

```css
.preloader { transition: opacity 400ms var(--ease-out); }
:root[data-ready="true"] .preloader { opacity: 0; pointer-events: none; }
```

### Logo draw that survives a JS failure

```css
.logo-path { stroke-dasharray: var(--len); stroke-dashoffset: 0; }
:root[data-animate="true"] .logo-path {
  animation: draw 1200ms var(--ease-in-out) both;
}
@keyframes draw { from { stroke-dashoffset: var(--len); } to { stroke-dashoffset: 0; } }
```

## 4. Never

- Fade in the hero image or heading.
- Block the first paint on a logo animation.
- Run a preloader on every navigation.
- Animate the wordmark glyph by glyph for a sentence; eight glyphs is the cap.
- Ship a logo that only appears after a script runs.
- Add a shine sweep that repeats.

## 5. Scope

Landing pages, marketing sites, app shells and authentication screens in any web stack. Native app splash screens are a different platform and are not covered.
