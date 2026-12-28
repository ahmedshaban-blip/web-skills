# Desktop and pointer

Hover, focus rings, cursors, window resize, keyboard hints and file drops, for the pointer-and-keyboard web.

## Contents

- [1. Decision table](#1-decision-table)
- [2. Rules](#2-rules)
- [3. Code](#3-code)
- [4. Never](#4-never)
- [5. Scope](#5-scope)

## 1. Decision table

| Interaction | Web pattern | Calm | Medium | Bold |
|---|---|---|---|---|
| **Hover** | `@media (hover: hover) and (pointer: fine)` + a `transition` on colour and transform | 80 ms colour only | 120 ms scale 0.99 + colour | 160 ms scale 0.98 + colour |
| **Focus ring** | `:focus-visible` with `outline` and `outline-offset`, never `outline: none` alone | Instant, 2px ring | 120 ms ring fade-in | 140 ms ring + 1px lift |
| **Cursor** | `cursor: pointer` on clickable, `grab`/`grabbing` on drag handles, `not-allowed` when disabled | Instant | Instant | Instant |
| **Window resize** | `ResizeObserver` on the container, CSS for the reflow | Instant reflow | Instant reflow, 200 ms settle of the contents | Instant reflow, 320 ms settle |
| **File drop** | `dragover` + `drop`, a dropzone that grows on drag enter | 120 ms border tint | 180 ms tint + 8px grow | 240 ms tint + 16px grow |
| **Keyboard shortcut hint** | A `kbd` chip revealed on focus and on hold of a modifier | Instant | 140 ms fade | 200 ms fade + 2px rise |
| **Sticky toolbar** | `position: sticky` with a border that fades in | 120 ms | 180 ms | 240 ms |
| **Custom scrollbar** | `scrollbar-width`/`scrollbar-color`, or `::-webkit-scrollbar` styling | Static | Static | Static |

## 2. Rules

1. **Hover is never the only way to see something.** Anything revealed on hover must also appear on focus and on touch.
2. **Gate hover styles** with `@media (hover: hover)`, or a touch device keeps the hover state after a tap.
3. **`:focus-visible` keeps the ring for keyboard users and drops it for a mouse click.** Do not remove the ring; restyle it.
4. **The ring is an `outline`, not a `box-shadow`.** An outline is not clipped by `overflow: hidden` and does not affect layout.
5. **Never animate the ring's travel.** A ring that slides between elements is a distraction; it appears at the new element.
6. **Resize is a layout change, not an animation.** Reflow instantly; animate only the contents settling afterwards.
7. **Hit areas are 44x44 px.** A 24px icon with a 10px hit area is a support ticket.
8. **A drag-and-drop zone accepts a click too.** The file input behind it is the accessible path.
9. **Reduced motion.** Hover scale, dropzone growth and settle animations are dropped; colour changes stay. See `references/motion.md` §7.

## 3. Code

### Hover that only exists on a real pointer

```css
@media (hover: hover) and (pointer: fine) {
  .card { transition: transform var(--motion-move) var(--ease-move), border-color var(--motion-move) var(--ease-move); }
  .card:hover { transform: translateY(-2px); border-color: var(--border-strong); }
}
.card:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
```

### Dropzone

```jsx
function Dropzone({ onFiles }) {
  const [over, setOver] = useState(false);
  return (
    <label
      data-over={over}
      onDragOver={(e) => { e.preventDefault(); setOver(true); }}
      onDragLeave={() => setOver(false)}
      onDrop={(e) => { e.preventDefault(); setOver(false); onFiles([...e.dataTransfer.files]); }}
    >
      <input type="file" hidden onChange={(e) => onFiles([...e.target.files])} />
      Drop files or click to choose
    </label>
  );
}
```

## 4. Never

- `outline: none` without a replacement.
- Hover effects with no focus equivalent.
- Animate a window resize.
- Style `::-webkit-scrollbar` and forget `scrollbar-width` for the other engines.
- Make a dropzone that ignores `dragover`'s `preventDefault()`: the browser navigates to the file instead.
- Animate a focus ring from element to element.

## 5. Scope

Pointer and keyboard interaction on desktop and laptop browsers. Mobile touch behaviour is covered in `references/gestures.md`.
