# Data display

Numbers that change, charts that draw in, live tickers, skeletons and the states that tell the user the data is stale.

## Contents

- [1. Decision table](#1-decision-table)
- [2. Rules](#2-rules)
- [3. Code](#3-code)
- [4. Never](#4-never)
- [5. Scope](#5-scope)

## 1. Decision table

| Interaction | Web pattern | Calm | Medium | Bold |
|---|---|---|---|---|
| **Number change** | Keyed span cross-fade, or a rAF tween with `tabular-nums` | 120 ms cross-fade | 180 ms fade + 12px slide | 240 ms fade + 12px slide, direction follows the sign |
| **Chart draw-in** | SVG `stroke-dashoffset` for lines, `scaleY` from the baseline for bars | 0 duration, chart is just there | 450 ms ease-out, bars 35 ms apart | 700 ms ease-out, bars 55 ms apart, capped at 12 |
| **Live ticker** | A new row slides in at the top, old rows shift by transform | 150 ms fade | 220 ms fade + 8px slide | 300 ms fade + 12px slide |
| **Skeleton** | Two layers, cross-faded; the skeleton has the final height | Static block, no shimmer | 1400 ms shimmer sweep | 1100 ms shimmer + 40 ms staggered rows |
| **Progress bar** | `transform: scaleX()` on an inner bar, `transform-origin: 0 50%` | Direct mapping, no easing | 200 ms ease-out to each new value | 320 ms ease-out with a moving highlight |
| **Indeterminate progress** | A looping bar or a spinner | Static bar | 1400 ms loop | 1100 ms loop |
| **Countdown** | Per-digit flip or a cross-fade on change | 120 ms | 180 ms | 240 ms with a 1.02 pop |
| **Table row update** | A background flash that fades out over 600 ms | Colour only | Colour + 4px slide | Colour + 8px slide + a 1px accent bar |
| **Sync indicator** | A small spinner while saving, a check on success | Colour change only | 220 ms check fade | 320 ms check pop |
| **Offline indicator** | A banner that slides in, `role="status"` | Instant show | 220 ms slide | 300 ms slide |

## 2. Rules

1. **Numbers use `font-variant-numeric: tabular-nums`.** Proportional digits change width as they animate and the layout jumps.
2. **A number that changes has to be readable while it changes.** Cross-fade the old and new value; do not tween through every intermediate integer on a value the user is reading.
3. **A chart's entrance is one shot.** On a dashboard that refreshes every 30 seconds, only the changed series animates.
4. **Cap the stagger at the number of bars a person can count.** Twelve bars is plenty; a 60-bar chart draws in as a single sweep.
5. **The skeleton must match the final layout.** Same height, same gaps, or the swap is a shift.
6. **The skeleton is `aria-hidden` and the container is `aria-busy`.** A screen reader should not read the placeholder.
7. **Progress is `role="progressbar"` with a value.** A bar with no accessible value is decoration.
8. **Stale data says so.** A sync or offline state is part of the design, not a console warning.
9. **Reduced motion.** Numbers switch instantly, charts appear complete, the shimmer becomes a static block. See `references/motion.md` §7.

## 3. Code

### Number that slides in the direction of the change

```jsx
<span key={value} className="value" data-dir={value >= prev ? 'up' : 'down'}>
  {format(value)}
</span>
```

```css
.value { display: inline-block; animation: value-in 180ms var(--ease-out) both; font-variant-numeric: tabular-nums; }
.value[data-dir="up"]   { --from: 12px; }
.value[data-dir="down"] { --from: -12px; }
@keyframes value-in {
  from { opacity: 0; transform: translateY(var(--from)); }
  to   { opacity: 1; transform: none; }
}
```

### Bars that grow from the baseline

```css
.bar { transform-origin: bottom; animation: bar-in var(--motion-move) var(--ease-out) both; animation-delay: calc(min(var(--i), 12) * var(--motion-stagger)); }
@keyframes bar-in { from { transform: scaleY(0); } to { transform: scaleY(1); } }
@media (prefers-reduced-motion: reduce) { .bar { animation: none; } }
```

### Skeleton swap

```css
.skeleton { background: linear-gradient(90deg, var(--surface), var(--surface-raised), var(--surface)); background-size: 200% 100%; animation: shimmer 1400ms linear infinite; }
@keyframes shimmer { to { background-position: -200% 0; } }
@media (prefers-reduced-motion: reduce) { .skeleton { animation: none; } }
```

## 4. Never

- Tween a currency value through intermediate numbers in a table the user is scanning.
- Animate a chart on every poll.
- Draw in a 200-bar chart.
- Swap a skeleton for content of a different height.
- Animate a table row's background with `background-color` on a `<tr>` inside a large table without checking the paint cost.
- Show a spinner where a skeleton would keep the layout stable.

## 5. Scope

Counters, charts, tables, progress and data states in any web stack. Charting libraries' own entrance animations are out of scope except to say: use theirs before writing one.
