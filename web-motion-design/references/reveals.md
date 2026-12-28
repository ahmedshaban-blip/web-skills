# Reveals

clip-path wipes, masks, 3D flips, SVG path drawing and circular reveals, with the compositor cost of each.

## Contents

- [1. Decision table](#1-decision-table)
- [2. Rules](#2-rules)
- [3. Code](#3-code)
- [4. Never](#4-never)
- [5. Scope](#5-scope)

## 1. Decision table

| Interaction | Web pattern | Calm | Medium | Bold |
|---|---|---|---|---|
| **Clip-path wipe** | `clip-path: inset()` or `polygon()` transition between two states | 375 ms ease-in-out | 900 ms ease-in-out | 1400 ms ease-out quint |
| **Mask reveal** | `mask-image` with a moving gradient, or an SVG mask | 375 ms | 900 ms | 1400 ms |
| **3D flip** | `rotateY` with `transform-style: preserve-3d`, `backface-visibility: hidden` | 375 ms, no perspective | 600 ms with 800px perspective | 950 ms with perspective and a slight lift |
| **SVG path draw** | `stroke-dasharray` + `stroke-dashoffset` transition, or WAAPI | 600 ms linear | 1200 ms ease-in-out | 1800 ms ease-out |
| **Circular reveal** | `clip-path: circle()` grown from the click point, via WAAPI | 375 ms | 900 ms | 1400 ms |
| **Text mask reveal** | `background-clip: text` with a moving highlight, or a per-line clip | 400 ms | 800 ms | 1200 ms |
| **Gradient wipe** | `background-position` on a gradient, or a pseudo-element `translateX` | 300 ms | 600 ms | 900 ms |
| **Image mask expand** | The card's image grows into the page, with `view-transition-name` or FLIP | Do not use | 380 ms | 520 ms |

## 2. Rules

1. **A clip is a paint cost, not a layout cost.** It is cheaper than animating size, and still not free on a large area: keep it to the element that is revealing.
2. **`clip-path` animates between two paths of the same kind.** `inset()` to `inset()` interpolates; `inset()` to `circle()` does not, and jumps.
3. **A wipe is one shot.** A reveal that repeats on every scroll is noise; see `references/scroll.md`.
4. **Do not animate `mask-image` with a huge blur radius.** The blur re-rasterises every frame.
5. **A 3D flip needs `perspective` on the parent,** not on the flipping element, and a fixed size or the faces collapse.
6. **`stroke-dashoffset` needs a measured path length.** `path.getTotalLength()` in JS, or a value larger than the path.
7. **Circular reveals start where the user clicked.** Take the pointer coordinates from the event; a reveal from the centre of a button far from the click reads as unrelated.
8. **Reduced motion.** Replace every reveal with a 100 ms fade, and show the final composition. See `references/motion.md` §7.

## 3. Code

### Wipe

```css
.panel { clip-path: inset(0 100% 0 0); transition: clip-path var(--motion-enter) var(--ease-in-out); }
.panel[data-open="true"] { clip-path: inset(0 0 0 0); }
@media (prefers-reduced-motion: reduce) { .panel { clip-path: none; transition: opacity 100ms linear; } }
```

### SVG path draw

```js
const path = document.querySelector('.logo-path');
const length = path.getTotalLength();
path.style.strokeDasharray = `${length}`;
path.style.strokeDashoffset = `${length}`;
path.animate(
  [{ strokeDashoffset: length }, { strokeDashoffset: 0 }],
  { duration: 1200, easing: 'ease-in-out', fill: 'forwards' },
);
```

### Circular reveal from the click point

```js
export function revealFrom(el, x, y) {
  const r = Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y));
  return el.animate(
    [{ clipPath: `circle(0px at ${x}px ${y}px)` }, { clipPath: `circle(${r}px at ${x}px ${y}px)` }],
    { duration: 900, easing: 'cubic-bezier(0.65, 0, 0.35, 1)', fill: 'both' },
  );
}
```

## 4. Never

- Animate `clip-path` on a full-page container that also scrolls.
- Mix path types in one `clip-path` transition.
- Use a flip on text the user is reading.
- Reveal the same content twice.
- Leave a `stroke-dashoffset` at its initial value when JS fails: the SVG must be visible without the animation.

## 5. Scope

CSS and SVG reveals in any web stack. Shader-based and WebGL reveals are in `references/technique.md`.
