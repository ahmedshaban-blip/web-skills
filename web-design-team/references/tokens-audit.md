# The token file and the Tailwind adapter

Read this when the page has a token layer to audit, or a Tailwind config to read.

## The Tailwind adapter

`scripts/lib/tailwind.mjs` reads `spacing: { ... }` out of the config without executing it, and falls back to Tailwind's default scale when it cannot, saying which it used.

Two kinds of finding:

- **off-scale** - a class whose step the scale does not carry (`p-13` against a scale of 4, 8, 12, 16).
- **arbitrary** - a value written to bypass the scale (`gap-[7px]`, `mt-[3px]`).

Both carry `file:line`. The fix is named in the message: the nearest step on the scale.

## The token file audit

`--tokens tokens.json` takes a small, explicit shape:

```json
{
  "colors": { "surface": "#fbf8f3", "onSurface": "#1c1a17", "danger": "#8a2f27", "outline": "#ddd5c7" },
  "space": { "s1": "4px", "s2": "8px", "s4": "16px" },
  "radius": { "card": "8px", "control": "4px" },
  "pairs": [["onSurface", "surface"]]
}
```

What it checks:

- **Pairs** - the contrast ratio of each pair, WCAG AA at 4.5:1, and P0 below 3:1. Run it once per theme; a pair that passes in light can fail in dark.
- **The spacing scale** - every step on the 4px grid, so 14px is a finding and 12px is not.
- **The radius scale** - more than five distinct radii is a P2: a scale of three or four covers a real product.
- **Duplicate values** - the same colour under two names, which is how a token layer starts to rot.
- **Orphans** - a colour declared and never used in the source.
- **Missing roles** - no `surface`, `text`, `danger` or `outline`.

## What it will not do

It will not read a theme out of a running app, guess a token name, or invent a pair. If the token file is not in this shape, say so and audit what the project does have, rather than converting it silently.
