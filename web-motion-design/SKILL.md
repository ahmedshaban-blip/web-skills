---
name: web-motion-design
description: Design and build distinctive, professional web screens with deliberate motion, in three intensity modes (calm, medium, bold), for React, Next.js and plain HTML/CSS/JS. Use when asked to design, restyle or animate a page, route transition, modal, drawer, list, gesture, reveal, media, chart, splash or first paint, micro-interaction, scroll effect or accessibility flow; when the UI looks generic or "AI generated"; or for a motion audit before delivery. Reads the project's tokens and existing animation setup first, asks at most five questions when something is missing, picks the right tool for each motion (CSS transitions, keyframes, View Transitions, the Web Animations API, Framer Motion, GSAP), and never ships jank, layout shift, leaks or motion that ignores prefers-reduced-motion.
---

# Web screen design with motion
Before work, read [lessons.md](lessons.md), and `lessons.local.md` if it exists. Write every new lesson to `lessons.local.md`; the rules are in [LESSONS.md](../LESSONS.md).

A working method for building web UI that looks designed by a person, not generated, and moves with intent. It covers React, Next.js and plain HTML/CSS/JS, and it never assumes a framework: the project's stack decides the tool.

## When to use this

- Designing a new page, route, modal, drawer, list, onboarding, empty state, first paint or hero.
- Restyling or "polishing" an existing page, or fixing UI that looks generic.
- Adding transitions, micro-interactions, or a loading, success and error feel.
- Reviewing a page before delivery for design, motion and performance problems.

Do not use it for pure logic, data or infrastructure work.

## Non-negotiables

1. **Read the project before you design.** Find the existing tokens and any animation setup first. Full method: `references/design-system.md`.
2. **Never invent a token.** If a colour, type size, spacing step, radius, font or duration is missing from the project, ask. Five questions maximum, once, in one message.
3. **One accent colour.** It means "active / now / mine". It is not decoration.
4. **Show before you build.** For an existing page or a restyle, show a preview (a mockup image, or one page built behind a scratch route) before rewriting the real one. For the motion itself, draw it: `scripts/motion_preview.py` turns a spec of proposals into one offline page that plays each motion with the skill's own numbers, and the person picks per card. Full method: `references/preview.md`.
5. **One hero moment per page.** Motion shows where something came from, what changed, or that the page heard the user. It never exists to look busy.
6. **Reduced motion always.** Every animation is gated on `prefers-reduced-motion`, through the one gate in `references/motion.md` §7.
7. **No jank, no shift, no leaks.** Animate compositor properties, never layout. Clean up listeners, observers, timelines and rAF loops. Measure before you claim it is smooth.
8. **Say which tool you chose and why.** CSS transition, keyframes, View Transitions, WAAPI, Framer Motion or GSAP. The ladder is in `references/toolkit.md`; the reason goes in the report, one line per choice.
9. **Arabic and English are both first class.** Real RTL through logical properties and `dir`, never flipped pixels.

## Workflow

**0. Scope the page.** Name the page, its single job, and where the user arrives from and leaves to. If the request does not make the job obvious, state your reading in one line and continue.

**1. Read the project.** Locate the tokens (CSS custom properties, Tailwind theme, tokens file, component library) and the animation setup already there (CSS only, Framer Motion, GSAP, a router with transitions). Build a token sheet: colours, type scale, spacing, radii, elevation, motion. Method and grep commands: `references/design-system.md`.

**2. Ask once, only if needed.** Collect every missing token into one message of at most five questions, with your best guess attached to each so a one-word answer is enough. Arabic wording is in `references/design-system.md`.

**3. Choose the mode and ask the pace before building.** Pick `calm`, `medium` or `bold` from the page's job (table below), and say which you chose and why in one line. **Before writing or changing any motion code**, offer the user three animation pace options, **سريع (Fast)**, **متوسط (Medium)**, **بطئ (Slow)**, with what each one changes on this page:

