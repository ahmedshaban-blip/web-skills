# Design system discovery

Do this before drawing anything. The goal is a token sheet that says, for this project: which colours, which type, which spacing steps, which radii, which elevation language, and which motion already exists.

## 1. Find the tokens

Read in this order and stop as soon as you have the answer:

1. **CSS custom properties.** `:root` in a global stylesheet (`app/globals.css`, `styles/globals.css`, `src/index.css`, `theme.css`, `variables.css`). This is where most modern projects keep colour, spacing and radius, and often durations.
2. **Tailwind.** `tailwind.config.{js,ts,mjs,cjs}` (`theme.extend.colors`, `spacing`, `borderRadius`, `transitionDuration`, `transitionTimingFunction`, `keyframes`, `animation`), or in Tailwind v4 the `@theme` block inside the CSS file. `components.json` tells you whether shadcn is in use; its colours are CSS variables (`--primary`, `--muted-foreground`, `--border`, `--radius`).
3. **A tokens file.** `tokens.json`, `design-tokens.*`, `theme.ts`, `src/styles/theme.ts`, `packages/ui/tokens`. If the project generates CSS from tokens, the generated file is a mirror, not the source.
4. **A component library theme.** MUI (`createTheme`), Chakra (`extendTheme`), Mantine, Radix Themes, Ant Design: read the theme object, not the component defaults.
5. **Fonts.** `next/font` in `app/layout.tsx`, `@font-face` in CSS, `fonts` in the Tailwind theme, a `<link>` in the HTML head. Note the Arabic family separately.
6. **Animation already present.** `framer-motion` or `motion` in `package.json`, `gsap`, `@react-spring`, `animejs`, `lenis`, `locomotive-scroll`, `swiper`, `embla-carousel`. Also check for an existing `MotionConfig`, a `useReducedMotion` hook, or a `prefers-reduced-motion` block.
7. **Shared components that already encode the design** (`components/ui/`, `src/components/`, a local package), and any `@keyframes` already defined.

Useful searches:

```bash
rg -n --glob '*.css' ':root|--[a-z-]+:\s*#|prefers-reduced-motion|@keyframes|transition:' .
rg -n 'theme\s*:|extend\s*:|colors\s*:|transitionDuration|animation\s*:' tailwind.config.* 2>/dev/null
rg -n '"(framer-motion|motion|gsap|@react-spring/web|lenis|swiper)"' package.json
rg -n 'useReducedMotion|matchMedia|prefers-reduced-motion' --glob '*.{js,jsx,ts,tsx}'
rg -n 'font-family|next/font|@font-face' --glob '*.{css,tsx,jsx,html}'
ls app styles src/styles components/ui 2>/dev/null
```

## 2. What counts as "found"

A token is found only when the project already uses it as a system:

- the colour is a CSS variable, a Tailwind theme colour, or a component-library theme value, or
- the size comes from the project's spacing scale or a shared component, or
- the type style comes from the theme, a `@font-face` scale, or a shared text component.

A `#1F2A44` written inside one component is **not** a token. Treat it as a hint: note it, then confirm against the real palette, or ask.

## 3. The token sheet

Write this out before designing:

| Slot | Found? | Source | Value |
|---|---|---|---|
| background / surface / raised surface | | | |
| primary text / secondary text / disabled | | | |
| accent (one only) | | | |
| border / hairline | | | |
| error / success / warning | | | |
| display, title, body, label, caption sizes + weights | | | |
| Arabic font family, Latin font family | | | |
| spacing scale (4 or 8 base) | | | |
| card radius, control radius, pill radius | | | |
| elevation language (shadow vs hairline vs tint) | | | |
| existing durations / easings / keyframes | | | |
| dark mode: attribute, class or `prefers-color-scheme` | | | |

Any empty row is a question, unless the answer is genuinely irrelevant to this page (a settings list does not need a success colour).

## 4. The five questions, asked once

Rules:

- Maximum five. One message. Never a second round for the same page.
- Attach your best guess to each question so a one-word answer closes it.
- Do not ask what you can read. Do not ask about anything that will not change the page.
- If the answer is "whatever the project does", use the project.

**Arabic template, ready to send:**

```
عايز أبني صفحة [اسم الصفحة] ومحتاج منك 5 حاجات مرة واحدة:
1. الألوان: لون الأكسنت + الخلفية والأسطح + النص الأساسي والثانوي (هيكس أو أسماء المتغيرات لو موجودة).
2. الخطوط: خط عربي + خط إنجليزي، ومقاسات (عنوان / عنوان فرعي / نص / كابشن).
3. المسافات والزوايا: الوحدة الأساسية (4 ولا 8) + نصف قطر الكروت + ظل ولا خط رفيع.
4. الحركة: كالم / متوسط / جرئ كوضع افتراضي للصفحة دي.
5. الهوية: فيه براند أو بالِت رسمي للمشروع (ملف توكنز أو هيكس) ولا نبدأ من الصفر؟

لو حاجة مش مهمة قولي "سيبها زي المشروع".
```

