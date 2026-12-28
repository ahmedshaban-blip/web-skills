# Accessibility

Reduced motion, focus, screen readers, vestibular safety, flashing, transparency and contrast, and the checks that are not optional.

## Contents

- [1. Decision table](#1-decision-table)
- [2. Rules](#2-rules)
- [3. Code](#3-code)
- [4. Never](#4-never)
- [5. Scope](#5-scope)

## 1. Decision table

| Interaction | Web pattern | Calm | Medium | Bold |
|---|---|---|---|---|
| **Reduced motion** | `@media (prefers-reduced-motion: reduce)` plus `matchMedia` in JS; durations to 1 ms, travel to 0 | Instant, fade only | Instant, fade only | Instant, fade only |
| **Screen reader focus** | Move focus to the new content after a route change; `aria-live` for state changes; decorative motion `aria-hidden` | 100 ms fade max, 0 travel | 100 ms fade max, 0 travel | 100 ms fade max, 0 travel |
| **Focus visible** | `:focus-visible` outline, 2px, offset 2px, never removed | Instant | 120 ms | 140 ms |
| **Vestibular safety** | Cap parallax at 48px, zoom at 4x, never both; no full-viewport motion | Parallax 0, zoom 2.5x | Parallax 48px, zoom 3x | Parallax 48px, zoom 4x |
| **Photosensitive flashing** | WCAG 2.3.1: at most 3 flashes per second, small area, low luminance delta | Max 3 Hz | Max 3 Hz | Max 3 Hz |
| **Reduced transparency** | `prefers-reduced-transparency` where supported; an opaque tint instead of a blur | Solid tint | Solid tint | Solid tint |
| **High contrast** | `prefers-contrast: more` and `forced-colors`: thicker borders, no subtle fades | 1.5px borders, shape cues | 1.5px borders, shape cues | 1.5px borders, shape cues |
| **Autoplay control** | Every autoplaying carousel or video has a visible pause, and stops on focus and on hover | Paused by default | Paused by default | Paused by default |
| **Zoom and reflow** | Usable at 200% zoom and at 320px width; no motion that assumes a fixed viewport | Reflow, no motion | Reflow, no motion | Reflow, no motion |

## 2. Rules

1. **The gate is one place.** The `prefers-reduced-motion` block in `references/motion.md` §7, plus a `matchMedia` check wherever JavaScript starts an animation.
2. **Read the setting, do not assume it.** `matchMedia('(prefers-reduced-motion: reduce)')` and its `change` event.
3. **A state change is never only motion.** Colour, text, an icon or `aria-live` must carry the same information.
4. **Announce state changes, not animations.** `aria-live="polite"` on a status region; never on a decorative loop.
5. **Focus follows the user's action.** After a dialog closes, focus returns to the trigger; after a route change, focus moves to the new heading.
6. **Focus order matches visual order** after any animated reorder or reveal.
7. **Never move a target under the pointer or the focus ring.** A control that shifts while focused is unusable with switch access or a keyboard.
8. **WCAG 2.3.1 for anything that flashes.** Verify the rate and the area; a full-screen white flash is never acceptable.
9. **Vestibular triggers are parallax, zoom, large-area motion and scroll-jacking.** Cap them, and remove them under reduced motion.
10. **Test with the setting on.** One pass with reduced motion enabled, one with `forced-colors: active`, one at 200% zoom, keyboard only.

## 3. Code

### The JavaScript side of the gate

```js
const motionQuery = matchMedia('(prefers-reduced-motion: reduce)');
export const prefersReducedMotion = () => motionQuery.matches;

// re-read when the user changes the OS setting
motionQuery.addEventListener('change', () => {
  document.documentElement.dataset.motion = motionQuery.matches ? 'off' : 'on';
});
```

### Announce a change without announcing the animation

```jsx
<div role="status" aria-live="polite" className="sr-only">{status}</div>
<div aria-hidden="true" className="spinner" />
```

### High contrast and forced colours

```css
@media (prefers-contrast: more) { .card { border-width: 1.5px; } }
@media (forced-colors: active) { .card { border: 1px solid CanvasText; } }
```

## 4. Never

- Remove a focus ring.
- Use motion as the only signal that something succeeded.
- Autoplay anything that cannot be paused.
- Animate a full-viewport scale or rotation.
- Flash more than three times a second.
- Ignore `prefers-reduced-motion` because "it is only a small animation".
- Assume a blur has enough contrast for text on top of it.

## 5. Scope

Every page in every stack this skill covers. WCAG 2.2 AA is the floor; the reduced-motion and flashing rules are the parts this skill is responsible for.
