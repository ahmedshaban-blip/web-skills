# Motion

Motion has three jobs: show where something came from, show what changed, and show that the page heard the user. Anything else is decoration, and decoration on a page someone uses all day is noise.

Durations below are for the **mode** the page was designed in. Take them from the project's motion tokens if it has them (see §6); otherwise define them once as CSS custom properties, never scattered through components.

- **Calm**: subtle and short. Motion is felt, not watched.
- **Medium**: the default product feel. Confident, quick, no showboating.
- **Bold**: expressive, with overshoot and stagger, still purposeful and still cheap.

## 1. Decision table

| Interaction | Web pattern | Calm | Medium | Bold |
|---|---|---|---|---|
| **Route / page change** | View Transitions (`startViewTransition` or `@view-transition`), fallback: a fade on the new content | 700 ms fade + 20px rise, ease-out; exit 375 ms ease-in | 950 ms fade + 26px rise; exit 500 ms ease-in | 1100 ms fade + 36px + scale 0.85→1, ease-out quint; exit 620 ms; outgoing page parallax 0.25 |
| **Tab / segmented content** | Keyed wrapper + `@keyframes` fade, or a View Transition on the panel | 140 ms fade, no travel | 220 ms fade + 8px slide in the direction of travel | 320 ms fade + 16px slide + 35 ms stagger of rows |
| **List item enter** | `@keyframes` on mount, `animation-delay: calc(var(--i) * var(--stagger))` | 220 ms fade + 8px rise, no stagger | 450 ms fade + 16px rise, 35 ms stagger, max 5 | 700 ms fade + 26px rise + scale 0.92, 55 ms stagger, max 6 |
| **List item remove** | WAAPI `animate()` or a CSS class with `transition`; FLIP for the reflow | 200 ms fade | 350 ms fade + 12px slide + height collapse | 480 ms fade + 24px slide + height collapse |
| **Modal / dialog** | native `<dialog>` with `@starting-style` + `transition-behavior: allow-discrete`, `::backdrop` fade | 700 ms in / 375 ms out, fade + scale 0.96 + 20px rise | 950 ms in / 500 ms out, fade + scale 0.92 + 26px rise; backdrop 320 ms | 1100 ms in / 620 ms out, fade + scale 0.85 + 36px rise, ease-out back; content stagger 65 ms |
| **Drawer / sheet** | Transform on the panel + backdrop opacity, `transition-behavior: allow-discrete` for the exit | 700 ms in / 375 ms out, 20px slide | 950 ms in / 500 ms out, slide 26px from its edge; backdrop 320 ms | 1100 ms spring-like in, exit 620 ms; backdrop 400 ms |
| **Popover / menu / tooltip** | Popover API or a portal, `transform-origin` at the trigger edge | 140 ms fade | 200 ms fade + scale 0.96→1 from the anchor | 260 ms fade + scale 0.94→1 + 4px shift, ease-out back on small elements only |
| **Expand / collapse** | `grid-template-rows: 0fr → 1fr`, or FLIP; `interpolate-size` only behind a feature check | 140 ms ease-in-out, content fades in the last 40% | 200 ms ease-in-out, content fade 80 ms after start | 260 ms ease-out quint, content fade + 4px rise after 60 ms |
| **Accordion / disclosure** | Same as expand, plus a chevron `rotate` | 140 ms | 200 ms | 260 ms |
| **Hover / press** | `transition` on transform and colour; `@media (hover: hover)` for hover only | 120 ms colour only, 2px lift | 160 ms scale 0.98 + colour, 3px lift, 3px nudge | 260 ms scale 0.95 + colour, 5px lift, 6px nudge |
| **Toggle, chip, tab, selected row** | `transition` on colour, transform and `box-shadow` | 120 ms colour only | 180 ms colour + thumb slide | 240 ms thumb slide with 1.03 overshoot on the thumb only |
| **Loading (indeterminate)** | `@keyframes` loop, or a static bar under reduced motion | Static bar, or a 1200 ms pulse between two neutral tints | 1400 ms shimmer sweep, or a spinner | 1100 ms shimmer + 40 ms staggered skeleton rows |
| **Skeleton → content** | Cross-fade the two layers, one `opacity` transition | 150 ms fade | 220 ms cross-fade | 300 ms fade + 8px rise, 40 ms stagger |
| **Success** | `@keyframes` on the check, `aria-live` announces the state | Colour change + 165 ms pop 1.0→1.03→1.0 | 220 ms pop 1.0→1.05→1.0, hold 2 s | 350 ms pop 1.0→1.1→1.0, one-shot confetti ≤ 800 ms |
| **Error** | `@keyframes` shake on `translate` | 150 ms colour flash only | 180 ms, 3 × 4px shake, ease-in-out | 260 ms, 3 × 8px shake, banner slides 12px |
| **Number or value change** | Keyed span cross-fade, or a rAF tween | 120 ms cross-fade | 180 ms fade + 12px slide | 240 ms fade + 12px slide, direction follows the sign |
| **Shared element** | `view-transition-name` on both ends | 390 ms, fade through | 520 ms, fade through | 650 ms, with parallax inside the transition |
| **3D flip / turn** | `rotateY` on the wrapper with `transform-style: preserve-3d`, `backface-visibility: hidden` on both faces and `perspective` on the parent | 700 ms, 4 degree turn | 950 ms, 6 degree turn | 1100 ms, 11 degree turn |
| **Scroll reveal** | IntersectionObserver adds a class; CSS does the transition | 240 ms fade + 20px rise, once, max 4 per view | 320 ms fade + 26px rise, once, max 5 per view | 550 ms fade + 36px rise, 65 ms stagger |
| **Scroll-linked (header)** | `animation-timeline: scroll()` behind a feature check, or an IntersectionObserver sentinel | Header sticks, no parallax | 200 ms lag, title fades out over 60px of scroll | Parallax factor 0.3, title fades + 4px rise |
| **Drag release / snap** | Pointer events + WAAPI spring approximation, or the project's library | Snap 200 ms ease-out; dismiss threshold 0.35 | Snap 260 ms ease-out; threshold 0.35 or velocity 0.5 px/ms | Snap 390 ms spring; threshold 0.30 or velocity 0.5 px/ms |

