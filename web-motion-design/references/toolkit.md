# Toolkit

The web has six honest ways to animate something, and they are not interchangeable. Pick the lowest rung that does the job, and say why in one line.

## 1. The ladder

| Rung | Tool | Use it when | Do not use it when |
|---|---|---|---|
| 1 | **CSS transition** | One property changes because state changed: hover, focus, open, selected, colour, opacity, transform | You need a sequence, a stagger, a pause, or an exit that happens after the element is removed |
| 2 | **CSS `@keyframes`** | A one-shot entrance, a loop, or a fixed sequence with several steps | The values are computed at runtime, or you need to pause, reverse or cancel mid-flight |
| 3 | **View Transitions API** | A route or page change, or a shared element between two states the browser can snapshot | The two states are not both snapshot-able, or the browser has no support and the fallback would be worse |
| 4 | **Web Animations API** | JavaScript must start, pause, reverse, finish or cancel the animation, or read its current time | A CSS transition already covers it; you would be re-implementing the cascade |
| 5 | **Framer Motion (`motion`)** | The project is React and the motion is interactive: exit animations, layout animation, drag, gesture-driven springs | The motion is a hover colour, or the page must stay a server component with no client bundle added |
| 6 | **GSAP** | The project already uses it, or the job is a real timeline: many elements, precise sequencing, SVG, scroll-linked scrubbing | You would be adding it for one fade; CSS and WAAPI already do that |

Rules that hold across the ladder:

- **One tool per job.** Do not drive the same element's transform from CSS and from JavaScript at the same time: the last writer wins and the result flickers.
- **Do not add a dependency for one animation.** If the project has no animation library, CSS and WAAPI cover almost everything in this skill. Adding one is a decision, named in the report with its bundle cost.
- **If the project already has a library, use it** rather than introducing a second one, even if CSS would be shorter.
- **The mode numbers do not change per tool.** A 600 ms enter is 600 ms whether it is a transition, a keyframe or a spring with that settling time.

## 2. CSS transitions

```css
.card {
  transition:
    transform var(--motion-move) var(--ease-move),
    box-shadow var(--motion-move) var(--ease-move),
    opacity var(--motion-move) var(--ease-move);
}
.card[data-raised="true"] { transform: translateY(-2px); }
```

- Name the properties. `transition: all` animates layout properties you never chose.
- Transitions cannot run on an element that is being removed from the DOM. Exit motion needs a class held for the duration, WAAPI, or the library's exit handling.
- A transition on `display: none` does nothing; that is what `@starting-style` and `transition-behavior: allow-discrete` are for (see `references/overlays.md`).
- `transition-property` also accepts custom properties registered with `@property`, which is how you animate a gradient stop or a number in CSS.

## 3. CSS keyframes

```css
@keyframes rise {
  from { opacity: 0; transform: translateY(var(--motion-distance)); }
  to   { opacity: 1; transform: none; }
}
.enter { animation: rise var(--motion-enter) var(--ease-out-cubic) both; }
```

- `animation-fill-mode: both` keeps the first frame before the delay and the last frame after the end. Without it, a delayed entrance flashes at full opacity first.
- Values inside keyframes cannot read the element's current computed style; if the start value is dynamic, set it as a CSS variable on the element.
- A keyframe animation that must be interrupted is the wrong tool: use WAAPI or a library so you can cancel it cleanly.

## 4. View Transitions API

Same document:

```js
function update(render) {
  if (!document.startViewTransition || prefersReducedMotion()) { render(); return; }
  document.startViewTransition(render);
}
```

Cross document (multi-page, and Next.js/React Router navigations that do a real navigation):

```css
@view-transition { navigation: auto; }
::view-transition-old(root) { animation: var(--motion-exit) var(--ease-in) both fade-out; }
::view-transition-new(root) { animation: var(--motion-enter) var(--ease-out) both fade-in; }
```

Shared element: give the same `view-transition-name` to the element on both sides, and only one element per name per page.

```css
.thumb[data-id="42"] { view-transition-name: card-42; }
```

Honest limits:

- **Feature-detect, always.** `document.startViewTransition` and `@view-transition` are not in every browser a project has to support. The fallback is the DOM update with no animation, which must be a complete, usable page.
- The snapshot is a picture: during the transition the real element is not interactive, and elements with `position: fixed` inside a transitioning subtree behave differently.
- It captures the whole page by default, so a page with a video, a canvas or a cross-origin iframe can produce a visible flash. Scope the transition to a named group when that happens.
- It does not honour `prefers-reduced-motion` by itself. Skip `startViewTransition` when the setting is on.
- Framework support changes; check the router's current docs rather than assuming. React Router exposes `viewTransition` on navigation; the Next.js App Router needs an explicit wrapper or a `template.tsx` with CSS instead.
- The default duration is browser-defined. Set yours from the mode tokens.

