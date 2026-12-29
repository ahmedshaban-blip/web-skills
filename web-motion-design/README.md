# web-motion-design

An agent skill for designing web pages that look designed by a person and move with intent. Works with any coding agent that reads `SKILL.md`, in React, Next.js or plain HTML/CSS/JS.

What it makes an agent do:

1. Read the project first and find the real colour, type, spacing, radius and motion tokens (CSS variables, Tailwind theme, tokens file, component library).
2. Ask at most five questions, once, when a token is missing, instead of inventing one.
3. Choose motion that fits the page, in one of three modes: **calm**, **medium**, **bold**.
4. Pick the right tool for each motion and say why: a CSS transition, keyframes, the View Transitions API, the Web Animations API, Framer Motion, or GSAP.
5. Keep the page fast: no jank, no layout shift, no leaks, and nothing that ignores `prefers-reduced-motion`.
6. Check everything against a pre-delivery checklist that includes the project's own code rules, with sensible defaults when it has none.

## What's inside

```
web-motion-design/
├── SKILL.md                     # the entry point: when to use, workflow, hard rules, the three modes
├── README.md                    # this file
├── README.ar.md                 # the same, in Arabic
├── START-HERE.ar.md             # a five-minute Arabic walkthrough
├── INSTALL-ANTIGRAVITY.ar.md    # Antigravity install, in Arabic
├── references/
│   ├── design-system.md         # token discovery on the web, the five questions (Arabic + English), anti-slop, RTL
│   ├── motion.md                # interaction → motion table, per-mode numbers, easings, springs, stagger, reduced motion, tokens
│   ├── toolkit.md               # choosing between transitions, keyframes, View Transitions, WAAPI, Framer Motion and GSAP
│   ├── performance.md           # frame budget, CLS, LCP, INP, cleanup, what to measure before saying done
│   ├── checklist.md             # pre-delivery checklist across tokens, design, motion, performance, a11y, delivery
│   ├── coverage.md              # every interaction mapped to the file and row that owns it
│   ├── navigation.md            # route changes, View Transitions, tabs, carousels, steppers, theme change
│   ├── overlays.md              # dialogs, drawers, sheets, popovers, menus, toasts, command palette, coach marks
│   ├── scroll.md                # reveals, scroll-linked headers, parallax, FLIP reflow, long lists
│   ├── gestures.md              # pointer drag, swipe, drag to reorder, sliders, pinch, drag to confirm
│   ├── reveals.md               # clip-path wipes, masks, 3D flips, SVG path draw, circular reveal
│   ├── media.md                 # image fade and blur-up, video controls, waveforms, Lottie, Rive
│   ├── data-display.md          # numbers, charts, tickers, skeletons, sync and offline states
│   ├── brand-reveal.md          # first paint, LCP-safe hero, logo and wordmark reveals, preloader rules
│   ├── desktop.md               # hover, focus rings, cursors, resize, file drop
│   ├── feedback.md              # Vibration API, sound cues, and the limits of both
│   ├── principles.md            # nine animation principles with CSS expressions
│   ├── technique.md             # technique catalogue from springs to FLIP, masks, canvas, procedural backgrounds
│   ├── accessibility.md         # reduced motion, focus, vestibular safety, flashing, contrast
│   ├── systems.md               # motion tokens, choreography tables, testing motion, Figma handoff
│   ├── method.md                # Figma to code, motion spec, audit, judging whether the motion helped
│   └── preview.md               # the motion preview: spec format, build commands, per-card choice and mode
├── assets/
│   ├── example-spec.json        # eleven proposals on one invoices page, in six groups
│   ├── example-preview.html     # what that spec builds: one offline page
│   ├── preview-template.html    # the page's markup
│   ├── preview.css              # the page's own stylesheet (longhands only)
│   └── preview.js               # selection, per-card mode, copy, and the motion itself
├── scripts/
│   ├── motion_audit.py          # zero-dependency audit: layout properties, transition: all, smooth scroll, missing reduced motion
│   └── motion_preview.py        # spec in, one self-contained HTML page out (scripts/preview/ holds the engine)
└── tests/
    ├── test_motion_audit.py     # the audit's own tests
    ├── test_docs.py             # keeps the documentation and the coverage map honest
    └── fixtures/
```

## Install

### OpenCode

Global (all projects):

```bash
mkdir -p ~/.config/opencode/skills
cp -r web-motion-design ~/.config/opencode/skills/
```

Per project (if your OpenCode build reads project-scoped skills):

```bash
mkdir -p .opencode/skills
cp -r web-motion-design .opencode/skills/
```

Check it is picked up by asking OpenCode to list its skills, or by starting a request with `use web-motion-design`.

### Codex

Codex has no fixed skills directory, so the reliable route is a pointer in its instructions file:

```bash
mkdir -p ~/.codex/skills
cp -r web-motion-design ~/.codex/skills/
```