Caps that hold in every mode: one enter sequence finishes within 700 ms (calm) / 1000 ms (medium) / 1200 ms (bold). Nothing loops forever except an indeterminate loader, and it stops the moment content arrives.

## 2. Where each interaction lives

| Area | File | Interactions |
|---|---|---|
| Navigation | `references/navigation.md` | Route change, cross-document transition, shared element, tabs, carousel, stepper, theme change, scroll restoration |
| Overlays | `references/overlays.md` | Modal, drawer, sheet, popover, menu, tooltip, toast, coach marks, command palette |
| Scroll | `references/scroll.md` | Scroll reveal, scroll-linked header, parallax, FLIP reflow, infinite list, smooth anchor scrolling |
| Gestures | `references/gestures.md` | Pointer drag, swipe to dismiss, drag to reorder, slider, pinch, drag to confirm |
| Reveals | `references/reveals.md` | clip-path wipe, mask reveal, 3D flip, SVG path draw, circular reveal, text mask |
| Media | `references/media.md` | Image fade-in, blur-up, video controls, waveform, Lottie, Rive |
| Data display | `references/data-display.md` | Number change, chart draw-in, live ticker, skeleton, sync and offline |
| Brand reveal | `references/brand-reveal.md` | First paint, hero, logo draw, wordmark stagger, preloader |
| Desktop | `references/desktop.md` | Hover, focus ring, cursor, window resize, file drop |
| Feedback | `references/feedback.md` | Vibration, sound cues, what the platform refuses |
| Principles | `references/principles.md` | Anticipation, squash and stretch, follow-through, arcs, easing, timing, exaggeration, secondary action, staging |
| Technique | `references/technique.md` | Transition, keyframes, WAAPI, springs, FLIP, masks, transforms, path draw, canvas, scroll-driven, procedural backgrounds |
| Accessibility | `references/accessibility.md` | Reduced motion, vestibular safety, flashing, focus, screen readers, contrast |
| Systems | `references/systems.md` | Motion tokens, choreography table, browser norms, audit table, testing motion, Figma handoff |
| Method | `references/method.md` | Figma to code, motion spec, motion audit, judging whether the motion helped |

## 3. Picking motion for the page

Match motion to what the page is for, then apply the mode.

