# Delivery and network

Read this when: every audit. Nothing paints before the network answers.

Detect with the Network panel and the trace's network track. Set the throttle to the device and network the report will name, once, and keep it for every number in the run.

| Id | Applies | Case | How to detect | What proves it |
|---|---|---|---|---|
| N1 | page site | Time to first byte: how long the server takes to start answering | the trace's request timing for the document, and the host's own logs or a Server-Timing header | the split between waiting on the origin, waiting on the edge, a cold start, and a redirect, with the number for each part |
| N2 | site | Name lookup, connection setup and TLS cost, and the protocol in use | Network panel columns for the connection, and the protocol shown per request | how many origins need a fresh connection, which protocol each used, and the time each setup took |
| N3 | site | Text assets are not compressed, or are compressed badly | the response's content-encoding and the transferred against the resource size in the Network panel | a text asset whose transferred size is close to its decoded size, named by URL and by bytes |
| N4 | site | The edge does not cache what it could | response headers on the document and on hashed assets: cache-control, age, the host's own cache header, and a second request's timing | a hashed asset or a page that could be cached and is not, with the header that prevents it |
| N5 | page site | Redirect chains before the document | the Network panel's document request and its redirect hops | every hop, its status, and the time it adds; the hop that can be removed, named |
| N6 | page site | Resource hints are missing, wrong or wasted | the document's head, against the origins and files the first paint actually needs | a hint for a resource the page never uses, or a needed origin with no preconnect, with the request that paid for it |
| N7 | page site | Too many origins, so connections queue behind each other | the count of distinct hosts on first load, and the browser's per-host connection limit shown by queueing in the Network panel | requests shown as queued behind the same host, with the host and the number queued |
| N8 | site | Cookies and headers make every request bigger than its body | the request headers in the Network panel: the cookie size, and the total header bytes per request | the cookie or header bytes per request, the number of requests they ride on, and the total they add to the load |
| N9 | page site | The first load carries more than it needs | the Network panel's summary for the first load: request count, transferred bytes, and the largest contributors by type | the count and the bytes, the three biggest contributors, and which of them the first paint does not need |

## What to do with these

- N1 to N5 are site-level work with one owner: the host, the CDN, the framework's rendering mode.
- N6 to N9 are page-level and belong to the document the page ships.
- A number from a warm cache is not the first visit. Measure the first visit with the cache disabled, then measure the repeat visit separately, and label both.
