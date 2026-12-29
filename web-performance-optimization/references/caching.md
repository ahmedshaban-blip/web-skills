# Caching and delivery state

Read this when: the scope is the whole site, the user reports that the app is slow on every visit, or a deploy changed nothing for some users and everything for others.

| Id | Applies | Case | How to detect | What proves it |
|---|---|---|---|---|
| K1 | site | The document is not cacheable at all, or cached for longer than its content lives | the document's response headers, and a second visit's timing in the Network panel | the header, the value, what the page needs, and the repeat visit it costs |
| K2 | site | Hashed assets are not marked immutable, so the browser revalidates them | the headers on a built asset whose name carries a content hash, and the second visit's request for it | the asset, its header, the revalidation it forces, and the setting that stops it |
| K3 | site | The edge does not cache, or caches the wrong things | the host's cache headers and dashboard, and the age or hit header on a repeat request | what is cached, what is not, the header or rule responsible, and the configuration that changes it |
| K4 | site | A service worker serves an old build, or never updates | the Application panel's service worker state, the cache contents, and a deploy followed by a reload | the cache holding an old asset, the update flow that never runs, and the versioning or skip-waiting logic that is missing |
| K5 | site | The back button reloads the page instead of restoring it | the browser's own navigation timing for a back navigation, the console, and the page's unload or beforeunload handlers | a handler or a header that keeps the page out of the back-forward cache, and the navigation that paid full price for it |
| K6 | site | API responses are not cacheable where they could be | the response headers on the API routes the page calls, and a repeat request's timing | the endpoint, its headers, the repeat request, and whether the data is per-user or shareable |
| K7 | site | The revalidation window does not match how often the content changes | the route's revalidate setting or the fetch cache option, against how the content is edited | the route, the window, the stale content the user saw or the render that runs too often, and the setting that matches |
| K8 | site | Validators are missing, so a cache cannot revalidate cheaply | the response's validator headers, and the status of a repeat request | the resource, the missing validator, and the full body served where a cheap confirmation would do |
| K9 | site | The second visit is no faster than the first | the Network panel's totals for a first visit with an empty cache and a second visit with a warm one | both sets of totals, the resources that were re-downloaded, and the header or the code that forced it |

## The repeat visit is the case

Most of what caching can win is invisible on the first load, which is the only load most audits measure. Measure both, label both, and report the difference. A site that is fast on the first visit and identical on the second has left its caching work undone.
