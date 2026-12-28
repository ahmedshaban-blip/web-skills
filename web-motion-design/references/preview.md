# Preview

Draw the proposed motion before anything is built, and let the person pick from it. One JSON spec in, one self-contained HTML page out: every proposal is drawn on a frame made of the project's own colours and type, every card can be chosen on its own, and the page prints the skill's own numbers for the mode that card is set to.

This is the answer to "show me before you build it". It is not the build.

## 1. What it is for

- **Decide with your eyes, not with a paragraph.** A duration in a sentence means nothing; the same duration moving on the page does.
- **Choose per line.** One page usually has six to twelve motions. Each card is one proposal with its own mode, so a page can be calm overall and bold in one place.
- **Carry the decision forward.** The summary copies as plain text, so the answer comes back as a list of chosen rows with their modes, and the build starts from that list.

## 2. Build one

```sh
# the interactions a proposal can name, read from references/motion.md
python3 scripts/motion_preview.py rows

# validate the spec and print what each card will show
python3 scripts/motion_preview.py check assets/example-spec.json

# write the page (one file, no network requests)
python3 scripts/motion_preview.py build assets/example-spec.json -o motion-preview.html --open
```

`assets/example-spec.json` is a full example: eleven proposals in six groups on one invoices page. `assets/example-preview.html` is what it builds, committed so the page can be opened without running anything.

## 3. The spec

```json
{
  "title": "Ledger - invoices, in motion",
  "page": {
    "name": "Ledger · Invoices",
    "job": "See what is outstanding and chase it",
    "mode": "medium",
    "theme": "dark",
    "direction": "ltr",
    "tokens": { "colors": {}, "type": {}, "radii": {}, "space": 8 },
    "viewport": { "width": 1040, "height": 1010 },
    "blocks": []
  },
  "groups": [{ "id": "navigation", "name": "Navigation", "order": 1 }],
  "proposals": [
    {
      "id": "route-rise",
      "name": "The new route rises into place",
      "group": "navigation",
      "row": "route-page-change",
      "mode": "bold",
      "targets": ["hero", "sub"],
      "why": "A forward navigation has to read as forward."
    }
  ]
}
```

**page.tokens** is the project's own sheet, read from its CSS variables, Tailwind theme or tokens file. All seven colours are required: `surface`, `surfaceAlt`, `text`, `muted`, `accent`, `onAccent`, `border`. Type needs `family` and the four roles `display`, `title`, `body`, `label`, each with `size` and optionally `weight`, `height`, `tracking`. Radii need `card` and `button`. A missing token is a question for the user, never something the preview fills in.

**page.blocks** are what the frames draw, each with an `id` a proposal can move. Kinds: `nav`, `heading`, `text`, `button`, `card`, `row`, `chips`, `field`, `media`, `stat`, `badge`, `divider`, `space`, `logo`. A block marked `grow` takes the leftover height.

**proposals** name one `row` from the decision table in `references/motion.md` (`route-page-change`, `list-item-enter`, `modal-dialog`, and so on; `motion_preview.py rows` prints them). `targets` are block ids. `mode` is that card's own mode and defaults to the page's. `why` is the one line the card shows under its title.

Optional on a proposal: `motion` (`duration`, `easing`, `from`, `to`, `stagger`, `staggerMax`) to override the skill on purpose, `exit` (`duration`, `easing`), `reduced` (`duration`), `hold` (ms between loops). An override is printed on the card as an override, never as the skill's own number.

## 4. Where every number comes from

The generator reads the skill's own files at build time. It holds no durations of its own.

| The number | Read from |
|---|---|
| Enter, exit, travel, scale, stagger, overshoot, shared element, the cap | `SKILL.md`, the three modes table |
| The row's own values per mode | `references/motion.md` §1, the decision table |
| Every easing curve | `references/motion.md` §4, the easing vocabulary |

So a card set to Bold prints the Bold values that will actually be built, and editing the skill's table edits the preview with it. When a row states no duration in a mode ("Header sticks, no parallax", "Do not use"), the card prints the skill's wording and says it is not timed, instead of inventing a number. A sequence that runs past its mode's cap is called out on the card.

## 5. Choosing, and carrying the answer back

- **Every card has a checkbox**, and the chosen state shows in the card itself: accent border, a wash on its head, a filled tick and a lit label. Not only a tick in a corner.
- **Every group has a checkbox** that selects or clears the group, and a live "N / M chosen" count in its header. A half-chosen group shows as indeterminate.
- **Every card has its own mode**: Calm, Medium, Bold next to its checkbox. The card's numbers, its CSS block and its motion all follow that card's mode.
- **The bar keeps one global mode** ("Mode · all") to set every card at once for a quick comparison, plus speed, theme and replay.
- **The summary panel** lists each chosen proposal with its own mode, grouped by area, with the default mode and theme. `Copy` puts plain text on the clipboard; when the browser blocks it, the text is selected for a manual copy.

Selections survive mode, theme and speed switches: nothing is rebuilt, only re-resolved.

## 6. The page itself

- **One file, offline.** No font, no image, no script, no request of any kind. It opens from a file, a USB stick or an attachment.
- **It always starts with full motion.** The preview does not read the system's `prefers-reduced-motion` setting, because a preview that silently flattens itself to 1 ms defeats its own purpose. The `Reduced motion` switch is a manual, preview-only toggle, labelled as such, that shows what a reduced-motion visitor gets. The implementation the skill ships still honours the setting through the one gate in `references/motion.md` §7; only the preview ignores it.
- **Longhand properties only.** Every animated declaration in the page and in the code block under a card uses `transition-property`, `transition-duration`, `transition-timing-function`, `transition-delay` and the `animation-*` family. A custom property inside a shorthand (`transition: opacity var(--motion-enter)`) is not re-resolved by WebKit when the variable changes, so a mode or speed switch moves the numbers and not the motion. Longhands do not have that problem.
- **Mode and speed drive the real motion**, not only the printed values: switching a card to Bold changes the duration the frame actually runs.

## 7. What it does not do

- It is not the build. There is no routing, no component, no library call in it: the frame is a drawing of the page, and the CSS under each card is the block to start from.
- It does not measure performance. A frame that looks smooth at 40% scale says nothing about the frame budget; `references/performance.md` and the audit script are still the check.
- It does not replace the reduced-motion gate in the implementation, the checklist, or the questions the skill asks before building.

## 8. After the answer

Take the pasted list line by line: each row is one interaction, each mode is the intensity to implement, and the card's own numbers are the values to write into the project's motion tokens. Rows left out are not built.
