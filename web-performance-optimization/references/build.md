# Build and deploy

Read this when: the scope is the whole site, or this is the first audit of the project. Everything above measures what the build produced; this file is about the build producing it.

| Id | Applies | Case | How to detect | What proves it |
|---|---|---|---|---|
| B1 | site | What the build actually ships per route | the build's own output: the route list with its first-load script, its CSS and its shared chunks | the table of routes and sizes, and the route that is out of line with the others |
| B2 | site | Source maps shipped to the browser in production | the build config and the deployed output: a map request, or a map reference in a shipped file | the map, its bytes, whether it is publicly reachable, and the config key that produced it (`J10`) |
| B3 | site | Dead code and unused exports survive the build | the bundle analyzer's module list, and the build's own report of what was included | the module or export, its bytes, and the import or the config that keeps it |
| B4 | site | The deployed build is not a production build | the build mode in the deploy pipeline, and the shipped bundle's own content | the mode, the development-only code present in the output, and the script the deploy actually runs |
| B5 | site | Minification or compression is missing at the host | the shipped asset's formatting and its content-encoding | the asset, its size before and after, and the pipeline step that is missing (`N3`) |
| B6 | site | The host configuration fights the page | the host's config file: headers, redirects, regions, function settings | the rule in the config, the request it affects, and the value that should replace it (`N4`, `N5`, `K1`) |
| B7 | site | A function or edge route starts cold, so the first visitor waits | the host's function logs and the trace's time to first byte for a cold request | the route, the cold start time, how often it happens, and the setting or the strategy that removes it (`N1`, `F2`) |
| B8 | site | The rendering strategy is a build decision nobody made | the routes and the strategy each one uses, against how often each one's content changes | each route's strategy, its data source, the change frequency, and the mismatch (`F2`, `K7`) |
| B9 | site | There is no field measurement, so nobody learns about a regression until a user complains | the project's dependencies and markup for a real-user measurement script, and the dashboard it reports to | either the field data and what it covers, or the absence, which is a finding (`V6`) |
| B10 | site | Nothing stops the next regression | the CI configuration for a size or performance gate | the gate, or its absence, and the check that would have caught the last finding |

## The build report is the first measurement

Read the build's own output before opening any panel. It is the cheapest evidence in the audit, it covers every route at once, and it is the only place where a route's whole cost is in one number.
