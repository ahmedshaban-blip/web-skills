# Building it

Read this when writing the code: file layout, tokens, strings and tests.

The Frontend Lead's rules. They are structural, so they are checked by reading the file list and the diff, not by opinion.

## Where files go

```
src/features/<feature>/components/<Name>.tsx        one component per file
src/features/<feature>/components/<Name>Skeleton.tsx
src/features/<feature>/index.ts                     the feature's public surface
app/<route>/page.tsx  or  pages/<route>.tsx         the route, for React and Next.js
src/<page>/index.html, style.css, app.js             for plain HTML, CSS and JS
```

- One component per file. A private helper component inside a page file counts as a second component and gets its own file.
- A page file holds the composition, not the pieces.
- The skeleton is its own component, next to the page it mirrors.
- A feature's internals are not imported from another feature: it exposes what it means to through its index.

## Size

- **150 lines per file, maximum.** Over that, split by responsibility, not by chopping the render in half.
- A render body longer than about 60 lines is a sign the pieces belong in components.
- No file that exists only to re-export another.

## Tokens, never literals

| Instead of | Use |
| --- | --- |
| `#1B1B1F` | the surface token, from the token layer |
| `padding: 16px` | the spacing step, `--space-4` or `p-4` |
| `gap: 12px` | the spacing step |
| `font-size: 15px` | the body type role |
| `border-radius: 12px` | the radius token |
| `font-family: Inter` | the family the token layer configures, or `Cairo` only when it configures none |

If the token does not exist yet, add it to the token layer first (gate 3), then use it. Never the other way round.

## Strings

- No user-facing string in a component. It comes from the project's copy or i18n layer, or from one file the project can localise later.
- If the project has no such layer, say so and put the copy in one place rather than inline, so moving it later is one edit.
- Right-to-left is supported by default: logical properties (`margin-inline`, `padding-inline`, `inset-inline`), `dir`-aware icons, and no `left` or `right` for layout.

## States

Each of the six states from [standards.md](standards.md) is a component, selected by one switch in the page, so the state is testable without a network:

```tsx
switch (state.kind) {
  case 'loading': return <OrderSkeleton />;
  case 'empty': return <OrderEmpty />;
  case 'error': return <OrderError message={state.message} />;
  default: return <OrderList items={state.items} />;
}
```

## Tests

- A component test per state: loading, empty, error, and the loaded page.
- A screenshot at real size for the loaded page.
- A test that the skeleton and the page share their block structure: render both, and assert the same block test ids.
- Typecheck and lint clean, with no new ignores.
