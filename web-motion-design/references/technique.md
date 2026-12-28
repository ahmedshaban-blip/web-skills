# Technique

The technique catalogue: transitions, keyframes, WAAPI, springs, FLIP, masks, transforms, path drawing, canvas, scroll-driven timelines, text and procedural backgrounds.

## Contents

- [1. Decision table](#1-decision-table)
- [2. Rules](#2-rules)
- [3. Code](#3-code)
- [4. Never](#4-never)
- [5. Scope](#5-scope)

## 1. Decision table

| Interaction | Web pattern | Calm | Medium | Bold |
|---|---|---|---|---|
| **Transition** | `transition-property` named explicitly, durations from tokens | 120–250 ms | 180–600 ms | 240–950 ms |
| **Keyframes** | `@keyframes` + `animation-fill-mode: both`, `animation-delay` for sequence | One shot, 200 ms | One shot, 450 ms | One shot, 700 ms |
| **WAAPI** | `element.animate()` with `fill: 'both'`, cancelled on cleanup | 200 ms | 450 ms | 700 ms |
| **Spring** | Framer Motion spring, or a `linear()` sample of a spring in CSS | Stiffness 180, damping 30 | Stiffness 240, damping 26 | Stiffness 300, damping 20 |
| **Friction and momentum** | Velocity from pointer samples, then a decaying translate | No momentum | Decay over 400 ms | Decay over 600 ms |
| **FLIP** | Measure, transform, release; WAAPI between the two rects | 200 ms | 320 ms | 450 ms |
| **Clip and mask** | `clip-path` or `mask-image` on the revealing element only | 375 ms | 900 ms | 1400 ms |
| **2D and 3D transforms** | `translate`, `scale`, `rotate`, `rotateY` with `perspective` on the parent | Translate only | Translate + scale | Translate + scale + rotate, no more than two axes |
| **Path draw** | `stroke-dasharray`/`stroke-dashoffset`, length from `getTotalLength()` | 600 ms | 1200 ms | 1800 ms |
| **Canvas particles** | One `<canvas>`, one rAF loop, paused off-screen | Off | ≤ 200 particles | ≤ 500 particles, DPR-capped at 2 |
| **Scroll-driven** | `animation-timeline: scroll()`/`view()`, IntersectionObserver fallback | No motion | Reveal once | Reveal + parallax, capped at 48px |
| **Text motion** | Per-word or per-glyph spans, max 8; `background-clip: text` for a highlight | None | 400 ms, 20 ms apart | 600 ms, 25 ms apart |
| **Image motion** | `scale` inside an `overflow: hidden` frame, or a cross-fade | 150 ms | 220 ms | 300 ms |
| **Procedural background** | CSS gradients, an SVG noise filter, or a tiny canvas | Static | Static | One slow drift, ≤ 20 s, pausable |
| **Typed custom properties** | `@property` so a custom property can be interpolated | 200 ms | 400 ms | 600 ms |

## 2. Rules

1. **Pick the technique from `references/toolkit.md`, then use it this way.** The catalogue does not override the ladder.
2. **A spring in CSS is a `linear()` sample, not a `cubic-bezier`.** A bezier can overshoot once; a spring settles. If the overshoot matters, let the library own it.
3. **FLIP is the only correct way to animate a layout change.** Measure both rects, apply the inverse transform, then animate to none.
4. **Masks and clips are paint-bound.** Keep them on the element that reveals, not on an ancestor that contains the page.
5. **Canvas is for many small things.** One loop, one canvas, device pixel ratio capped at 2, and a pause when off-screen or when the tab is hidden.
6. **Scroll-driven animation needs a feature check** and a fallback that shows the content.
7. **Text motion caps at eight glyphs.** Per-glyph spans break selection, search and screen readers: keep the text in one accessible node and hide the decorative spans from assistive tech.
8. **A procedural background is decoration.** It never sits behind text without a contrast check, and it never runs on a page that already animates.
9. **`@property` is the way to animate a gradient or a number in pure CSS.** Without it the property is not interpolable and the transition jumps.
10. **Reduced motion.** Springs become instant, particles stop, scroll-driven timelines freeze at their end state, and text motion is dropped. See `references/motion.md` §7.

## 3. Code

### A `linear()` spring, sampled once

```css
:root { --ease-spring: linear(0, 0.009, 0.035 2.1%, 0.141 4.4%, 0.281 6.7%, 0.462 9.1%, 0.641 11.4%, 0.794 13.7%, 0.903 16%, 0.972 18.4%, 1.006 20.7%, 1.019 23%, 1.019 27.7%, 1.004 32.3%, 0.992 37%, 0.988 41.6%, 0.991 46.3%, 0.999 55.6%, 1.001 65%, 1 100%); }
```

### Typed custom property, animating a gradient stop

```css
@property --glow { syntax: '<percentage>'; inherits: false; initial-value: 0%; }
.card { background: radial-gradient(circle at 50% 0%, rgb(99 102 241 / 0.25) var(--glow), transparent 60%); transition: --glow 400ms var(--ease-out); }
.card:hover { --glow: 40%; }
```

### FLIP, minimal

```js
export function flipOnce(el, mutate, duration = 320) {
  const first = el.getBoundingClientRect();
  mutate();
  const last = el.getBoundingClientRect();
  const dx = first.left - last.left, dy = first.top - last.top;
  if (!dx && !dy) return;
  el.animate(
    [{ transform: `translate(${dx}px, ${dy}px)` }, { transform: 'none' }],
    { duration, easing: 'cubic-bezier(0.65, 0, 0.35, 1)' },
  );
}
```

## 4. Never

- Animate a `cubic-bezier` and call it a spring.
- Run a canvas loop at device pixel ratio 3 on a 4K screen for a decorative blob.
- Split a sentence into spans and leave the screen reader reading letter by letter.
- Animate `filter: blur()` on a large image every frame.
- Use `@property` without checking that the browser supports it; the fallback must be a static value.

## 5. Scope

Techniques available to any web stack. Framework-specific APIs live in `references/toolkit.md`; this file is about what the technique does and what it costs.
