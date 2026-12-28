# Performance, shift and leaks

Motion is only finished when it holds the frame budget. A frame is 16.7 ms at 60 Hz and 8.3 ms at 120 Hz; aim for the work to fit in the paint step, not the layout step, so slower devices have room.

Measure on a throttled CPU and on a real mid-range phone, never on a fast laptop only.

## 1. Frame-budget rules

| Rule | Why | Check |
|---|---|---|
| Animate `transform`, `opacity` and `filter` only | These are composited: no layout, no paint of siblings | Look for `transition:` or `@keyframes` touching `width`, `height`, `top`, `left`, `margin`, `padding`, `gap`, `font-size` |
| Never animate layout on a large subtree | Layout runs every frame and can cascade to siblings | A card that contains a list and animates its own height |
| Use FLIP when the layout has to change | Measure, transform, then release the transform | A filter or sort that reflows rows |
| Do not animate `box-shadow` on large or moving elements | Each frame repaints the shadow | Animated card shadows on a grid, hover lifts on 50 cards |
| Keep `filter: blur()` and `backdrop-filter` off moving content | Both re-rasterise every frame | A blurred sticky header that changes size on scroll |
| Scope `opacity` to a small subtree | A transparent layer still composites its whole area | `opacity` on a full-page wrapper while a list scrolls inside |
| `will-change` on the two or three elements that really animate, and removed after | Every promoted layer costs GPU memory | `will-change: transform` in a base class, or on every list row |
| No per-frame work in scroll or pointer handlers | The handler runs before paint, and a slow one drops frames | `getBoundingClientRect()` inside a scroll listener |
| Batch reads and writes | Reading layout after a write forces a synchronous reflow | `offsetHeight` read inside a loop that also sets styles |
| Drive values with `requestAnimationFrame`, or a CSS timeline | It is the only place a frame-aligned update belongs | `setInterval(fn, 16)` |
| Virtualise long lists | A hundred DOM nodes animating is a hundred compositor layers | A 500-row table with an entrance animation |
| Use `content-visibility: auto` for long offscreen sections | Skips rendering work you cannot see | A long marketing page with heavy sections below the fold |
| Prefer CSS scroll-driven timelines over scroll listeners | The browser runs them off the main thread | `scroll` listener that sets a transform on every tick |

Implicit versus explicit on the web:

- **CSS transition** for one property changing because state changed. No JavaScript, nothing to clean up.
- **CSS keyframes** for a fixed one-shot sequence or a loop.
- **WAAPI or a library** when the motion has to be started, paused, reversed or cancelled from code, or follows a gesture.
- **Do not** reach for a library to replace a two-line transition. Extra dependencies need a reason; say what it is if you add one.

## 2. Layout shift (CLS)

Motion must never move content the user is already reading.

- Reserve space for anything that loads late: `aspect-ratio` on images and video, `min-height` on a container that will fill, skeleton blocks with the final height.
- Never animate `height`, `top` or `margin` on an element above the fold on first paint. An entrance that pushes the page down is a shift, not a flourish.
- A sticky header that changes height on scroll shifts everything under it: keep the height fixed and animate the contents instead.
- A font that swaps in late shifts text: `font-display: swap` with a metric-compatible fallback, or `optional` for body text.
- Toasts and banners that push content: overlay them, or reserve the space before showing them.

## 3. Largest Contentful Paint (LCP)

- **Do not animate the LCP element in from `opacity: 0`.** The browser counts paint when the element is actually visible, so a 600 ms fade in becomes 600 ms of LCP.
- Do not wrap the hero image or heading in a staggered reveal that starts hidden. If the page needs an entrance, animate what is around the hero, not the hero itself.
- Preload the hero image and the font it needs; a delayed image is a delayed LCP whatever the animation does.
- Above the fold, prefer a transition that starts from a visible state.

## 4. Interaction to Next Paint (INP)

- A click handler that starts an animation must finish fast: do the state change first, then animate, and never measure layout in the same handler without a frame between.
- Long tasks block the animation's first frame. If the handler does heavy work, move it after the paint (`requestAnimationFrame` or `scheduler.postTask` where available).
- Do not block the click on the animation finishing: state, focus and the URL update immediately, motion follows.

## 5. Cleanup rules

Every one of these must be removed when the component unmounts, the page navigates, or the effect re-runs:

- `addEventListener` on `window`, `document` or any element (including `scroll`, `pointermove`, `resize`, `matchMedia`'s `change`)
- `requestAnimationFrame` loops and their ids
- `setTimeout` / `setInterval`
- `IntersectionObserver`, `ResizeObserver`, `MutationObserver`
- `Animation` objects from `.animate()` that are still running
- GSAP timelines, `ScrollTrigger` instances and `gsap.matchMedia()` contexts
- Framer Motion is handled by unmounting the component, but a manually created `AnimationPlaybackControls` is yours to `stop()`
- Web Audio nodes and `AnalyserNode` loops
- Video elements (pause and clear `src` when a modal closes)

In React:

```jsx
useEffect(() => {
  const mq = matchMedia('(prefers-reduced-motion: reduce)');
  const onChange = () => setReduce(mq.matches);
  mq.addEventListener('change', onChange);
  const id = requestAnimationFrame(tick);
  return () => {
    mq.removeEventListener('change', onChange);
    cancelAnimationFrame(id);
  };
}, []);
```

Plus:

- Never keep a reference to a DOM node in a module-level variable "for later". It outlives the page and pins the whole tree.
- A listener added inside a handler must be removed by that handler's own cleanup, not by a different one.
- An animation that runs while the tab is hidden is wasted work: `document.visibilityState` and the Page Lifecycle API let you pause loops.

## 6. What to inspect before saying it is done

Run these, in this order, and report the result:

1. `motion_audit.py` (this skill's script) over the changed paths: `python3 scripts/motion_audit.py <paths>`. It flags layout properties in transitions, `transition: all`, literals where tokens exist, missing reduced-motion handling and unbounded loops.
2. The project's own checks: type-check, lint, tests. They must pass before any of this counts.
3. Chrome DevTools, Performance panel, with 4x CPU throttling: record the page while entering it, opening the overlay, scrolling the list and completing the action. No long task over 50 ms in the animation path, no frame over 16.7 ms during the enter sequence.
4. DevTools, Rendering panel: "Paint flashing" on. Only the animated subtree should flash. The whole page flashing means a layer is missing or a property is not composited.
5. Layout Shift regions: reload and watch for shifts. Anything above the fold that moves is a bug, not a style choice.
6. Lighthouse (or the field data you have) for LCP, CLS and INP before and after, on the same build settings. Report both numbers.
7. Toggle the OS "reduce motion" setting and walk the page once: nothing should jump, disappear, or fail to complete, and no transition should hang.
8. Open and close the overlay twenty times, and navigate away and back five times: the Performance panel should go quiet when idle, and memory should return to baseline in the Memory panel.
9. Disconnect the network and load the page: no animation should depend on a request that never arrives.

## 7. Never

- Say "smooth" without a measurement.
- Animate a property you did not name in `transition-property`.
- Leave `will-change` on permanently.
- Run a decorative loop on a page that also scrolls a long list.
- Add an animation that delays the first meaningful paint.
- Keep an observer, listener or rAF loop alive after the component is gone.
