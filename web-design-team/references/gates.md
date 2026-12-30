# The gates

Read this when a page needs the trigger, motion, styling-route, token or edit question answered.

Five gates. A gate is a question with a defined default, asked once, answered before the work it blocks. Ask them together, in one message, so the user answers once instead of five times.

## Gate 0 - Does this skill run at all?

Read the project before deciding. Routes and components first:

```
rg -n "createBrowserRouter|<Route |app/.*page\.(tsx|jsx|vue|svelte)" src app pages 2>/dev/null
ls src/features/*/components src/components app pages 2>/dev/null
```

- **The page, route or component does not exist yet** - this skill runs, from step 1.
- **It exists and the work is not a design change** (logic, data, a bug in behaviour) - this skill does not run. Say so and stop.
- **It exists and the work is an edit to its design** - this skill runs on the edit path, which starts at gate 4 and then runs only the roles the delta needs.

Do not start designing a page that is already in the project without saying that it is there.

## Gate 1 - Motion

Every page is scanned for elements that need motion: the primary action's result, a list entering, a modal or drawer, a state change, a gesture, a route transition.

- Ask: **do you want motion on this page?** A yes or no, in one question.
- On yes, motion always goes through `web-motion-design`, which reads the project's tokens first, picks the tool (CSS transitions, keyframes, View Transitions, the Web Animations API, Framer Motion, or GSAP when the project already uses it), and draws the proposal as a page before any code. This skill does not restate those rules and does not invent durations or curves of its own.
- **If `web-motion-design` is not installed**, say so plainly, name what would be missed, and ask whether to continue without motion or to install it first. Do not silently drop motion, and do not fake it with ad-hoc transitions.
- On no, record the decision in `.agent/design/<page>.md` and move on. A no is a real answer, not a gap.

## Gate 2 - Styling route and breakpoints

Four routes, and the project picks. Read the answer before asking for it:

```
grep -nE "tailwind|styled-components|emotion|@vanilla-extract|sass" package.json
ls tailwind.config.* postcss.config.* src/core/theme src/styles 2>/dev/null
```

- **Tailwind** - spacing, colour and breakpoints come from the theme config; no arbitrary values (`p-[13px]`) when a scale step exists.
- **CSS custom properties** - tokens live as `--color-*`, `--space-*`, `--text-*` in the global stylesheet or the token file, and components read them.
- **CSS-in-JS** - the theme object is the source, not a literal in a styled block.
- **Plain CSS** - one token block at the root, and no literal repeated in a component stylesheet.

Whichever route it is, the responsive tools are `breakpoints` from the theme, `clamp()` for fluid type and space, and container queries when the component's own width decides its layout. Ask the user only when the project does not answer it, and never mix two routes in one page.

## Gate 3 - Tokens

Read the project's token layer before writing a component:

```
ls src/core/theme src/theme tokens.ts src/styles/tokens.* 2>/dev/null
rg -n "ColorScheme|--color-|theme\.colors|tokens\." src/core/theme src/theme src/styles 2>/dev/null | head -40
```

- **It exists** - every colour, size, space and font comes from it. Extend it rather than working around it.
- **It does not exist** - propose the structure (semantic tokens, a type scale, the font, the breakpoints), show it, and get an approval before creating it. Do not scatter constants through the feature and call them tokens later.

No hardcoded hex, spacing or font size anywhere in a component, and no font outside the one the token layer configures: if it configures none, Cairo is the default and nothing else is introduced. A literal is a finding in the council's Frontend pass.

## Gate 4 - Editing a design that exists

When the work edits an existing page or its design, two things are at risk: the design system, and the skeleton that mirrors the page.

1. **Work out what would change** in the tokens or the design system: a colour, a radius, a type role, a font, a component's shape, a spacing step, a breakpoint.
2. **Tell the user what changes, in named terms.** "The card radius goes from 12 to 16 and the secondary surface darkens one step" is a change he can judge. "Some design updates" is not.
3. **He approves, or he keeps the current design.** Keeping the current one is a normal answer: then the edit is made inside the existing system.
4. **The roles run on the delta, not on the whole page again.** Design Lead and UX / IA always run, scoped to what is being added, what is removed, and how the page's hierarchy re-orders because of it. UI Designer runs when the change touches the visual system or adds a component. Motion Designer runs when the change involves motion. Accessibility and the Frontend Lead always run. The table is in [team.md](team.md).
5. **The skeleton stays in sync.** Any element added, removed or reordered on the page is mirrored in its skeleton in the same change, so the skeleton still has the same blocks in the same places. A skeleton that no longer matches its page is a blocking item for the UX Critic and for the Frontend Auditor, not a follow-up.

The council reviews the edit like any other page: all five members, with the Design Critic's added question and the escalation rules in [council.md](council.md).
