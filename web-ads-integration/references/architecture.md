# The core, the adapter contract, and the one script loader

Read this when: Step 5 plans files, or a new framework or network is added.

## Why a core

Pages must never call a vendor API directly. When they do, a network change becomes a page change, and every page carries that vendor's globals, queue and cleanup rules.

One small module, one adapter per framework, and pages talk to the core only.

## The core's surface

```js
export const FORMATS = ['display', 'infeed', 'inarticle', 'anchor', 'vignette', 'interstitial', 'rewarded'];

export const adsCore = {
  configure({ route, client, networkCode, units }),   // once, from the interview
  setConsent(granted),                                // from the CMP callback
  canRequestAds(),                                    // the gate every request asks
  loadTag(),                                          // the vendor script, once
  define(placement, format, element),                 // registers one slot
  show(placement),                                    // display, or the out-of-page show
  destroy(placement),                                 // on unmount or route change
  refresh(placement),                                 // only inside the user's cap
};
```

- `configure` runs once, from a value the interview supplied. A missing unit for a placement is an error the page can see, not a silent empty box.
- `canRequestAds` is the single gate: consent, and nothing else. Premium or ad-free states belong to the page, not here.
- `define` is idempotent per placement: a second call for a live placement returns the existing slot instead of registering a second one on the same element.
- `destroy` is what a React unmount and a router change call. A slot whose element is gone but whose slot object lives on is the bug this exists to prevent.

## Adapter contract

1. One file per framework: `src/ads/html.js`, `src/ads/react.jsx`, `src/ads/next.jsx`. Nothing else imports the vendor globals.
2. The adapter owns the framework's lifecycle: a React effect, a Next.js client component, a DOM ready call on plain HTML.
3. The adapter never loads the vendor tag twice. It calls `loadTag`, which is the only place a script element is created.
4. Every adapter declares the formats its route can serve. A format the route does not have is absent, and the page gets a clear message instead of an empty box.
5. Test or debug switches live in the adapter, chosen by the build mode, and nowhere else.

## The one loader

- The AdSense script and the GPT library each load once per page. Two loaders, two queues, two sets of slots on one element: that is the shape of most broken web ad integrations.
- Load only from the vendor's own domain. Google's own guidance says not to serve the GPT file from your server or an unofficial source.
- Queue every call. `googletag.cmd.push(...)` and `(adsbygoogle = window.adsbygoogle || []).push({})` exist so a call made before the library lands still runs.
- A single page app loads the tag once at boot and never again on a route change. A multi-page site loads it per page, which is the same rule with a page boundary.

## Adding a framework in three steps

1. Read the framework's current docs for the effect, mount or script primitive, today.
2. Write the adapter over the core's surface, with the lifecycle rules in `frameworks.md`.
3. Wire one page, verify it, then wire the rest.

That is the whole point of the split: a new framework is a new file, not a rewrite.
