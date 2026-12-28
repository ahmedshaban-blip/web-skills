# Method

Figma to code, the motion spec, the audit, and how to judge whether the motion actually helped.

## Contents

- [1. Decision table](#1-decision-table)
- [2. Rules](#2-rules)
- [3. Code](#3-code)
- [4. Never](#4-never)
- [5. Scope](#5-scope)

## 1. Decision table

| Interaction | Web pattern | Calm | Medium | Bold |
|---|---|---|---|---|
| **Figma to code** | Figma Smart Animate tells you what moves; the mode tells you how long | Map to tokens | Map to tokens | Map to tokens |
| **Motion spec document** | Per interaction: trigger, element, from, to, duration, easing, reduced-motion outcome | One line per interaction | One line per interaction | One line per interaction |
| **Motion audit** | Scan the code for animations, classify each, emit the six-column table | Every page | Every page | Every page |
| **Judging whether the motion helped** | Before and after: LCP, CLS, INP, and one human answer to "is it easier to follow" | Report both numbers | Report both numbers | Report both numbers |
| **Lottie or After Effects export** | Export the JSON, check the size, and rebuild in CSS if it is under ~40 KB of motion | Prefer CSS | Prefer CSS | Lottie only for illustration |
| **Performance budget** | A page budget agreed before building: JS added, LCP, CLS, INP | 0 KB added JS | 0 KB added JS | Library only with a named reason |

## 2. Rules

1. **Figma Smart Animate describes the change; it does not describe the duration.** Take the geometry from the file and the timing from the mode.
2. **A motion spec fits on one screen.** If it needs a page per interaction, the page has too much motion.
3. **The audit is mechanical.** `scripts/motion_audit.py` finds the animations; you classify each as keep, quiet or remove, with a reason.
4. **Measure before and after on the same build settings.** A change that improves the feel and costs 400 ms of LCP is not a win.
5. **"Is it easier to follow" is a real question.** Ask it, and take the answer seriously even when the numbers are fine.
6. **An After Effects or Lottie animation is an asset, not a technique.** Check its size, its loop, and its reduced-motion fallback before adding it.
7. **The report names what was not verified.** A motion that was only checked on a fast laptop is unverified on a phone.
8. **Reduced motion is part of the spec.** Every row in the spec says what happens when the setting is on. See `references/motion.md` §7.

## 3. Code

### Run the audit

```bash
python3 scripts/motion_audit.py src app --strict
```

It prints a table and exits non-zero under `--strict` when it finds a high-severity issue: a layout property in a transition, `transition: all`, smooth scrolling with no reduced-motion gate, or an animation with no reduced-motion handling at all.

### A motion spec row

```markdown
| Interaction | Trigger | Element | From | To | Duration | Easing | Reduced motion |
|---|---|---|---|---|---|---|---|
| Dialog open | click "Delete" | dialog panel | opacity 0, scale 0.92, y 16 | opacity 1, scale 1, y 0 | 600 ms | ease-out-cubic | 100 ms fade |
```

### Audit table output

```markdown
| File | Line | Animation | Trigger | Verdict | Reason |
|---|---|---|---|---|---|
| app/globals.css | 42 | card hover lift | hover | keep | 120 ms, transform only |
| components/Hero.tsx | 88 | hero image fade | mount | remove | delays the LCP image |
| styles/nav.css | 12 | `transition: all` | hover | quiet | name the properties |
```

## 4. Never

- Write a motion spec that only says "smooth".
- Report a performance improvement without the before number.
- Add a Lottie file without checking its weight.
- Audit a page you have not opened in a browser.
- Call a motion done because it looked right on a desktop monitor.

## 5. Scope

The working method around the motion: how a design becomes code, how a page is audited, and how the result is judged. The techniques themselves are in `references/technique.md`.
