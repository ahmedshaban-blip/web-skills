# Loading and the critical path

Read this when: every audit. This is the order in which the browser is allowed to paint.

| Id | Applies | Case | How to detect | What proves it |
|---|---|---|---|---|
| L1 | page | Stylesheets block the first paint | the trace's render-blocking view in the Performance panel, or the document's head | each blocking stylesheet by URL, its bytes, and whether its rules are needed for the first screen |
| L2 | page | A script blocks parsing or the first paint | the document's script tags, and the trace's parse and evaluate blocks before first content | a script with no defer, async or module attribute, in the head, before the content it delays |
| L3 | page | Everything waits for CSS that only the lower page needs | the Coverage panel's unused CSS per stylesheet, and what the first screen actually uses | a stylesheet whose used rules are a small part of its bytes, with the unused bytes and the rules that matter for the first screen |
| L4 | page | The largest element is discovered late | the trace's LCP entry and the request's discovery time in the Network panel | the resource the largest element needs, when the browser found it, and the hint that would have found it earlier |
| L5 | page | The script strategy does not match the script's job | every script tag, its attributes, and whether it needs the DOM, the order, or nothing | each script classified as needed before paint, needed after, or independent, with the attribute that is wrong for its job |
| L6 | page | The chain before the first paint is deep | the Network panel's critical path: the requests that must finish before first content, and their dependencies | the depth of the chain, each request in it, and the one that could be removed or made parallel |
| L7 | page | Text waits for a font | the trace's font requests against the first text paint, and the font-display value in the CSS or the font loader's config | the text that waits, the font file it waits for, and the swap or preload setting that would stop the wait |
| L8 | page | The document is big, or arrives all at once | the document's transferred and decoded size, and the trace's response events over time | a document whose bytes arrive in one lump when the shell could stream, or inline data in the document that a request should carry |
| L9 | page | The head is ordered so the browser discovers things late | the head's order: what it must parse before it can start fetching the files the first screen needs | a resource the first screen needs, discovered only after a blocking file, with the reordering that fixes it |
| L10 | page | A banner, modal or consent gate blocks the page | the first paint with the gate present, and the trace's long task around it | a gate that runs before the content paints or shifts it, with the script that runs it and what it waits for |

## The critical path, in words

1. The document arrives. The browser can start only after the first byte, and it paints only when it has the CSS and the markup for the first screen.
2. Every blocking stylesheet and every synchronous script in the head is in front of that paint.
3. A resource the first screen needs, discovered late, is a wait that a hint or a reorder removes.
4. A font, an image or a fetch the first screen needs is part of the critical path whether or not it is in the head.

Report the path as a list of requests, in order, with the time each took. A finding that does not name a step in that path is not a loading finding.
