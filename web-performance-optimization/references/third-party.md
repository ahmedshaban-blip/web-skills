# Third-party scripts

Read this when: the page loads a script from another domain. That is nearly every page, and it is the part of the page the project does not control.

| Id | Applies | Case | How to detect | What proves it |
|---|---|---|---|---|
| T1 | page site | The page carries more third-party scripts than it knows about | the Network panel filtered to other origins, grouped by host | every host, its script count, its bytes, and which of them the page's own code never mentions (a tag manager's children) |
| T2 | page | A third-party script is in front of the first paint | the script's place in the document, its attributes, and the trace's blocking time | the script, the paint it delays, and the strategy or the load-on-demand that would take it off the critical path |
| T3 | page | The real cost of a third-party script is main-thread time, not bytes | the Performance panel with the script's own URL in the bottom-up view, and the Coverage panel for its used bytes | the script, its main-thread time, its long tasks, and the interactions or frames it delayed |
| T4 | page site | A tag manager multiplies tags, and some are duplicates or dead | the tag manager's own preview, and the Network panel's hosts | each tag, who owns it, whether it duplicates another, and the ones with no owner |
| T5 | page | A consent banner blocks or shifts the page | the first paint with the banner, the trace's tasks around it, and the layout shift entries it owns | the banner's script, the block or shift it causes, and the loading strategy or the server-side gate that removes it from the critical path |
| T6 | page site | Ad slots shift the layout, or ad code runs before the reader can act | the layout shift entries attributed to an ad container, and the ad code's place in the trace | the slot, the shift, and whether the container reserved its space. Placement and policy belong to the `web-ads-integration` skill: point at it, do not restate its rules |
| T7 | page | A chat widget, embed or map loads in full before anyone uses it | the Network panel and the trace for the widget, before any interaction with it | the widget, what it loads on page load, its main-thread cost, and the placeholder that loads it on click |
| T8 | page | An embed could be a facade: video, map, social post | the embed's own requests against what a poster image would cost | the embed, its requests and bytes, and the facade that replaces them until the user interacts |

## How to attribute a third-party cost

1. Record a trace with the third party present, and one with it blocked. The difference is its cost, and it is the only honest number.
2. In the trace, read the bottom-up view for the third party's own URLs. That is main-thread time the page's own code cannot optimise away.
3. Report the cost and the choice, not a scolding: a script that pays for itself is a decision the user makes with the number in front of them.
