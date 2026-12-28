# Pre-delivery checklist

Run every group. Anything unchecked is either fixed or reported as a known gap, never silently skipped.

## A. Tokens and design source

- [ ] The project's tokens, fonts and shared components were read before designing.
- [ ] Every colour in the new page traces to a CSS variable, a Tailwind theme colour or the component library's theme.
- [ ] Every size and inset traces to the project's spacing scale.
- [ ] Every text style traces to the type scale or a shared text component.
- [ ] Radii and elevation match the project's language (hairline vs shadow), consistently.
- [ ] Missing tokens were asked for, once, at most five questions, with a best guess attached.
- [ ] Nothing was invented. If a value came from a fallback the user did not confirm, it is named in the report.

## B. Design quality (anti-slop)

- [ ] One accent colour, and it appears only on active / current / mine states.
- [ ] Text and icons are inset from card and container edges.
- [ ] Cards read as surfaces, not as shadowed boxes floating on a gradient.
- [ ] The page has a clear hierarchy: one primary action, secondary actions quiet.
- [ ] Fields and summary values are labelled; nothing has to be guessed.
- [ ] Empty, loading, error and success states all exist and are designed.
- [ ] Icons are one family and one optical weight.
- [ ] No decorative element that carries no information.
- [ ] Type scale respected: no ad-hoc `font-size`, no more than three weights on a page.
- [ ] Contrast: body text ≥ 4.5:1, large text ≥ 3:1, against the real surface colour.

## C. Bilingual and RTL

- [ ] `dir` is set on `<html>` and the layout uses logical properties (`margin-inline`, `inset-inline`, `text-align: start`).
- [ ] Directional icons mirror; logos, media and clocks do not.
- [ ] Numbers, code, paths and phone numbers stay LTR inside RTL text.
- [ ] Horizontal transforms are flipped or derived from direction, not hardcoded.
- [ ] The page was looked at in Arabic RTL, not only English LTR.
- [ ] Arabic line height is comfortable; nothing clips at 200% zoom in either direction.

## D. Motion

- [ ] One mode chosen (calm / medium / bold) and stated, with a one-line reason.
- [ ] Before implementing or editing a page, the user was offered Fast / Medium / Slow animation pace with a clear explanation of each choice's effect on durations and motion visibility.
- [ ] The tool for each interaction was chosen from `references/toolkit.md` and its reason is in the report.
- [ ] Durations, easings and distances come from the mode table or the project's motion tokens.
- [ ] One hero moment at most, and only if the page's job justifies it.
- [ ] Direction matches meaning: forward goes forward, back goes back, mirrored in RTL.
- [ ] Stagger only on the first screenful, within the mode's cap.
- [ ] Every animation is gated on `prefers-reduced-motion`, in CSS and in JavaScript.
- [ ] With reduced motion on, every state change still lands, and no transition is left half-finished.
- [ ] No looping animation except an indeterminate loader, and it stops when content arrives.
- [ ] Smooth scrolling and View Transitions are gated too.
- [ ] Total enter sequence within 700 / 1000 / 1200 ms (calm / medium / bold).

## E. Performance

- [ ] No animated layout properties (`width`, `height`, `top`, `left`, `margin`, `padding`, `gap`, `font-size`) on a large subtree.
- [ ] No `transition: all`.
- [ ] No animated `box-shadow`, `backdrop-filter` or `filter: blur()` on moving content.
- [ ] `will-change` only on the elements that animate, and only while they animate.
- [ ] No layout reads inside scroll or pointer handlers; scroll work is on a timeline or in `requestAnimationFrame`.
- [ ] Long lists are virtualised and have no per-row entrance animation.
- [ ] Measured with CPU throttling: no frame over 16.7 ms during the enter sequence.
- [ ] Paint flashing checked: only the animated subtree repaints.

## F. Core Web Vitals

- [ ] The LCP element is not faded in from `opacity: 0`.
- [ ] Every image and video reserves its space (`aspect-ratio` or width and height).
- [ ] Nothing above the fold shifts after paint (CLS).
- [ ] Fonts use `font-display: swap` with a metric-matched fallback.
- [ ] LCP, CLS and INP recorded before and after, on the same settings.

## G. Cleanup and leaks

- [ ] Every listener added is removed; every observer is disconnected.
- [ ] Every rAF loop and timer is cancelled.
- [ ] Every `.animate()` animation that must not outlive its element is cancelled.
- [ ] GSAP timelines and `matchMedia` contexts are killed and reverted.
- [ ] Overlays pause and release video, audio and canvas loops when they close.
- [ ] Page opened and closed ten times: memory returns to baseline, and the Performance panel is quiet when idle.

## H. Accessibility

- [ ] Focus moves into a dialog on open and back to the trigger on close.
- [ ] Focus moves to the new heading after a client-side route change.
- [ ] Focus order matches visual order after any reorder or reveal.
- [ ] `:focus-visible` ring present everywhere, and never removed.
- [ ] State changes are announced with `aria-live` or `role="status"`, not only animated.
- [ ] No flashing above 3 per second, and no full-screen white flash.
- [ ] Parallax capped at 48px and never combined with zoom.
- [ ] Usable at 200% zoom and at 320px width.
- [ ] Tested keyboard only, and with `forced-colors: active`.

## I. Code rules (the project's own rules win; these are the defaults)

- [ ] The project's folder and component conventions were followed, not replaced.
- [ ] One component per file, named after the component.
- [ ] No file over 150 lines of code unless the project's own rule says otherwise.
- [ ] New tokens went into the project's token file, not inline in a component.
- [ ] No new dependency without a named reason and its size in the report.
- [ ] Type-check, lint and the existing tests pass.

## J. Delivery

- [ ] Screenshots of the finished page in English and Arabic, light and dark if the project has both.
- [ ] A short screen recording or GIF of the motion, if motion was part of the request.
- [ ] The report names: page, mode, tool per interaction with its reason, tokens used, tokens asked for, what was verified, what was not.
- [ ] Known gaps stated plainly, without softening.
