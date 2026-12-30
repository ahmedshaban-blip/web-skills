# Anti-AI-slop

Read this when scanning a page for the AI-slop defaults, or judging a finding.

Strict, in two stages: prevent, then judge. The list below is banned without exception unless the user asked for that exact thing himself.

## Banned

**Colours**

1. Cream with terracotta.
2. Black with neon green.
3. Purple or indigo gradients, and a gradient on every CTA.
4. Gradient text in a headline.
5. Coloured glow shadows.

**Templates**

6. A hero in the middle of the text above three cards.
7. Every section a card with the same radius and the same shadow.
8. ALL-CAPS eyebrow labels above headings.
9. Dots between words in a meta line.
10. Monospace for every small label.
11. An arrow at the end of the button text.
12. Fake window chrome around a screenshot or a code block.

**Defaults**

13. Inter as the default font, and Geist left untouched on a Next.js site.
14. Images and emoji standing in for icons.
15. Glassmorphism on everything.
16. An untouched component-library starter look: stock shadcn, stock MUI, stock Tailwind template, with no decision of your own in it.
17. A dark mode nobody asked for, inverting a light design.

**Substance**

18. Any element that does not serve the task.
19. Any page where you could put another product's name in place of this one and it still works.

The same tells are catalogued in more detail in `avoid-ai-design`, if it is installed. That is a reference, not a dependency: the list above is the rule here, and this skill stands alone without it.

## Required

These are the positive condition, and they matter more than the bans:

- One written concept, in one line, before the layout.
- One signature element that belongs to this domain and could not be lifted into another product.
- Real content, not lorem.
- Decisions justified by reason, not by taste.

## How to prevent it

Three checks, in this order. Each finding is labelled, and a finding is never softened by calling it a preference. The automated scan produces tells only: the Design Critic judges them against the brief in [understanding.md](understanding.md), and a page with no written concept fails whatever the scan says.

**1. Automated scan of the code.** One pass over the files the page touches, looking for the known colours, a repeated radius, gradients, the default font, and the banned patterns above. It reports `file:line`, not a paragraph.

```
rg -n "#[0-9a-fA-F]{3,8}|rgb\(|hsl\(" src/features/<feature> src/components
rg -n "rounded-(xl|2xl|3xl)|border-radius" src/features/<feature>
rg -n "bg-gradient|linear-gradient|radial-gradient|from-(indigo|violet|purple)" src
rg -n "font-family:\s*Inter|font-\[Inter\]|next/font.*Inter" src app
rg -n "backdrop-blur|uppercase tracking-widest" src/features/<feature>
```

If `avoid-ai-design` happens to be installed, `node avoid-ai-design/scripts/detect.mjs <path>` is an optional second pass over the same ground. Its findings are still labelled here, and its absence changes nothing.

**2. Visual check on a screenshot** at real size, not on a description of the page and not on the wireframe. Look at the pixels: rhythm, alignment, contrast, what draws the eye first.

**3. Review against the brief.** Any part that would suit another product goes back to the UI Designer.

## How to judge

Every note carries one of two labels:

- **confirmed from the code** - there is a `file:line` behind it.
- **likely from reading** - it is a judgement from the screenshot or the code shape, and the reason is stated.

No delivery carries a first-degree tell from the banned list. A second-degree one (a hint of the pattern without the full template) is reported, with what would remove it.
