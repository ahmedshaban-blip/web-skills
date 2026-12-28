# Scroll

Scroll reveals, scroll-linked headers, parallax, FLIP reflow, long lists and the rules that keep a scrolling page at frame rate.

## Contents

- [1. Decision table](#1-decision-table)
- [2. Rules](#2-rules)
- [3. Code](#3-code)
- [4. Never](#4-never)
- [5. Scope](#5-scope)

## 1. Decision table

| Interaction | Web pattern | Calm | Medium | Bold |
|---|---|---|---|---|
| **Scroll reveal** | IntersectionObserver adds a class once; CSS runs the transition | Off by default: content is simply there | 220 ms fade + 12px rise, once, max 5 per view | 320 ms fade + 20px rise, 35 ms stagger, max 6 |
| **Scroll-linked header** | `animation-timeline: scroll()` behind a feature check, or an IntersectionObserver sentinel on the content | Header sticks, no motion | Title fades over 60px of scroll | Parallax factor 0.3, title fades + 4px rise |
| **Parallax** | `translate3d` driven by a scroll timeline, or a rAF-throttled read | Off | 0.15 factor, max 48px travel | 0.3 factor, max 48px travel |
| **FLIP reflow** | Measure first and last rects, transform between them, release | 200 ms ease-out | 320 ms ease-out | 450 ms with a 35 ms per-item offset |
| **Infinite list** | Append rows, animate only the new page of rows, keep the scroll anchor | 150 ms fade, no travel | 220 ms fade + 8px rise, 35 ms stagger on the new rows only | 300 ms fade + 12px rise, 55 ms stagger, max 6 |
| **Smooth anchor scroll** | `scroll-behavior: smooth`, gated; `scroll-margin-block-start` for the sticky header | Instant jump | Smooth, 400 ms equivalent | Smooth with a 26px offset |
| **Sticky element** | `position: sticky`, no animation of its own geometry | Instant stick | 200 ms shadow fade as it sticks | 240 ms shadow + height of contents, never the bar itself |
| **Overscroll** | `overscroll-behavior` on the scroller; the browser's own bounce is not reproducible | Leave it to the browser | Leave it to the browser | Leave it to the browser |
| **Scroll progress bar** | `scaleX` from a scroll timeline, `transform-origin: 0 50%` | 0 duration, direct mapping | 0 duration, direct mapping | 0 duration, direct mapping |

## 2. Rules

1. **Never read layout in a scroll handler.** Use a scroll timeline where supported, and an IntersectionObserver otherwise. If you must read, read inside `requestAnimationFrame` and only what you need.
2. **Reveals fire once.** A section that re-animates every time it scrolls back into view is a page that fights the reader.
3. **Reveal only what is near the viewport.** Observe the elements, do not animate a list of 300 on mount.
4. **Nothing above the fold is revealed.** The first screen is painted, not performed: a reveal there delays the largest paint.
5. **Cap parallax at 48px and never combine it with a zoom.** Both move the whole visual field.
6. **FLIP, not height animation,** when a filter or a sort changes the layout.
7. **Keep the scroll anchor.** When rows are inserted above the viewport, adjust `scrollTop` by the inserted height so the user does not jump.
8. **`scroll-behavior: smooth` is motion.** Gate it on `prefers-reduced-motion`, and remember it also affects programmatic scrolls.
9. **Scroll-driven animations need a feature check.** `CSS.supports('animation-timeline: view()')` and a static fallback that still shows the content.
10. **Reduced motion.** No parallax, no reveals, no smooth scrolling: content is visible and jumps are instant. See `references/motion.md` §7.

## 3. Code

### Reveal once, with an observer

```js
const io = new IntersectionObserver((entries) => {
  for (const entry of entries) {
    if (!entry.isIntersecting) continue;
    entry.target.dataset.revealed = 'true';
    io.unobserve(entry.target);
  }
}, { rootMargin: '0px 0px -10% 0px' });

document.querySelectorAll('[data-reveal]').forEach((el) => io.observe(el));
```

```css
[data-reveal] { opacity: 0; transform: translateY(var(--motion-distance)); transition: opacity var(--motion-move) var(--ease-out), transform var(--motion-move) var(--ease-out); }
[data-reveal][data-revealed="true"] { opacity: 1; transform: none; }
@media (prefers-reduced-motion: reduce) { [data-reveal] { opacity: 1; transform: none; } }
```

### Scroll-linked header, with a fallback

```css
@supports (animation-timeline: scroll()) {
  .page-title {
    animation: title-out linear both;
    animation-timeline: scroll();
    animation-range: 0 120px;
  }
  @keyframes title-out {
    to { opacity: 0; transform: translateY(-4px); }
  }
}
```

### FLIP for a reordered list

```js
export function flip(container, mutate) {
  const before = new Map();
  for (const el of container.children) before.set(el, el.getBoundingClientRect());
  mutate();
  for (const el of container.children) {
    const a = before.get(el);
    if (!a) continue;
    const b = el.getBoundingClientRect();
    const dx = a.left - b.left, dy = a.top - b.top;
    if (!dx && !dy) continue;
    el.animate([{ transform: `translate(${dx}px, ${dy}px)` }, { transform: 'none' }], {
      duration: 320, easing: 'cubic-bezier(0.33, 1, 0.68, 1)',
    });
  }
}
```

## 4. Never

- Attach an `onscroll` handler that reads `getBoundingClientRect()` on every element.
- Reveal the hero, the LCP image, or anything above the fold.
- Use `scroll-behavior: smooth` without the reduced-motion gate.
- Animate `top` or `margin-top` for a sticky header.
- Reset `scrollTop` on every render of a list.
- Ship a parallax that runs under a fixed header with a backdrop blur.

## 5. Scope

Any scrolling page or container. Native scroll physics, momentum and overscroll bounce are the browser's and are not re-implemented here; where a design asks for a "custom scroll feel", the answer is usually no.
