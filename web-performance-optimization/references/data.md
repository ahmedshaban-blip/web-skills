# Data and requests

Read this when: the page fetches anything, or the server fetches anything to render it. Requests are the most common cause of a slow page that has a fast bundle, and the hardest to see, because the damage is in the order and the count rather than in any single request.

Detect in the Network panel with the waterfall open, the initiator column visible, and the request list grouped by URL. For every case, the number that matters is how many requests, in what order, and what waited on what.

| Id | Applies | Case | How to detect | What proves it |
|---|---|---|---|---|
| A1 | page site | Requests run one after another when they could run together | the waterfall's stair-step pattern, and each request's initiator | the chain: request one, what triggered request two, and the time each added; the pair that could be parallel, named |
| A2 | page | The same data is fetched more than once | the request list grouped by URL and by query, on one mount, on a route change, and on a back navigation | the endpoint, the number of times it is called for one piece of data, the callers, and the cache or dedupe that is missing |
| A3 | page site | One request per row, per item or per id | the waterfall after a list loads: a burst of near-identical requests with one id changed | the list, the row component or resolver that fires per item, and the batch endpoint or the join that would replace it |
| A4 | page | A poll runs faster than the data changes | the waterfall recorded for a minute of idling, and the source for the interval | the endpoint, its period, the requests per minute it costs, the payload each one carries, and what the screen actually needs |
| A5 | page site | No batching and no de-duplication where the data layer offers them | the data layer's configuration and its devtools: a request per component instead of one per screen | the components that ask for the same data, the requests they produce, and the batching or shared cache the layer supports and the project does not use |
| A6 | page | A burst of requests hits the per-host connection limit, so the last ones queue | the Network panel's queueing column for requests to the same host at the same moment | the host, the number of requests fired in one tick, the number queued, and the wait the last one paid |
| A7 | page site | The server renders the page through the same waterfall | the server's own trace or logs for one request: the fetch spans and their order, plus a Server-Timing header if present | the render, the fetches it makes, the ones that depend on each other, and the time added before the first byte goes out (`N1`) |
| A8 | page | A request is left running after the screen or the query is gone | the Network panel while navigating away mid-request, and the source for the effect or the hook that started it | the request, the screen that started it, the absence of a cancel signal, and the work it still does when it lands |
| A9 | page | The payload carries more than the screen shows | the response body size against the fields the screen renders, and the request's own query or parameters | the endpoint, its bytes, the fields used, and the fields or the page size that could go |
| A10 | page | Auth or token refresh runs on load and everything waits behind it | the waterfall's first requests, and the source for the auth provider's bootstrap | the call that must finish before the data calls start, its duration, and what could run in parallel with it or be read from storage |
| A11 | page | The client cache refetches what it already has | the data layer's stale and refetch settings, and the request count on a back navigation and on window focus | the query, its settings, the refetch it causes, and the moment it fires without the data having changed |
| A12 | page | The first screen's data arrives only after the client boots | the trace's first content against the data requests, and where the data is fetched: server render or client effect | the data, the fetch that happens after hydration, and the server path that would have sent it with the document |

## Reading a waterfall

1. Sort by start time and read it as a story: what started the page, what each request waited for, and what the user could see at each point.
2. Group by URL. A URL that appears more than once is either a poll, a duplicate or a retry, and each has a different cause.
3. Open the initiator for the request that hurts. It names the file and line that fired it, which is the location the report needs.
4. Record the count per endpoint for one realistic screen visit, and keep that number for the after comparison.

## Server-side rendering

The same four questions, asked of the render path instead of the browser: how many fetches, in what order, which depend on each other, and which could run together. A server waterfall is worse than a client one, because the user waits for all of it before the first byte.