| الاختيار | الإحساس العام | مدة الدخول / الخروج | وضوح الحركة (المسافة / الحجم) | متى تختاره؟ |
|---|---|---|---|---|
| **سريع (Fast)** | خفيف وملحوظ: سريع بدون أن يختفي عن العين | ~700ms / 375ms | حركة خفيفة وواضحة (20px، scale 0.96) | صفحات استخدام يومي متكرر (إعدادات، قوائم، فورمز) |
| **متوسط (Medium)** | متوازن وواضح: افتراضي احترافي تُشاهَد فيه الحركة بوضوح | ~950ms / 500ms | حركة واضحة ومتزنة (26px، scale 0.92) | معظم الصفحات (الرئيسية، التفاصيل، المودالز، التنقل) |
| **بطئ (Slow)** | درامي وواضح جدًا للعين: كل مرحلة تتشاف بوضوح | ~1100ms / 620ms | حركة أوضح (36px، scale 0.85) | صفحة البداية (Splash/Onboarding)، لحظات الترحيب أو الإنجاز |

Wait for the user's pick, or use their default if they already stated one, before implementing motion. When no one can answer (an unattended run, a batch job, a delegated build), do not stall: choose **متوسط (Medium)** unless the page's job argues for another mode, say in one line that you chose it because nobody was there to pick, build it, and report the pace as an assumption to confirm rather than a decision.

**3b. Draw the motion, and let them choose.** Before writing motion code, build the preview: one proposal per card, each card in its own mode, each group with a checkbox and a live count, and a summary that copies as plain text. The page prints the skill's own numbers for the card's mode, never numbers invented for the preview, and it always starts with full motion. `references/preview.md` has the spec, the commands and the rules.

**4. Choose the tool per interaction.** Read the decision table in `references/motion.md`, then the ladder in `references/toolkit.md`. The default order is: CSS transition for one property changing, CSS keyframes for a one-shot sequence, the View Transitions API for a route or page change, WAAPI when the motion needs to be started, paused or cancelled from JavaScript, Framer Motion when the project is React and the motion is interactive or needs exit animations, GSAP only when the project already uses it or the job is a timeline CSS cannot express. Take durations, curves, distances and stagger from the mode.

**5. Build.** Compose from the project's own components where they exist. One property changing is a transition; a sequence, a stagger or a gesture is a keyframe, WAAPI or the project's animation library. Rules: `references/performance.md`.

**6. Verify.** Run the performance checks, then the full checklist in `references/checklist.md`. Reduced motion, layout shift, focus order and cleanup are checked by hand, not assumed. Report what you measured.

**7. Report.** Page, mode, the tool chosen per interaction with its one-line reason, tokens used or asked for, what you verified, and anything you could not verify.

## The three modes

| | Calm (Fast) | Medium (default) | Bold (Slow) |
|---|---|---|---|
| Feel | Reserved and crisp, still visible | Product default. Confident and clearly seen | Expressive, deliberate flourish |
| Enter / exit | 700 / 375 ms | 950 / 500 ms | 1100 / 620 ms |
| Easing | ease-out cubic / ease-in cubic | ease-out cubic / ease-in cubic / ease-in-out cubic | ease-out quint, spring, ease-out back |
| Travel | 20px, scale 0.96 | 26px, scale 0.92 | 36px, scale 0.85 |
| Stagger | 40 ms, max 5 items | 55 ms, max 5 items | 65 ms, max 6 items |
| Reveal (scroll in) | 240 ms | 320 ms | 550 ms |
| Turn (3D flip) | 4 degrees | 6 degrees | 11 degrees |
| Hover | 120 ms | 160 ms | 260 ms |
| Press | 120 ms | 160 ms | 260 ms |
| Press scale | 0.99 | 0.98 | 0.95 |
| Nudge | 2px | 3px | 6px |
| Lift | 2px | 3px | 5px |
| Release (drag settle) | 200 ms | 260 ms | 390 ms |
| Pop (success) | 165 ms, scale 1.03 | 220 ms, scale 1.05 | 350 ms, scale 1.1 |
| Overshoot | never | 1.01 on small controls only | 1.05, small elements only |
| Shared element (View Transition) | 390 ms | 520 ms | 650 ms |
| Total enter sequence | ≤ 700 ms | ≤ 1000 ms | ≤ 1200 ms |

