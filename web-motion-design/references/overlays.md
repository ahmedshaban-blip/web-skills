# Overlays

Modals, drawers, sheets, popovers, menus, tooltips, toasts, command palettes and coach marks, built on `<dialog>`, the Popover API and portals.

## Contents

- [1. Decision table](#1-decision-table)
- [2. Rules](#2-rules)
- [3. Code](#3-code)
- [4. Never](#4-never)
- [5. Scope](#5-scope)

## 1. Decision table

| Interaction | Web pattern | Calm | Medium | Bold |
|---|---|---|---|---|
| **Modal dialog** | `<dialog>` + `showModal()`, `@starting-style` and `transition-behavior: allow-discrete`, `::backdrop` fade | 250 ms in / 200 ms out, fade + scale 0.96 + 8px rise | 600 ms in / 400 ms out, fade + scale 0.92 + 16px rise; backdrop 320 ms | 950 ms in / 500 ms out, fade + scale 0.85 + 26px rise, ease-out back; content stagger 55 ms |
| **Backdrop** | `::backdrop` background-colour transition, `allow-discrete` for the exit | 200 ms to 40% scrim | 320 ms to 48% scrim | 400 ms to 56% scrim |
| **Drawer** | Fixed panel, `translate` on the inline axis, backdrop fade | 260 ms in / 200 ms out, 8px slide | 600 ms in / 400 ms out, 24px slide from its edge | 950 ms in with a spring-like curve, exit 500 ms |
| **Sheet** | Bottom sheet: fixed panel, `translateY`, drag handle; `dvh` units, never `100vh` | 260 ms in / 200 ms out | 600 ms in / 400 ms out, 24px from the bottom | 950 ms spring-like in, exit 500 ms |
| **Popover** | Popover API or a portal, `transform-origin` at the trigger, `position-anchor` where supported | 140 ms fade | 200 ms fade + scale 0.96→1 | 260 ms fade + scale 0.94→1 + 4px shift |
| **Menu** | Same as popover, items at `animation-delay: calc(var(--i) * 35ms)` in bold only | 140 ms fade | 200 ms fade + scale 0.96→1 | 260 ms fade + scale 0.94→1, 35 ms item stagger, max 5 |
| **Tooltip** | `role="tooltip"` + `aria-describedby`, shown on hover and on focus, 500 ms open delay | 140 ms fade | 180 ms fade | 220 ms fade + 2px rise |
| **Toast** | `role="status"` region, one at a time, slide + fade, dismiss on click and on Escape | 250 ms in, 4000 ms hold, 200 ms out | 600 ms in, 4000 ms hold, 400 ms out | 950 ms in, 4000 ms hold, 500 ms out |
| **Command palette** | `<dialog>` with a search input, list fades and filters in place | 140 ms fade | 200 ms fade + 8px rise, results appear with no stagger | 260 ms fade + 16px rise, 20 ms result stagger, max 6 |
| **Coach marks** | Absolutely positioned spotlight with `box-shadow: 0 0 0 9999px` scrim, target measured with `getBoundingClientRect` | 375 ms reveal | 900 ms reveal | 1400 ms reveal |
| **Sheet drag to dismiss** | Pointer events on the handle, `translateY` follows the finger, release snaps or closes | Snap 180 ms; threshold 35% of height | Snap 220 ms; threshold 35% or 0.5 px/ms | Snap 300 ms spring; threshold 30% or 0.5 px/ms |

## 2. Rules

1. **Use the platform element.** `<dialog>` gives focus trapping, Escape, the backdrop and inertness for free. A `<div>` modal re-implements all of it, usually wrong.
2. **Exit animation needs the element to stay in the DOM.** With `<dialog>`, use `allow-discrete` and `@starting-style` so `display` and `overlay` can transition; with a portal, hold the unmount for the exit duration.
3. **Focus in, focus out.** Move focus to the dialog's first meaningful element or the dialog itself on open, and return it to the trigger on close. `autofocus` is the simplest correct answer.
4. **Escape and outside click close, and both are announced.** A dialog that only closes with a mouse is a trap.
5. **One toast at a time.** Replace the visible one rather than stacking; a stack of five is five interruptions.
6. **Toasts are `aria-live="polite"`** (or `role="status"`), and never the only place a critical error is reported.
7. **Popovers grow from their trigger.** `transform-origin` matches the anchor edge, and flip the side when there is no room: `position-anchor` and `position-try` where supported, a measurement fallback where not.
8. **Sheets use `dvh`, not `vh`.** On a mobile browser, `100vh` is taller than the visible area and the sheet's bottom sits under the toolbar.
9. **The backdrop is not a colour change on the page.** Animate `::backdrop` so the content behind does not re-render.
10. **Reduced motion.** Replace slides, scales and spotlight reveals with a 100 ms fade; keep the open and close, drop the travel. See `references/motion.md` §7.

## 3. Code

### A modal that animates in and out

```css
dialog {
  opacity: 0;
  transform: translateY(8px) scale(0.96);
  transition:
    opacity var(--motion-enter) var(--ease-out),
    transform var(--motion-enter) var(--ease-out),
    overlay var(--motion-enter) allow-discrete,
    display var(--motion-enter) allow-discrete;
}
dialog[open] { opacity: 1; transform: none; }

@starting-style {
  dialog[open] { opacity: 0; transform: translateY(8px) scale(0.96); }
}

dialog::backdrop { background: rgb(0 0 0 / 0); transition: background 320ms var(--ease-out), overlay 320ms allow-discrete, display 320ms allow-discrete; }
dialog[open]::backdrop { background: rgb(0 0 0 / 0.48); }
@starting-style { dialog[open]::backdrop { background: rgb(0 0 0 / 0); } }
```

### Toast

```jsx
export function Toast({ message, onDone }) {
  return (
    <div role="status" className="toast" onAnimationEnd={onDone}>
      {message}
    </div>
  );
}
```

```css
.toast {
  position: fixed;
  inset-block-end: 1rem;
  inset-inline: 0;
  margin-inline: auto;
  width: max-content;
  animation: toast-in var(--motion-enter) var(--ease-out) both;
}
@keyframes toast-in {
  from { opacity: 0; transform: translateY(8px); }
  to   { opacity: 1; transform: none; }
}
```

### Menu items with a stagger

```css
.menu-item {
  animation: menu-in var(--motion-move) var(--ease-out) both;
  animation-delay: calc(min(var(--i), 5) * var(--motion-stagger));
}
```

## 4. Never

- Build a modal from a `<div>` when `<dialog>` exists.
- Animate a dialog's `height` or its content's `max-height` to fake a resize.
- Trap focus by hand with a `keydown` loop.
- Stack toasts, or leave one on screen forever.
- Show a tooltip only on hover: it must appear on keyboard focus too.
- Animate `display` without `transition-behavior: allow-discrete` and `@starting-style`, and expect anything to happen.
- Put a heavy filter or backdrop blur behind a sheet that also scrolls.

## 5. Scope

Dialogs, drawers, sheets, popovers, menus, tooltips, toasts, palettes and coach marks in any web stack. Native OS surfaces (the share sheet, the file picker, browser chrome) cannot be animated and are not faked here.