**English equivalents (same five):**

1. Colours: accent, background and surfaces, primary and secondary text, hex or variable names if you have them.
2. Type: Arabic family, Latin family, and the sizes for title / subtitle / body / caption.
3. Space and shape: base unit (4 or 8), card radius, and whether cards use a shadow or a hairline.
4. Motion: default mode for this page, calm, medium or bold.
5. Brand: does the project have official brand tokens (a tokens file or hexes), or are we starting from nothing?

Skip any question the project already answers.

## 5. Directions you may offer (never apply silently)

When the project has no palette at all, offer two or three directions as options. Do not drop one in unasked, and never invent hex values for a brand you were not given.

- **Brand tokens exist.** If the project ships a tokens file or a documented palette, that is the only source. Ask for the file if it is not in the repo; never approximate it.
- **Neutral and instrument-like.** Warm or cool greys, one accent used only for "happening now", tabular numerals, hairlines instead of cards and shadows. Suits dashboards and dense tools.
- **Deep and quiet.** Dark slate surfaces, low saturation, muted accents, no bright primaries. Suits always-on utilities and developer tools.
- **Warm and editorial.** Off-white paper surfaces, generous type, one saturated accent, restrained imagery. Suits content, documentation and marketing.

## 6. Design quality rules

Treat these as requirements, not preferences to weigh.

- **Anti-AI-slop.** The page must look like a professional UI/UX designer made it, or like company work. If it looks like a default template with a gradient, it is wrong.
- **Restrained palette, one accent.** The accent appears only on the active / current / mine state. Everything else is neutral.
- **Inner padding.** Text and icons sit inset from card and container edges. A card with edge-to-edge content reads as unfinished.
- **Labelled fields and values.** Every input and summary value says what it is; the user must never guess which value belongs to which platform or which field is which.
- **Hairlines over shadows** where the project's language allows it. Shadows are for real elevation (menus, dialogs, a sticky header), not for making cards look important.
- **Real states.** Empty, loading, error and success are designed, not leftovers. A spinner in the middle of an unstyled box is not a state.
- **One hit area size.** 44x44 px minimum for anything clickable, including icon buttons and close buttons.
- **Arabic and English with proper RTL.** Not translated strings on a left-to-right layout.
- **Show a preview before coding a redesign.** For an existing page, show a mockup or a scratch-route build before rewriting the real one.

## 7. RTL and bilingual on the web, concretely

- Set `dir` on `<html>` (`dir="rtl"` for Arabic), not on random containers. `:dir(rtl)` and `[dir="rtl"]` both work; `:dir()` follows the computed direction.
- Use **logical properties**: `margin-inline-start`, `padding-inline`, `inset-inline-start`, `border-inline-end`, `text-align: start`. Never `left`/`right` for directional spacing.
- Tailwind: `ms-*`/`me-*`/`ps-*`/`pe-*`/`start-*`/`end-*` (logical) instead of `ml-*`/`mr-*`/`left-*`.
- `transform: translateX()` does **not** flip with direction. In RTL, a "slide in from the right" becomes "slide in from the left": derive the sign from `getComputedStyle(el).direction` or use `translate` with a CSS variable the direction flips.
- Mirror directional icons (back arrow, chevron, send) with `transform: scaleX(-1)`; never mirror logos, media controls, clocks or numbers.
- Numbers, code, file paths and phone numbers stay LTR inside RTL text: wrap them with `dir="ltr"` on the element, or use `unicode-bidi: isolate`.
- Localise through the project's i18n (`next-intl`, `react-i18next`, `i18next`). No hardcoded user-visible strings.
- Arabic needs slightly more line height than Latin: prefer the project's Arabic style; if none exists, `line-height: 1.6` on body text is a safe start.
- Test at 200% zoom and with a long Arabic string, in both directions. Clipped labels appear in RTL first.

## 8. Handing the sheet to the design step

Once the sheet is filled, the design step consumes it and nothing else: every colour, size, radius and font in the new page traces back to a row. If a value cannot be traced, it is either a question already asked or a bug.

## 9. Motion tokens and light/dark pairs

- Check for existing durations and easings during step 1. If the project has none, add the mode sets from `references/motion.md` §6 and say so in the report.
- Record light and dark values side by side when the project supports both: surface, text, border, accent and the overlay/scrim colour. Dark mode is not "the same colours, inverted".
- Keep contrast at 4.5:1 for body text and 3:1 for large text in both themes before adding any theme transition.
- Do not add a second token file for dark mode. Pair every surface and border token where the project already keeps them, and follow whatever mechanism it uses (`class="dark"`, `data-theme`, or `prefers-color-scheme`).