| Page job | Default mode | Allowed moments |
|---|---|---|
| Settings, forms, dense lists, data tables | Calm | Field focus tint, save confirmation, error flash. No entrance choreography. |
| Reading, article, documentation | Calm | Route transition, expanding rows, a table of contents that follows scroll. |
| Primary task page (create, edit, send) | Medium | Staggered entrance (max 5), success feedback, list insert and remove. |
| Dashboard, overview | Medium | Value change, one card entrance stagger, skeleton → content. |
| Marketing landing page | Medium, bold for one hero only | One hero moment, a scroll reveal per section, nothing that blocks reading. |
| Onboarding, empty state, first run | Bold | One hero moment: shared element, staged entrance, completion celebration. |
| Completion, achievement, publish | Bold | Celebration allowed, once, ≤ 800 ms, skippable by clicking. |

Rules:

- **One hero per page.** If two things compete for attention, neither reads.
- **Direction carries meaning.** Forward goes forward (right→left in LTR, mirrored in RTL). Back goes back. Never animate a forward action with a backward direction.
- **Distance follows hierarchy.** A popover (near) moves less than a page (far).
- **Never animate a change the user did not cause** without a reason (data arriving, a background sync), and then use the quietest option in the mode.

## 4. Easing vocabulary

CSS has no named curves beyond `ease`, `ease-in`, `ease-out`, `ease-in-out` and `linear`. Use these cubic-beziers and put them in tokens.

| Token | CSS | Use for |
|---|---|---|
| `--ease-out-cubic` | `cubic-bezier(0.33, 1, 0.68, 1)` | Entrances, anything arriving on screen |
| `--ease-in-cubic` | `cubic-bezier(0.32, 0, 0.67, 0)` | Exits, anything leaving |
| `--ease-in-out-cubic` | `cubic-bezier(0.65, 0, 0.35, 1)` | Moves, size changes, reordering |
| `--ease-out-quint` | `cubic-bezier(0.22, 1, 0.36, 1)` | Bold entrances, long travel |
| `--ease-out-back` | `cubic-bezier(0.34, 1.56, 0.64, 1)` | Small elements only: badges, checks, chips. Never on full-page content |
| `--ease-spring` | `linear(...)` sampled from a spring, or the library's spring | Gesture release and interruptible surfaces |
| `linear` | `linear` | Progress bars and spinners only |

Rules:

- Never use `ease-in-out` on an entrance: it starts slow and reads as lag.
- `ease-out-back` overshoot grows with travel. On a full-screen panel it looks broken.
- Do not mix a spring and a bezier inside one sequence.
- A CSS spring is an approximation: either sample one into `linear()` once and keep it as a token, or let the animation library own it. Do not hand-write a different spring in every component.

## 5. Stagger

One delay formula, driven by an index the markup already has. No timers.

```css
.list-item {
  animation: rise var(--motion-enter) var(--ease-out-cubic) both;
  animation-delay: calc(min(var(--i), 5) * var(--motion-stagger));
}
@keyframes rise {
  from { opacity: 0; transform: translateY(var(--motion-distance)); }
  to   { opacity: 1; transform: none; }
}
```

```jsx
{items.map((item, i) => (
  <li key={item.id} style={{ '--i': i }} className="list-item">{item.name}</li>
))}
```

Stagger only the first screenful. Items below the fold appear without animation, and long lists never animate at all (see `references/performance.md`).

## 6. Motion tokens

One place, three mode sets, so a page never hardcodes a duration. These are CSS custom properties, so they work in plain HTML, React and Next.js alike, and Tailwind can map them.

```css
:root {
  --motion-enter: 950ms;
  --motion-exit: 500ms;
  --motion-move: 320ms;
  --motion-distance: 26px;
  --motion-scale-from: 0.92;
  --motion-stagger: 55ms;
  --motion-max-staggered: 5;
  --motion-hero: 520ms;
  --motion-parallax: 0.15;
  --motion-reveal: 320ms;
  --motion-turn: 6deg;
  --motion-hover: 160ms;
  --motion-press: 160ms;
  --motion-press-scale: 0.98;
  --motion-nudge: 3px;
  --motion-lift: 3px;
  --motion-release: 260ms;
  --motion-pop: 220ms;
  --motion-pop-scale: 1.05;
  --ease-in: var(--ease-out-cubic);
  --ease-out: var(--ease-in-cubic);
  --ease-move: var(--ease-in-out-cubic);
}

:root[data-motion="calm"] {
  --motion-enter: 700ms; --motion-exit: 375ms; --motion-move: 240ms;
  --motion-distance: 20px; --motion-scale-from: 0.96;
  --motion-stagger: 40ms;  --motion-max-staggered: 5;
  --motion-hero: 390ms;    --motion-parallax: 0;
  --motion-reveal: 240ms;  --motion-turn: 4deg;
  --motion-hover: 120ms;   --motion-press: 120ms;  --motion-press-scale: 0.99;
  --motion-nudge: 2px;     --motion-lift: 2px;     --motion-release: 200ms;
  --motion-pop: 165ms;     --motion-pop-scale: 1.03;
  --ease-in: var(--ease-out-cubic); --ease-out: var(--ease-in-cubic);
}

:root[data-motion="bold"] {
  --motion-enter: 1100ms; --motion-exit: 620ms; --motion-move: 450ms;
  --motion-distance: 36px; --motion-scale-from: 0.85;
  --motion-stagger: 65ms;  --motion-max-staggered: 6;
  --motion-hero: 650ms;    --motion-parallax: 0.3;
  --motion-reveal: 550ms;  --motion-turn: 11deg;
  --motion-hover: 260ms;   --motion-press: 260ms;  --motion-press-scale: 0.95;
  --motion-nudge: 6px;     --motion-lift: 5px;     --motion-release: 390ms;
  --motion-pop: 350ms;     --motion-pop-scale: 1.1;
  --ease-in: var(--ease-out-quint); --ease-out: var(--ease-in-cubic);
}
```