**Calm is three quarters of Medium**, rounded to a step you can read: a duration to the nearest 5 ms, a distance to the nearest 1 px, a scale to two decimals, an angle to the nearest degree. Decide a value once, in the Medium column, and Calm follows from it, so the two modes never sit far apart. Where three quarters would land somewhere useless (press scale 0.98 would give 0.74, which reads as a broken control), the table states the number to use and that number wins.

The table is the page's default: it holds for a row that states no numbers of its own. **Where `references/motion.md` §1 states numbers for a specific row, those win.** They often differ, and not slightly: a list item at Medium is 450 ms, a 16 px rise and a 35 ms stagger in the row table, against this table's 950 ms, 26 px and 55 ms. Read the row first, then the table. `scripts/motion_preview.py` already prints the row's numbers, so a preview and a hand-built component agree.

Default to **medium** when unsure. Calm suits dense, reading- and data-heavy pages, settings, and anything a professional uses all day. Bold suits onboarding, empty states, completion and celebration, at most once per flow.

Exact numbers per interaction: `references/motion.md`.

## References

| File | Read it for |
|---|---|
| `references/design-system.md` | Token discovery on the web, the five questions in Arabic, design quality rules, anti-slop rules, RTL |
| `references/motion.md` | Interaction → motion decision table, per-mode numbers, easing, springs, stagger, the reduced-motion gate, motion tokens as CSS variables |
| `references/preview.md` | The motion preview: spec format, build commands, per-card selection and mode, copy text, and why the page always starts with full motion |
| `references/toolkit.md` | Choosing between CSS transitions, keyframes, View Transitions, WAAPI, Framer Motion and GSAP, and the honest limits of each |
| `references/performance.md` | Frame budget, layout shift, long lists, cleanup, what to measure before saying done |
| `references/checklist.md` | Pre-delivery checklist: tokens, design, motion, performance, a11y, delivery |
| `references/coverage.md` | Inventory map from every interaction to its owning file and row |
| `references/navigation.md` | Route transitions, View Transitions, Next.js and react-router, tabs, carousels, steppers, theme change |
| `references/overlays.md` | Modals, drawers, sheets, popovers, menus, tooltips, toasts, coach marks |
| `references/scroll.md` | Scroll reveals, scroll-linked motion, sticky headers, parallax, FLIP reflow, long lists |
| `references/gestures.md` | Pointer drag, sliders, drag to reorder, pinch, drag to confirm |
| `references/reveals.md` | clip-path wipes, masks, 3D flip, SVG path draw, circular reveal |
| `references/media.md` | Image fade and blur-up, video controls, waveforms, Lottie and Rive on the web |
| `references/data-display.md` | Number changes, chart draw-in, live tickers, skeletons, sync and offline states |
| `references/brand-reveal.md` | First paint, LCP-safe hero, logo and wordmark reveals, preloader rules |
| `references/desktop.md` | Hover, focus rings, cursors, window resize, file drop |
| `references/feedback.md` | Vibration API, sound cues, and what the web cannot do |
| `references/principles.md` | Nine animation principles with CSS and JS expressions |
| `references/technique.md` | Technique catalogue from transitions to springs, FLIP, masks, canvas and procedural backgrounds |
| `references/accessibility.md` | Reduced motion, vestibular safety, flashing, focus, screen readers, contrast |
| `references/systems.md` | Motion tokens, choreography tables, browser norms, testing motion, Figma handoff |
| `references/method.md` | Figma to code, motion specs, audits, After Effects and Lottie export |

## Quick anti-slop rules

- The purple gradient hero, three identical cards, a glassy navbar and `Inter` at every size is the generic look. Prefer space, hairlines and one accent.
- Use the type scale that exists. Never hand-pick `font-size: 17px`.
- Insets come from the spacing scale, not magic numbers.
- One accent, and it is only ever on the active state.
- Text contrast and hit areas (44×44 px minimum) are not optional.
- If a decorative element does not carry information, remove it before animating it.
- A card with edge-to-edge content reads as unfinished: text and icons sit inset.
