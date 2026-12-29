# CSS and fonts

Read this when: every audit. CSS is render-blocking by default, and fonts decide when text can be read.

## CSS

| Id | Applies | Case | How to detect | What proves it |
|---|---|---|---|---|
| C1 | page | CSS the page never uses, shipped on every route | the Coverage panel's unused bytes per stylesheet | the stylesheet, the used and unused bytes, and the rules or the framework import that bring the unused part |
| C2 | page site | The same CSS shipped twice, or a whole framework's CSS for a few classes | the built CSS files, their hashes and their duplicated rule blocks | the duplicated rules or the two files that carry them, with the bytes each adds |
| C3 | page | Selectors and effects that make style and layout expensive | the trace's recalculate style and layout blocks, and the CSS that owns them | the rule, the elements it matches, and the layout or style time it accounts for |
| C4 | page | Text waits for a font, or the font arrives without a fallback plan | the font requests against the first text paint, and the font-display value | the text, the font, the setting in use, and what the reader sees while it loads |
| C5 | page site | Font files bigger than the characters in use | the font file's bytes against the glyphs the site actually sets, and the subsetting step in the pipeline | the file, its bytes, the subset that would cover the site's own text, and the tool that produces it |
| C6 | page site | A second script's text pulls the wrong font, or the whole font | the font files and their unicode-range coverage for every language the site sets, including Arabic and other non-Latin scripts, and the translation bundle's size | the script or language, the font file it downloads, whether a subset for that script exists, and the unicode-range or per-script family that would serve it |
| C7 | page | Icons shipped as a font | the markup and the font file behind the icons | the font, its bytes, the icons used from it, and the vector set that replaces it |
| C8 | page | Style computed in JavaScript on every render | the source for a CSS-in-JS runtime, and the style recalculation in the trace | the runtime, the components it styles, and the style work it adds per render |
| C9 | page | CSS that blocks more than it needs to | the stylesheet's place in the head, its media attribute, and what it styles | a stylesheet for another media or another route that blocks this one, and the attribute that defers it |

## Fonts, in the order that matters

1. Subset to the characters the site actually sets, per script, before anything else.
2. Serve the smallest format the browsers you support accept, with the fallback for the ones that do not.
3. Decide what the reader sees while the font loads, and set it deliberately rather than by default.
4. Preload only the font the first screen's text needs, and only that one.