Switching modes is then `document.documentElement.dataset.motion = 'bold'`, and no component changes. In React, set it on `<html>` from the settings context; in Next.js, set the default in the root layout and let the client toggle it.

Tailwind: map the same names in the theme (`transitionDuration: { enter: 'var(--motion-enter)' }`, or `@theme` in Tailwind v4), and use `motion-safe:` / `motion-reduce:` variants rather than writing a second class set.

If the project already has a duration system (a Tailwind config, a tokens file, a library's transition config), use it and add only the missing names. Adding a parallel token file is a change worth naming in the report.

## 7. Reduced motion

Every animation is gated. This is not optional and not a nice-to-have.

```css
@media (prefers-reduced-motion: reduce) {
  :root {
    --motion-enter: 1ms; --motion-exit: 1ms; --motion-move: 1ms;
    --motion-distance: 0px; --motion-scale-from: 1;
    --motion-stagger: 0ms; --motion-parallax: 0;
  }
  *, *::before, *::after {
    animation-duration: 1ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 1ms !important;
    scroll-behavior: auto !important;
  }
}
```

- Use `1ms`, not `0s`: a zero duration skips `transitionend` and `animationend`, and any code waiting on those events never runs.
- Keep the state change, drop the travel, the scale, the stagger and the loop. Fade or switch instantly instead.
- In JavaScript, read the same setting rather than assuming: `matchMedia('(prefers-reduced-motion: reduce)').matches`, and listen for its `change` event so a page open when the user flips the OS setting follows it.
- Framer Motion: `useReducedMotion()` and swap the variant. GSAP: `gsap.matchMedia()` with a `reduce` branch.
- The View Transitions API does not honour the setting by itself: skip `startViewTransition` when reduced motion is on, and update the DOM directly.
- Smooth scrolling (`scroll-behavior: smooth`, `scrollIntoView({ behavior: 'smooth' })`, `scrollTo({ behavior: 'smooth' })`) is motion: gate it the same way.
- Autoplaying video and looping decorative animation stop under reduced motion.
- Every reference file states its own reduced-motion behaviour, and the gate stays this one.

## 8. Never

- Animate `width`, `height`, `top`, `left`, `right`, `bottom`, `margin`, `padding`, `gap`, `font-size` or `grid-template-*` on a large subtree. Use `transform` and `opacity`; use FLIP when the layout really has to change.
- Animate an element's `opacity` from `0` if it is the largest contentful paint. The page is only counted as painted when it becomes visible.
- Set `transition: all`. It animates properties you did not choose, including layout.
- Put a `transition` on `display`, `height: auto` or `content-visibility` and expect it to work without `transition-behavior: allow-discrete` and `@starting-style`.
- Drive per-frame values from a scroll or pointer listener without `requestAnimationFrame`, or without a passive listener.
- Use `will-change` on more than the two or three elements that actually animate, and leave it on after the animation ends.
- Create a JS animation per list row on a list of hundreds; virtualise instead.
- Use `setTimeout` to sequence stages that a `transition-delay` or a `@keyframes` timeline can express.
- Loop a decorative animation behind content, especially one that forces a repaint of a large area.
- Ship a flashing animation above 3 flashes per second or a full-screen white flash.
- Hardcode a duration in a component when a motion token already owns it.
