# Systems

Motion tokens, choreography tables, browser conventions, the audit table, testing motion, and the Figma handoff rules.

## Contents

- [1. Decision table](#1-decision-table)
- [2. Rules](#2-rules)
- [3. Code](#3-code)
- [4. Never](#4-never)
- [5. Scope](#5-scope)

## 1. Decision table

| Interaction | Web pattern | Calm | Medium | Bold |
|---|---|---|---|---|
| **Motion tokens** | CSS custom properties on `:root`, one block per mode, `data-motion` on `<html>` | `--motion-enter: 250ms` | `--motion-enter: 600ms` | `--motion-enter: 950ms` |
| **Choreography table** | One table per flow: stage, start, end, element, easing, owner | Total ≤ 450 ms | Total ≤ 950 ms | Total ≤ 1400 ms |
| **Browser conventions** | Do not re-implement the browser's own scroll, back gesture, or form control motion; match the platform's focus and selection behaviour | Native scroll and back | Native scroll and back | Native scroll and back |
| **Motion audit table** | Output columns: file, line, animation, trigger, verdict (`keep`/`quiet`/`remove`), reason | Audit every page | Audit every page | Audit every page |
| **Playwright motion test** | `page.emulateMedia({ reducedMotion: 'reduce' })`, screenshot with `animations: 'disabled'`, assert the end state | End state only | Mid-state via `clock` or a paused animation | Mid-state via `clock` |
| **Reduced-motion test** | Two runs: default and reduced, both must reach the same visible end state | Same end state | Same end state | Same end state |
| **Visual regression** | Storybook or Playwright screenshots at a fixed viewport, animations disabled | Stable snapshot | Stable snapshot | Stable snapshot |
| **Figma handoff** | Interaction name, trigger, easing intent, reduced-motion intent; engineer maps it to a token | Tokens win | Tokens win | Tokens win |
| **Bundle budget** | Any animation library added is named in the report with its gzipped size | 0 KB added | 0 KB added | 0 KB added |

## 2. Rules

1. **One token name per concept.** `--motion-enter`, `--motion-exit`, `--motion-move`, `--motion-distance`, `--motion-stagger`, plus the easing names. Add a new one only when two or more rows share it.
2. **No raw durations in components.** A component reads a token or a mode class; a literal `600ms` in a component is not a token.
3. **Choreography tables have six columns:** `Stage | Start | End | Element | Easing | Owner`. Every multi-stage sequence gets one.
4. **The browser's own motion is not ours to replace.** Scroll momentum, the back gesture, native form controls, `:active` on a link. Match them; do not fake them.
5. **The audit emits the six-column table** from `references/method.md` §3 and names a verdict per animation.
6. **Test the end state, not the frame.** A screenshot test with `animations: 'disabled'` is the stable assertion; a mid-state assertion needs a paused clock.
7. **Test reduced motion as a separate run.** The end state must be identical, and nothing may be left mid-transition.
8. **Figma gives intent, not numbers.** Take the interaction and the feeling; take the duration from the mode.
9. **Every added dependency is named with its size.** A 40 KB animation library for a hover effect is a bug.

## 3. Code

### Playwright: reduced motion and a stable screenshot

```js
import { test, expect } from '@playwright/test';

test('dialog opens and is complete under reduced motion', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.goto('/settings');
  await page.getByRole('button', { name: 'Delete account' }).click();
  const dialog = page.getByRole('dialog');
  await expect(dialog).toBeVisible();
  await expect(dialog.getByRole('button', { name: 'Cancel' })).toBeVisible();
  await expect(page).toHaveScreenshot('dialog-reduced.png', { animations: 'disabled' });
});
```

### Assert a mid-animation state with a paused clock

```js
await page.clock.install();
await page.getByRole('button', { name: 'Open' }).click();
await page.clock.runFor(300);
await expect(page.getByRole('dialog')).toHaveCSS('opacity', '0.5');
```

### Tokens with a mode switch

```js
export function setMotionMode(mode) {
  document.documentElement.dataset.motion = mode; // 'calm' | 'medium' | 'bold'
}
```

## 4. Never

- Add a second token system next to the project's own.
- Verify motion with `waitForTimeout` and a screenshot of whatever frame happened to be showing.
- Copy Figma's default 300 ms duration into a token.
- Replace the browser's scroll physics with a custom one for a marketing page.
- Ship an animation library without saying what it costs.

## 5. Scope

Every page in this skill's stacks. The audit procedure and the Figma conversion tables live in `references/method.md`.
