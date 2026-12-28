# Gestures

Pointer drag, swipe to dismiss, drag to reorder, sliders, pinch and drag to confirm, with velocity carried into the release.

## Contents

- [1. Decision table](#1-decision-table)
- [2. Rules](#2-rules)
- [3. Code](#3-code)
- [4. Never](#4-never)
- [5. Scope](#5-scope)

## 1. Decision table

| Interaction | Web pattern | Calm | Medium | Bold |
|---|---|---|---|---|
| **Pointer drag** | `pointerdown` + `setPointerCapture`, `translate` with zero duration while dragging | 1:1 tracking, release snaps in 180 ms | 1:1 tracking, release snaps in 220 ms | 1:1 tracking, release springs in 300 ms |
| **Swipe to dismiss** | `pointermove` on the row or panel, threshold on distance or velocity | Threshold 35% or 0.5 px/ms; snap 180 ms | Threshold 35% or 0.5 px/ms; snap 220 ms | Threshold 30% or 0.5 px/ms; snap 300 ms |
| **Drag to reorder** | Pointer drag on a handle, placeholder stays in flow, FLIP the rest | No lift, 200 ms settle | Lift scale 1.02 + shadow, 320 ms settle | Lift scale 1.04, 450 ms spring settle |
| **Slider drag** | `<input type="range">` styled, or a custom track with pointer events | Thumb 1:1, no scale | Thumb 1:1, scale 1.06 while held | Thumb 1:1, scale 1.1 + value bubble |
| **Pinch zoom** | `touch-action: pinch-zoom` left to the browser; a custom pinch only inside a canvas or image viewer | Max 2.5x | Max 3x | Max 4x, with a rubber-band at the limits |
| **Drag to confirm** | Track drag distance on a handle, threshold 80% of the track | Threshold 85%, snap back 180 ms | Threshold 80%, snap back 220 ms | Threshold 75%, 320 ms spring, haptic where available |
| **Press and hold** | `pointerdown` + 400 ms timer, cancel on move or `pointercancel` | 400 ms, ring fills | 400 ms, ring fills + scale 0.98 | 400 ms, ring fills + 2px lift |
| **Long press menu** | Same timer, then a context menu anchored at the pointer | 500 ms, instant menu | 500 ms, 200 ms menu | 500 ms, 260 ms menu with scale-in |

## 2. Rules

1. **Track 1:1 with zero duration.** Any easing during a drag reads as lag; the easing belongs to the release.
2. **Capture the pointer.** `el.setPointerCapture(e.pointerId)` keeps the drag alive when the pointer leaves the element, and `pointerup`/`pointercancel` end it.
3. **Carry the velocity.** Compute it from the last few `pointermove` samples (position over time), and pass it to the release animation so the motion continues instead of restarting.
4. **Handle `pointercancel`.** A system gesture, a scroll or a browser back-swipe interrupts the drag; snap back cleanly.
5. **`touch-action` decides who owns the gesture.** `touch-action: none` on a drag handle, `pan-y` where the page should still scroll.
6. **Never fight the browser's own gestures** on the page edges: an edge swipe is a back navigation on mobile browsers and iOS.
7. **Keyboard parity.** Anything draggable has a keyboard path: arrow keys to move a reordered row, arrows on a slider, Enter to confirm. A drag-only control is inaccessible.
8. **A drag is not a click.** Cancel the click that follows a drag with a movement threshold (about 4px) so a drag never opens the item.
9. **Reduced motion.** Drags still track the pointer; the release becomes an instant snap, and the lift, scale and bubble are dropped. See `references/motion.md` §7.

## 3. Code

### Drag with velocity into the release

```js
export function draggable(el, { onRelease }) {
  let startX = 0, lastX = 0, lastT = 0, velocity = 0, dragging = false;

  const down = (e) => {
    dragging = true;
    startX = lastX = e.clientX;
    lastT = e.timeStamp;
    el.setPointerCapture(e.pointerId);
    el.style.transition = 'none';
  };

  const move = (e) => {
    if (!dragging) return;
    const dt = e.timeStamp - lastT;
    if (dt > 0) velocity = (e.clientX - lastX) / dt;
    lastX = e.clientX;
    lastT = e.timeStamp;
    el.style.transform = `translateX(${e.clientX - startX}px)`;
  };

  const up = () => {
    if (!dragging) return;
    dragging = false;
    onRelease({ dx: lastX - startX, velocity });
  };

  el.addEventListener('pointerdown', down);
  el.addEventListener('pointermove', move);
  el.addEventListener('pointerup', up);
  el.addEventListener('pointercancel', up);
  return () => {
    el.removeEventListener('pointerdown', down);
    el.removeEventListener('pointermove', move);
    el.removeEventListener('pointerup', up);
    el.removeEventListener('pointercancel', up);
  };
}
```

### Slider without a library

```css
.slider { appearance: none; inline-size: 100%; block-size: 24px; background: transparent; }
.slider::-webkit-slider-thumb { appearance: none; inline-size: 20px; block-size: 20px; border-radius: 999px; background: var(--accent); transition: transform 180ms var(--ease-out); }
.slider:active::-webkit-slider-thumb { transform: scale(1.06); }
@media (prefers-reduced-motion: reduce) { .slider::-webkit-slider-thumb { transition: none; } }
```

## 4. Never

- Ease the element while the pointer is down.
- Use `mousemove` alone: it misses touch and pen, and it breaks with a stylus.
- Animate the release from zero velocity when you measured one.
- Ship a reorderable list that only works with a mouse.
- Put `touch-action: none` on a whole page to make one widget draggable.
- Let a drag end in a click that opens the item.

## 5. Scope

Pointer-driven interactions in any web stack. Native scroll, pinch-zoom of the page and the browser's back gesture stay the browser's.
