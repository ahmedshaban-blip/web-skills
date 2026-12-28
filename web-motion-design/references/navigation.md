# Navigation

Route changes, shared elements, tabs, carousels, steppers, theme changes and scroll restoration, for React Router, the Next.js App Router, and plain multi-page sites.

## Contents

- [1. Decision table](#1-decision-table)
- [2. Rules](#2-rules)
- [3. Code](#3-code)
- [4. Never](#4-never)
- [5. Scope](#5-scope)

## 1. Decision table

| Interaction | Web pattern | Calm | Medium | Bold |
|---|---|---|---|---|
| **Route change** | `document.startViewTransition` around the router update, or a CSS fade on the new page; feature-detected | 250 ms fade + 8px rise; exit 200 ms | 600 ms fade + 16px rise; exit 400 ms | 950 ms fade + 26px + scale 0.85→1; exit 500 ms; outgoing parallax 0.25 |
| **Cross-document transition** | `@view-transition { navigation: auto; }` for a real page load (MPA, Next.js hard navigation) | 250 ms fade | 600 ms fade + 16px rise | 950 ms fade + 26px rise |
| **Shared element** | One `view-transition-name` on both ends, or Framer Motion `layoutId` in React | Do not use | 380 ms fade through | 520 ms with parallax inside the transition |
| **Tab content** | Keyed wrapper + `@keyframes`, or a View Transition on the panel; direction follows the tab order | 140 ms fade | 220 ms fade + 8px slide in the direction of travel | 320 ms fade + 16px slide + 35 ms row stagger |
| **Carousel** | `scroll-snap-type` on the track, transform on the slides; no custom drag physics unless asked | 220 ms ease-out snap, no autoplay | 320 ms ease-out snap, autoplay off | 450 ms spring snap, autoplay allowed at 6 s and paused on hover, focus and reduced motion |
| **Page indicator** | Width or opacity transition on the active dot; `translate` for a sliding pill | 120 ms colour only | 180 ms width + colour | 240 ms with 1.03 overshoot on the pill |
| **Stepper** | Progress line `scaleX`, step content cross-fade | 140 ms | 220 ms | 320 ms with a 35 ms stagger |
| **Theme change** | View Transition on the root, or a 200 ms `background-color`/`color` transition | 120 ms colour only | 200 ms colour + no travel | 260 ms radial reveal from the toggle |
| **Scroll restoration** | Router's own restoration, or `history.scrollRestoration`; never animate the jump | Instant | Instant | Instant |
| **Back navigation** | The reverse of the forward transition, same duration as the mode's exit | 200 ms | 400 ms | 500 ms |

## 2. Rules

1. **The URL changes first, the motion follows.** Never delay a navigation, a focus change or a data fetch to finish an animation.
2. **Feature-detect View Transitions.** `if (!document.startViewTransition) { update(); return; }`. The fallback is the plain update, and the page must be complete without motion.
3. **One `view-transition-name` per page.** Duplicate names make the browser throw away the transition.
4. **Scope the transition.** Give the container a name and animate only that group when the page contains video, canvas or an iframe.
5. **Direction follows the router's history.** Forward and back must be distinguishable; read the navigation type from the router rather than guessing from the path.
6. **Tabs keep their scroll position.** Restore it on the way back; a tab that always returns to the top loses the user's place.
7. **Autoplay is opt-in.** A carousel that moves on its own stops on hover, on focus, when the tab is hidden, and under reduced motion.
8. **Scroll restoration is never animated.** A smooth jump to the top on navigation is a lost place, not a flourish.
9. **Focus follows the route.** After a client-side navigation, move focus to the new page's heading so keyboard and screen reader users land in the new content.
10. **Reduced motion.** Skip `startViewTransition` entirely, use a 1 ms fade, and keep the DOM update. See `references/motion.md` §7.

## 3. Code

### Route change with a View Transition (framework-agnostic)

```js
const reduce = () => matchMedia('(prefers-reduced-motion: reduce)').matches;

export function navigateWithTransition(update) {
  if (!document.startViewTransition || reduce()) {
    update();
    return null;
  }
  return document.startViewTransition(update);
}
```

### Cross-document transition

```css
@view-transition { navigation: auto; }

::view-transition-old(root) {
  animation: var(--motion-exit) var(--ease-in) both fade-out;
}
::view-transition-new(root) {
  animation: var(--motion-enter) var(--ease-out) both fade-in;
}
@keyframes fade-out { to { opacity: 0; } }
@keyframes fade-in { from { opacity: 0; } }

@media (prefers-reduced-motion: reduce) {
  ::view-transition-old(root), ::view-transition-new(root) { animation: none; }
}
```

### Shared element in React with Framer Motion

```jsx
'use client';
import { motion } from 'motion/react';

export function Card({ id, expanded }) {
  return (
    <motion.div
      layoutId={`card-${id}`}
      transition={{ duration: 0.38, ease: [0.33, 1, 0.68, 1] }}
    />
  );
}
```

### Tab content direction

```jsx
const dir = nextIndex > currentIndex ? 1 : -1;
<div key={currentIndex} className="tab-panel" style={{ '--from': `${dir * 8}px` }} />
```

```css
.tab-panel { animation: tab-in var(--motion-move) var(--ease-out) both; }
@keyframes tab-in {
  from { opacity: 0; transform: translateX(var(--from)); }
  to   { opacity: 1; transform: none; }
}
```

## 4. Never

- Animate a route change on a page that has not loaded its data, and then jump when it arrives.
- Use a View Transition to hide a slow navigation.
- Put a `transition` on the `<body>` background for a theme switch on a page with heavy content; use the View Transition or accept an instant switch.
- Autoplay a carousel on a documentation or dashboard page.
- Animate scroll restoration.
- Leave the focus on the old page after a client-side navigation.

## 5. Scope

Client-side routers (React Router, the Next.js App Router, Vue Router, SvelteKit) and plain multi-page sites. Native mobile transitions are not covered: the web has no system back gesture to match, so the browser's own navigation animation is the correct one to leave alone.
