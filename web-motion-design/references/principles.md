# Principles

The nine animation principles, expressed in CSS and JavaScript, and the web failure mode of each.

## Contents

- [1. Decision table](#1-decision-table)
- [2. Rules](#2-rules)
- [3. Code](#3-code)
- [4. Never](#4-never)
- [5. Scope](#5-scope)

## 1. Decision table

| Interaction | Web pattern | Calm | Medium | Bold |
|---|---|---|---|---|
| **Anticipation** | A 1–2px counter-move before the main move, on the same transform | None | 40 ms at 2px | 60 ms at 4px |
| **Squash and stretch** | `scaleX`/`scaleY` on the moving element, preserving area | None | 1.04 / 0.96 on press and release | 1.08 / 0.92, one bounce |
| **Follow-through** | Child elements with a later `animation-delay` than the parent | None | 35 ms offset, one child | 55 ms offset, max 2 children |
| **Arcs** | `offset-path` or a two-axis keyframe with different easings | Straight line | A 12px arc on 100px of travel | A 26px arc, with rotation following the path |
| **Slow in and slow out** | `cubic-bezier` from the easing tokens | `--ease-out-cubic` | `--ease-out-cubic` in, `--ease-in-cubic` out | `--ease-out-quint` in, `--ease-in-cubic` out |
| **Timing and spacing** | Duration plus stagger from the mode, not from feel | 250 ms, no stagger | 600 ms, 35 ms | 950 ms, 55 ms |
| **Exaggeration** | Overshoot on a small element only, never on page content | None | `--ease-out-back` on chips and checks | 1.05 scale pop, one shot |
| **Secondary action** | A shadow, a border tint or a label that moves with the main element | Colour only | Shadow + 2px lift | Shadow + 4px lift + label fade |
| **Staging** | One element moves, everything else is still and quiet | One element | One element plus its children | One element plus children, still one focal point |

## 2. Rules

1. **Anticipation is 40–60 ms.** Longer than that reads as a stall before the real move.
2. **Squash and stretch preserves area.** `scaleX(1.04) scaleY(0.96)` looks like weight; `scaleX(1.04)` alone looks like a bug.
3. **Follow-through belongs to the children of the moving element,** not to a second unrelated element.
4. **Arcs are for things that move a long way.** A 4px shift on an arc is invisible and costs a path.
5. **Easing is chosen per direction,** not per component: entering eases out, leaving eases in.
6. **Timing is a token.** If the number is not in the mode table or the project's tokens, it is a guess.
7. **Exaggeration is for small, playful elements.** Never on the page's main content, never on a control the user must hit precisely.
8. **Secondary action supports the main move and never competes with it.** If two things move, one of them is the hero.
9. **Staging means one thing at a time.** A page where three sections animate at once has no focal point.
10. **Reduced motion.** Anticipation, arcs, overshoot and stagger are dropped; the end state and any colour change stay. See `references/motion.md` §7.

## 3. Code

### Squash and stretch on press

```css
.pressable { transition: transform 120ms var(--ease-out); }
.pressable:active { transform: scale(1.02, 0.98); }
@media (prefers-reduced-motion: reduce) { .pressable:active { transform: none; } }
```

### Follow-through on a card's children

```css
.card { animation: card-in var(--motion-enter) var(--ease-out) both; }
.card .card-meta { animation: meta-in var(--motion-enter) var(--ease-out) both; animation-delay: var(--motion-stagger); }
@keyframes card-in { from { opacity: 0; transform: translateY(var(--motion-distance)); } to { opacity: 1; transform: none; } }
@keyframes meta-in { from { opacity: 0; } to { opacity: 1; } }
```

### An arc with `offset-path`

```css
.fly { offset-path: path('M0,0 Q40,-30 100,0'); offset-rotate: auto; animation: fly 600ms var(--ease-out) both; }
@keyframes fly { from { offset-distance: 0%; } to { offset-distance: 100%; } }
```

## 4. Never

- Use every principle on one screen. Two is a style; nine is a demo reel.
- Add anticipation to a click that should feel instant.
- Animate two heroes at once.
- Exaggerate a form control.
- Copy a Dribbble duration without checking it against the mode.

## 5. Scope

Applies to every page in every stack this skill covers. The numbers are the mode's; the principles decide which motion is worth having at all.
