# The core, the route contract, and the one script loader

Read this when: Step 6 plans files, or a new framework or network is added.

## Why a core

Pages must never call a vendor API directly. When they do, a network change becomes a page change, and every page carries that vendor's globals, queue and cleanup rules.

One small module, one route file per network, and pages talk to the core only.

The core is four files that ship together: `ads_core.js` (the registry and the surface), `ads_gate.js` (consent, readiness and the replay), `ads_show.js` (asking a slot, one method per format) and `ads_diag.js` (the log, the room check and the report). A site copies all four into one directory and imports only the core.

## The core's surface

```js
export const adsCore = {
  configure({ units, route }),   // once, from the interview
  useRoute(provider),            // called by the route file itself, on import
  useBids(provider),             // called by a bid file itself, on import
  setConsent(granted),           // from the CMP callback, and it replays the queue
  canRequestAds(),               // the gate every request asks
  onReady(fn),                   // rebuild when the gate opens, once
  loadTag(),                     // the route's script, once
  markTagReady(),                // the route says the vendor API is up
  markTagFailed(reason),         // the tag never arrived, and why
  define(placement, format, el), // registers one slot, or queues it
  show(placement),               // display, or the out-of-page show
  showRewarded(placement),       // the rewarded path, and nothing else
  showInterstitial(placement),   // the interstitial path, and nothing else
  destroy(placement),            // on unmount or route change
  refresh(placement),            // one slot, asked again
  diagnose(),                    // one line per slot: state and last reason
};
```

- `configure` runs once, from values the interview supplied. A missing unit for a placement throws, and so does a format the route does not declare, so a page cannot ship a silent empty box.
- `canRequestAds` is the single gate: consent, and nothing else. Premium or ad-free states belong to the page, not here.
- `define` is idempotent per placement, and it needs an element with an id: GPT's `defineSlot` takes the div's id, and Ezoic looks its placeholder up by id.
- **`define` before the gate opens returns a queued slot, not null.** The request is kept on the slot and replayed when consent resolves and the tag is ready, so a page that mounted first is not left with an empty box. Nothing in the core drops a request, and every drop is a log line.
- **`onReady` is how a page rebuilds.** A framework effect that runs before the gate opens subscribes to it instead of asking once and giving up.
- **One request per slot.** `show` twice is `already-requested` in the log; asking again is `refresh`, and an out-of-page slot that has been spent is rebuilt before the next show.
- `destroy` is what a React unmount and a router change call. A slot whose element is gone but whose slot object lives on is the bug this exists to prevent.

## The route contract

A route is one file, and it owns six things:

| Member | What it does |
|---|---|
| `id` | the name the core reports in an error |
| `formats` | the formats this route serves, declared, never implied |
| `loadTag()` | creates this route's scripts, once, from the vendor's own domain |
| `define({placement, format, element, unit, options})` | registers one slot and returns it |
| `show(slot, {bids})` | displays it, and asks any bid source first |
| `refresh(slot)` / `destroy(slot)` | the user's cap, and the cleanup |

- A format the route does not declare is refused by the core with the route's name and a pointer to `networks.md`. Never fake a format with another one.
- A route owns its tag. AdSense needs one script with the client in the URL, Ad Manager one, APS two, Ezoic four in a fixed order, a house route none. That is why `loadTag` lives in the route and why it is the only place a script element is created.
- A bid source is a smaller contract: `id`, `loadTag()`, and `prepare(slots, route)`. It fetches, attaches targeting to the route's slots, and returns; the route requests.

## The one loader

- One tag per route per page, loaded once. Two loaders, two queues, two sets of slots on one element: that is the shape of most broken web ad integrations.
- Load only from the vendor's own domain. Google's own guidance says not to serve the GPT file from your server or an unofficial source.
- Queue every call. `googletag.cmd.push(...)` and `(adsbygoogle = window.adsbygoogle || []).push({})` exist so a call made before the library lands still runs.
- A single page app loads the tag once at boot and never again on a route change. A multi-page site loads it per page, which is the same rule with a page boundary.
- A framework that already loads the tag itself calls `markTagReady()`, and the route's loader then stands down instead of adding a second one.

## Adapter contract

1. One file per framework: `src/ads/html.js`, `src/ads/react.jsx`, `src/ads/next.jsx`. Nothing else imports the vendor globals.
2. The adapter owns the framework's lifecycle: a React effect, a Next.js client component, a module script on plain HTML.
3. The adapter never loads a vendor tag. It calls `loadTag`, or the page does.
4. Every adapter passes the formats it asks for; the route decides which of them it serves.
5. Test or debug switches live in the adapter, chosen by the build mode, and nowhere else.

## Adding a framework in three steps

1. Read the framework's current docs for the effect, mount or script primitive, today.
2. Write the adapter over the core's surface, with the lifecycle rules in `frameworks.md`.
3. Wire one page, verify it, then wire the rest.

That is the whole point of the split: a new framework is a new file, not a rewrite.
