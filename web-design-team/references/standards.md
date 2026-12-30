# The 14 standards

Read this when checking a page against the fourteen standards.

Every page is checked against all fourteen. Each row is a check with a pass condition, not a slogan. A page that misses one is not delivered.

## 1. Understanding

Say what the page is for in one sentence before drawing anything, and what the user should be able to do when they leave it.

**Pass:** the sentence exists, and the wireframe serves it.

## 2. Information architecture and navigation

Where the page sits in the app, how it is reached, what the URL says, how the back button behaves, and whether a reload lands on the same view.

**Pass:** the route exists in the project's router, the entry points are named, the back button does what the user expects, and deep-linking to a state does not lose it.

## 3. Layout and rhythm

A 4/8 spacing scale, one alignment grid, consistent gutters, and nothing placed by eye.

**Pass:** every gap is a scale token. Two values that differ by less than a scale step are a bug.

## 4. Typography

A type scale with roles (display, title, body, label), real weights, a line height that suits the script in use, and a measure that stays readable (45 to 75 characters per line).

**Pass:** no size, weight, height or family written inline; all four roles exist in the token layer; the family is the one the token layer configures, with Cairo as the default when it configures none.

## 5. Colour

Semantic tokens only (surface, on-surface, primary, danger, success, outline), each with a contrast-checked pair. WCAG AA at minimum: 4.5:1 for body text, 3:1 for large text and for UI boundaries.

**Pass:** every colour is a token, and each pair has a measured ratio.

## 6. States

Loading, empty, error, offline, partial and success, designed before the happy path is finished. A skeleton that mirrors the real layout, not a centred spinner.

**Pass:** all six states exist as components, and the skeleton has the same blocks in the same places as the loaded page.

## 7. Forms

Labels that stay visible, inline validation on blur rather than on every keystroke, the right input type and `autocomplete`, a clear disabled and submitting state, and an error that says what to do.

**Pass:** each field has a label bound to it, an error slot, and a correct input type.

## 8. Accessibility

Targets of at least 44 by 44 CSS pixels, native elements before ARIA, a visible focus ring, a keyboard order that matches the visual one, no meaning carried by colour alone, and a layout that holds at 200% zoom and 200% text.

**Pass:** a keyboard-only pass through the page, one check at 200% zoom, and every interactive element reachable and named.

## 9. Feedback

Something happens within 100ms of every click: a pressed state, a hover state, a skeleton, a progress line. Nothing that takes longer than a second runs without telling the user.

**Pass:** every interactive element has a pressed state and a result state.

## 10. Content

Real domain content, not lorem and not "Item 1". No hardcoded user-facing strings in components: they come from the project's copy or i18n layer. Right-to-left is supported with logical properties (`margin-inline`, `padding-inline`, `inset-inline`) rather than left and right.

**Pass:** zero literal user-facing strings in components, and one check in RTL.

## 11. Performance as experience

The page paints quickly, does not jump while loading, answers input without a long task, and holds no listener or timer it does not need. What this skill checks and what belongs to `web-performance-optimization` is in [performance.md](performance.md).

**Pass:** no layout shift on load, no unbounded list in the DOM, and no measured long task on the interaction the page exists for.

## 12. Consistency

Reuse what the project already has: the same component for the same job, the same spacing, the same wording for the same action. A new component needs a reason in one line.

**Pass:** every component is either reused from the project or justified as new.

## 13. Edge cases

Long text, a missing image, a very narrow and a very wide viewport, one item and a thousand, no permission, a slow network, a user who clicks twice, and a browser without the newest feature.

**Pass:** each case named, and either handled or explicitly out of scope.

## 14. Verification

A component test for the states, the audit report (`.audit/report.json`) with its findings and their evidence, and the screenshots the render matrix produced. Typecheck and lint clean.

**Pass:** typecheck and lint clean, tests green, and the audit report attached with every finding carrying its evidence.
