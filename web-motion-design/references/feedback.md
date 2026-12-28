# Feedback

Haptics and sound on the web, and the honest limits: most of this platform refuses to vibrate, and every sound needs a gesture first.

## Contents

- [1. Decision table](#1-decision-table)
- [2. Rules](#2-rules)
- [3. Code](#3-code)
- [4. Never](#4-never)
- [5. Scope](#5-scope)

## 1. Decision table

| Interaction | Web pattern | Calm | Medium | Bold |
|---|---|---|---|---|
| **Haptic on toggle** | `navigator.vibrate(10)` where available, feature-detected | 8 ms | 10 ms | 12 ms |
| **Haptic on success** | A two-pulse pattern, e.g. `[12, 40, 12]` | No haptic | One pulse | Two-pulse pattern |
| **Haptic on error** | A triple pulse, e.g. `[20, 60, 20, 60, 20]` | No haptic | No haptic | Triple pulse |
| **Sound cue** | A short Web Audio buffer, played only after a user gesture | No sound | One 40 ms tick on success | Tick + a 120 ms confirm tone |
| **Sound on error** | A lower, softer tone | No sound | No sound | One 160 ms tone |
| **Autoplay sound** | Never; a page that plays audio unasked is broken | Never | Never | Never |
| **Visual fallback** | Every haptic and sound has a visual equivalent | Always | Always | Always |

## 2. Rules

1. **Feature-detect the Vibration API.** `'vibrate' in navigator` is true on Android Chrome and false on iOS Safari and most desktop browsers. A call that does nothing must not break the flow.
2. **Vibration needs a user gesture in practice,** and it is blocked in some contexts. Wrap it and ignore the result.
3. **Never vibrate without a visual change.** The haptic is a confirmation, not the confirmation.
4. **Audio requires a gesture.** An `AudioContext` created before the first gesture starts suspended; resume it inside the click or key handler.
5. **Keep sound optional and quiet.** A settings toggle, off by default, and a volume that does not startle.
6. **No sound on a page that can be open in a background tab.** Pause and resume with `document.visibilityState`.
7. **Reduced motion is not reduced sound,** but a user who turned off motion usually wants fewer surprises: do not add new sound without asking.
8. **Never use sound to replace a visible state.** A success that is only audible is invisible to a deaf user.
9. **Reduced motion.** Haptics and sound are unaffected by `prefers-reduced-motion`, so gate them on their own setting. See `references/motion.md` §7.

## 3. Code

### Haptic, feature-detected

```js
export function haptic(pattern = 10) {
  if (!('vibrate' in navigator)) return;
  try { navigator.vibrate(pattern); } catch { /* ignored: unsupported or blocked */ }
}
```

### Sound after a gesture

```js
let ctx;
export function cue(freq = 660, ms = 40) {
  ctx ??= new (window.AudioContext || window.webkitAudioContext)();
  if (ctx.state === 'suspended') ctx.resume();
  const osc = ctx.createOscillator();
  const gain = ctx.createGain();
  osc.frequency.value = freq;
  gain.gain.setValueAtTime(0.05, ctx.currentTime);
  gain.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + ms / 1000);
  osc.connect(gain).connect(ctx.destination);
  osc.start();
  osc.stop(ctx.currentTime + ms / 1000);
}
```

## 4. Never

- Play audio on load.
- Rely on vibration to confirm anything.
- Add a sound without a setting to turn it off.
- Fire a haptic on every scroll or hover.
- Assume the platform has haptics because the design mockup says so.

## 5. Scope

Vibration and audio feedback in browsers. Native app haptics are a different API and are out of scope; where a design depends on them, say so in the report instead of faking it.
