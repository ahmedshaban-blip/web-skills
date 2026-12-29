# DevTools-observable checks

Read this when: every audit. These cases are the instruments; the other files are the checks they prove. Each one says what to record, so a finding can be reproduced by someone else.

| Id | Applies | Case | How to detect | What proves it |
|---|---|---|---|---|
| X1 | page | The performance panel trace | record with the throttle set and the interaction or the load performed, then read frames first, then the main thread | a saved trace, the profile it was recorded at, and the frames and tasks that carry the findings |
| X2 | page | The coverage panel | record coverage across a load and a route change, per script and per stylesheet | the used and unused bytes per file, and the files whose unused share is a finding (`J2`, `C1`) |
| X3 | page | The network waterfall | the request list with initiators, priorities, queueing and the per-host grouping | the chain, the duplicates, the queued requests, and the initiator that fired each one (`A1`, `A2`, `A6`, `N7`) |
| X4 | page | The memory panel | heap snapshots at the start and after two realistic visits, plus the allocation timeline, with collection forced | the growth, the retained objects, and the retainer path to a line of code (`M4`, `M8`) |
| X5 | page | The rendering panel | paint flashing, layout shift regions, layer borders and the frame rate meter, while scrolling and while the page loads | the regions and layers that carry a finding, and the case that owns each (`R3`, `R9`) |
| X6 | page site | The lab run | one Lighthouse run, on the profile the report names, for the routes in scope | the metrics it reports, the audits it fails, and the trace it saved. The score is a summary, never the finding (`V5`) |
| X7 | site | The application panel | the service worker's state and caches, the storage the site keeps, and what survives a deploy | the stale cache, the storage that grows, and the worker that never updates (`K4`, `M5`) |
| X8 | page | The performance monitor | CPU, memory and frame rate over a minute of ordinary use | the shape over time: a climb that never comes down, a sawtooth, or a flat line, and the case that explains it |
| X9 | page | The console and the issues panel | every warning the browser emits during the load and the interaction, including deprecations and forced reflow notices | the message, the line that caused it, and the case it belongs to (`R2`, `J12`) |

## Record, do not describe

- Every panel check produces an artifact: a saved trace, an exported profile, a screenshot, or a copied table. The report cites it.
- A finding that cannot be reproduced from the artifact is not finished.
- Name the profile with the artifact. A trace without its device and network settings cannot be compared with anything.
