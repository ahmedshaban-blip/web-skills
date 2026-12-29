# JavaScript, bundles and hydration

Read this when: the project ships JavaScript, which is almost always. The bundle is the part the user pays for twice: once on the network, once on the main thread.

| Id | Applies | Case | How to detect | What proves it |
|---|---|---|---|---|
| J1 | page site | The first load ships more script than the route needs | the build output's per-route first-load size, and the Network panel's script bytes for that route | the route, its script bytes compressed and decoded, and the modules that dominate it |
| J2 | page site | One bundle for the whole app instead of one per route and feature | the build output's chunk list, and the Coverage panel's used bytes per chunk on a route | a chunk loaded on a route that does not use most of it, with the used and total bytes, and the split that would fix it |
| J3 | site | Code that could be dropped is not: no tree shaking, side effects declared, or a CommonJS package in an ESM build | the bundle analyzer's module list, the package's own module fields, and what the build reports about side effects | a named module that survives in the output although nothing calls it, and the field or import form that keeps it |
| J4 | site | Two or more copies of the same library | the bundle analyzer, grouped by package, and the lockfile for the versions installed | the package, the versions, the paths each copy came from, and the total bytes both add |
| J5 | site | Polyfills and legacy transforms shipped to modern browsers | the build's targets, the polyfill entry in the bundle, and the browserslist or target config | the polyfill or transform, the browsers it is for, and whether the project still supports them |
| J6 | site | A heavy dependency where a smaller or native one would do | the bundle analyzer's largest packages, each package's own documentation for a smaller entry point or a native replacement | the package, its bytes in the bundle, what it is used for, and the specific replacement with its cost |
| J7 | page | Hydration runs over markup the page never makes interactive | the trace's hydration span, the client boundary markers in the source, and what is interactive on the first screen | the component tree that hydrates, what in it responds to input, and the boundary that could move down |
| J8 | page | Long tasks block the main thread, and which code owns them | the Performance panel's long tasks, expanded to their call stacks, against the interaction that waits | each task over the browser's own long-task definition, its duration, its owning function, and the interaction it delays |
| J9 | page | Work on the main thread that belongs in a worker | the trace's main-thread track, and the code doing the work: parsing, sorting, diffing, encoding, image work | the function, its duration on the main thread, and the frame it blocks, with the worker boundary that would move it |
| J10 | site | Source maps shipped to the browser in production | the build config and the deployed files: a map request in the Network panel, or a sourceMappingURL in the shipped script | the map URL, its size, whether it is public, and the config key that produced it |
| J11 | page | Chunks are fetched in a chain instead of ahead of time | the Network panel for a route change: the chunk requests and what triggers each | a chunk requested only after another finished, with the modulepreload or import that would start it earlier |
| J12 | page site | Development code, dead branches and eval shipped to production | the shipped bundle's content, and the build mode the deploy actually used | a development-only branch, a warning block, or an eval in production output, with the build mode that allowed it |

## Reading a bundle without guessing

1. Build the project the way it deploys, then read the build's own output first. The framework's report is the cheapest evidence there is.
2. Open the bundle analyzer only for the routes the scope named, and only for the packages the build report flags.
3. For each package you intend to call heavy, read its own documentation for the entry point and the replacement. A package's size is a fact from the build, not from memory.
4. Attribute every byte to a module before you attribute it to a decision.