Then add this to `~/.codex/AGENTS.md` (or the project's `AGENTS.md`):

```markdown
## Skills
- `~/.codex/skills/web-motion-design/SKILL.md`, designing web pages with motion.
  Read it before designing or restyling any page, and follow its references.
```

Optional: a slash command. Save this as `~/.codex/prompts/screen-design.md`:

```markdown
Read ~/.codex/skills/web-motion-design/SKILL.md and its references, then apply it to: $ARGUMENTS
```

### Antigravity

Antigravity reads workspace rules from `.agent/rules/`. Put the skill in the repo and add a rule that points at it:

```bash
mkdir -p .agent/rules
cp -r web-motion-design .agent/
```

`.agent/rules/web-motion-design.md`:

```markdown
# Web screen design
Before designing, restyling, or animating any page, read
`.agent/web-motion-design/SKILL.md` and the reference files it points to, and follow them.
```

If your Antigravity build reads rules from a different path, put the same pointer where your rules live. The skill itself does not care where it sits.

### Any other agent

Drop the folder anywhere in the project and reference `SKILL.md` from `AGENTS.md`, `CLAUDE.md`, or the agent's instruction file. Everything the skill needs is inside the folder; there is no build step and no dependency.

## The motion preview

Before motion code is written, the skill can draw it. One JSON spec of proposals becomes one
self-contained HTML page: each proposal on a frame built from the project's own colours and type,
each card with its own mode (Calm, Medium, Bold), each group with a checkbox and a live
"N / M chosen" count, and a summary that copies as plain text.

Every number on the page is read from the skill's own files at build time, never typed into the
preview: the mode's enter, exit, travel, stagger and cap from `SKILL.md`, the row's own values from
`references/motion.md`, the curves from its easing table. A card set to Bold prints the Bold values
that will actually be built, and a row the skill does not time says so instead of inventing a number.

```sh
python3 scripts/motion_preview.py rows                            # the interactions a proposal can name
python3 scripts/motion_preview.py check assets/example-spec.json  # what each card will show
python3 scripts/motion_preview.py build assets/example-spec.json -o preview.html --open
```

The page asks for nothing (no font, no image, no request) and always starts with full motion: it
never reads the system's reduced-motion setting, because a preview that flattens itself to 1 ms
defeats its purpose. The `Reduced motion` switch is a manual, preview-only toggle that shows what a
reduced-motion visitor gets. The implementation the skill ships still honours the setting through
the one gate in `references/motion.md` §7.

Full method: `references/preview.md`.

## The audit script

```bash
python3 scripts/motion_audit.py src app --strict
```

It reads CSS, SCSS, HTML, JS/TS and component files, and reports: a layout property inside a transition, `transition: all`, smooth scrolling with no reduced-motion gate, `outline: none`, animated blur, unbounded loops, `will-change`, duration literals where tokens exist, and a project that animates but never reads `prefers-reduced-motion`. `--strict` exits non-zero on the high-severity ones, so it can gate CI. `--json` for machines.

## Example invocations

**Calm: a settings page**

> Use `web-motion-design` in calm mode. Design the account settings page: grouped rows, hairlines instead of cards, one accent on the selected value. Read the tokens first and ask me before inventing any colour or size.

What the agent does: reads the CSS variables and the Tailwind theme, asks at most five questions if tokens are missing, uses 700 ms fades and no entrance choreography, gates everything on `prefers-reduced-motion`, and audits the result.

**Medium: a task list with real motion**

> Use `web-motion-design`, medium mode. Build the tasks list: a staggered entrance for the first screenful, a smooth insert and remove, a 220 ms completion check, and a drawer for editing. No jank on a 200-item list.

What the agent does: CSS transitions for the state changes, one keyframe sequence for the stagger capped at five items, the drawer on `<dialog>` with `allow-discrete`, virtualised rows below the fold, and a cleanup pass on every listener and observer.

**Bold: an onboarding flow**

> Use `web-motion-design` in bold mode for onboarding: three steps, one shared element from the start button, expressive but 60 fps, Arabic and English with real RTL.

What the agent does: one hero moment, a View Transition or `layoutId` for the shared element, 55 ms stagger, parallax capped at 48px, RTL checked in both languages, and the LCP number reported.

**Arabic prompt**

> استخدم skill `web-motion-design` على صفحة الإعدادات، ووضع الحركة كالم. اقرأ التوكنز الأول واسألني قبل ما تخترع أي لون أو مقاس.

## Changing the default mode

The mode is a set of CSS custom properties, so one switch changes the whole app:

```js
document.documentElement.dataset.motion = 'bold'; // 'calm' | 'medium' | 'bold'
```

The three blocks are in `references/motion.md` §6. To let the user switch in-app, store the value in settings and set the attribute on `<html>`.

## Notes

- Every technique in the references is a current web platform feature or a named library API, and each one says when not to use it.
- Nothing in the skill requires a package. Framer Motion and GSAP are covered for projects that already have them.
- The reduced-motion gate is one block plus one `matchMedia` check; every reference file states what it does under that setting.
- If an agent ignores the skill, it is almost always a path problem: confirm the instruction file points at the actual `SKILL.md` path.