## 5. Web Animations API

```js
const anim = el.animate(
  [
    { opacity: 0, transform: `translateY(${dist}px)` },
    { opacity: 1, transform: 'none' },
  ],
  { duration: enter, easing: 'cubic-bezier(0.33, 1, 0.68, 1)', fill: 'both' },
);
await anim.finished;
anim.cancel();
```

- Every element's `.animate()` returns an `Animation` with `play()`, `pause()`, `reverse()`, `finish()`, `cancel()` and `.finished`. This is the tool for "pause mid-flight", "follow the pointer", "cancel when the user changes their mind".
- Easing can be a cubic-bezier, `steps()`, or a `linear()` spring sample.
- `commitStyles()` writes the end value into the element's inline style so the animation can be cancelled without a jump; then `cancel()` to release it.
- Animations created this way keep running if the element is removed unless you cancel them: cancel on cleanup.
- It respects `animation-duration` overrides only through the CSS cascade, so the reduced-motion block in `references/motion.md` §7 does not reach it. Read `matchMedia` in the code that starts it.

## 6. Framer Motion

```jsx
'use client';
import { motion, AnimatePresence, useReducedMotion } from 'motion/react';

export function Panel({ open, children }) {
  const reduce = useReducedMotion();
  return (
    <AnimatePresence>
      {open && (
        <motion.div
          initial={{ opacity: 0, y: reduce ? 0 : 16 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: reduce ? 0 : 16 }}
          transition={{ duration: reduce ? 0.1 : 0.6, ease: [0.33, 1, 0.68, 1] }}
        >
          {children}
        </motion.div>
      )}
    </AnimatePresence>
  );
}
```

- The package was renamed: newer versions publish as `motion` with `motion/react`; older projects still have `framer-motion` and import from `framer-motion`. Read `package.json` and match what is installed. Do not migrate the import unasked.
- Exit animations need `AnimatePresence`; without it the element unmounts instantly and there is nothing to animate.
- `layout` and `layoutId` give you FLIP and shared-element transitions without measuring anything. Use them instead of hand-written transforms when the layout really changes.
- Springs: `{ type: 'spring', stiffness: 240, damping: 26 }` for medium. Duration-based springs need `duration` plus `bounce`, not both styles mixed.
- A motion component is a client component. In the App Router put `'use client'` at the smallest boundary that needs it, so the rest of the page stays server-rendered.
- `MotionConfig reducedMotion="user"` makes the whole tree follow the OS setting; `useReducedMotion()` is for swapping variants yourself.

## 7. GSAP

```js
import gsap from 'gsap';

const mm = gsap.matchMedia();
mm.add('(prefers-reduced-motion: no-preference)', () => {
  const tl = gsap.timeline({ defaults: { ease: 'power3.out' } });
  tl.from('.hero-title', { y: 16, opacity: 0, duration: 0.6 })
    .from('.hero-cta', { y: 8, opacity: 0, duration: 0.4 }, '-=0.3');
  return () => tl.kill();
});
```

- Use it when the project already has it, or when the job is a real timeline: scrubbed scroll sequences, SVG path work, precise multi-element choreography.
- Always clean up: `tl.kill()` in a React effect's cleanup, `mm.revert()` for match media.
- `ScrollTrigger` is a plugin; check that the version the project installs includes the plugins you use, and check the current licence terms for those plugins before adding one. If the project does not have it, a scroll-linked reveal with IntersectionObserver is usually enough.
- Do not mix GSAP and CSS transitions on the same property. GSAP writes inline styles; a CSS transition on the same element will fight it.

## 8. Reduced motion per tool

| Tool | How it follows the setting |
|---|---|
| CSS transition / keyframes | The global block in `references/motion.md` §7 sets the durations to 1 ms |
| View Transitions | Your own `matchMedia` check before `startViewTransition`; the API does not read it |
| WAAPI | Read `matchMedia('(prefers-reduced-motion: reduce)').matches` where you call `.animate()` |
| Framer Motion | `MotionConfig reducedMotion="user"`, or `useReducedMotion()` to swap the variant |
| GSAP | `gsap.matchMedia()` with a `(prefers-reduced-motion: reduce)` branch that sets the end state |

## 9. Never

- Ship two animation systems in one component.
- Add an animation library without saying so, with its size, in the report.
- Use `requestAnimationFrame` for something a CSS transition does.
- Use `setTimeout` to sequence stages a `transition-delay`, a timeline or a keyframe can express.
- Assume the View Transitions API is available. Feature-detect it and make the fallback a complete page.
- Animate from JavaScript a property the CSS transition already owns.
