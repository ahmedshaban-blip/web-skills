# Per-format wiring, and the React, Next.js and HTML rules

Read this when: Step 7 writes an adapter or a page, and always before wiring a trigger.

## One call per format

| Format | Route | Define | Show |
|---|---|---|---|
| display, in-feed, in-article | AdSense or Ad Manager | a unit, or `defineSlot` | rendered in place, no show call for AdSense, `display` for GPT |
| native | Ad Manager, or AdSense in-feed and in-article | a fluid slot, or an in-feed unit | rendered in place, by the native style |
| multiplex | AdSense | a grid unit | rendered in place |
| anchor, vignette, side rail | AdSense Auto ads | a setting, no unit call | the tag decides |
| web interstitial | Ad Manager | `defineOutOfPageSlot` with the interstitial format | `display` from the reader's action |
| rewarded | Ad Manager | `defineOutOfPageSlot` with the rewarded format | `display`, then the granted event |

- A rewarded trigger calls the rewarded path and nothing else. Never route a reward through an interstitial: the ad does not show and the granted event never fires.
- The reward fires from the slot's granted event, once. Guard it, so a repeat event cannot grant twice.
- `defineOutOfPageSlot` can return null on a page that does not support the format, so check it before you do anything else with it. Both the web interstitial and the rewarded format have that rule in Google's own samples.
- **Native is a native ad unit and a native style in Ad Manager**, requested as a fluid slot; the creative is styled in the ad server, not in the page. On AdSense, in-feed and in-article are the native units.
- **Anchor and vignette are Auto ads settings.** There is no unit to define, and the page has nothing to show.
- The walkthrough lists the exact call for each format the user picked, copied from the code that was written.

## Reserve the height before the ad fills

- The slot wrapper carries a reserved height in CSS, from the start, before the tag runs. A wrapper whose height comes from the ad is a layout shift by construction.
- Use a CSS variable or `aspect-ratio` for the wrapper, so the reservation is one value per format and lives in one place.
- An unfilled slot collapses to nothing. The PubAdsService method for collapsing empty slots is marked deprecated in the current reference, so read the reference for the replacement before using it.
- Never place an ad inside a container that changes height as the reader scrolls. One slot at a stable index, not a slot that follows the viewport.

## React

- The official guidance is Google's own React sample: load GPT once, use the initial-load flag plus refresh, use targeting setters and clear them, and destroy slots when a component unmounts.
- Google ships no React package. A community wrapper is someone else's abstraction over the same tag; read it before it enters the plan.
- The effect that defines a slot returns a cleanup that destroys it. Development builds run effects twice, so `define` must be idempotent per placement and the cleanup must actually free the slot.
- **The effect builds, then subscribes.** Consent and the tag can both land after the component mounts, so the effect calls `adsCore.define` and `adsCore.show` once and then `adsCore.onReady(build)`: without that subscription the page that mounted first keeps an empty box for the whole visit.
- Do not define a slot during render. Render an empty element with the reserved height and an id, and do the tag work in an effect.
- A slot element must never be reused for a second slot. Two slots on one element is the console error that follows a missing cleanup.

## Next.js

- The ad is client-side. The component that owns the slot is a client component, and the page around it can stay a server component.
- **The route owns the tag, so the layout mounts a client component that calls `adsCore.loadTag()` once**, and nothing types a tag URL into the app. A route can need one script or four, in an order the page must not guess.
- A site that already loads its tag itself keeps `next/script` with `afterInteractive`, and calls `adsCore.markTagReady()` on load so the route's loader stands down instead of adding a second tag.
- Do not render the ad element's content on the server. Render the wrapper with its reserved height and let the client fill it, so hydration does not produce a mismatch and the layout does not move.
- Mount the tag once, in the layout, not in a component that unmounts on navigation.
- The slot component follows the React rule above: build on mount, subscribe with `onReady`, destroy in the cleanup, so hydration and a slow gate both end with a live slot.
- The app router and the pages router put that layout in different files. Ask which one the user is on before writing it.

## Plain HTML/CSS/JS

- The page imports one route file and the core as modules, and the route loads its own tag. Nothing else creates a script element.
- Every unit is defined and shown once, from the consent callback. A second push for the same unit is the most common cause of a slot that renders empty.
- The callback is the normal path, not the only one: a slot defined before the CMP answers is queued by the core and replayed, and `adsCore.onReady` runs the page's own build when the gate opens.
- A page that is not a single page app loads the tag again on the next page. That is the same rule with a page boundary, not an exception.

## On every framework

- **Route change:** destroy the slots the old page owned. A slot bound to a removed element throws, and the next page's slot then fails with it.
- **Refresh:** Google's guidance is not to refresh more often than every 30 seconds, and only where the slot is viewable. The user's cap decides; this file does not set one. `show` is not a refresh: one request per slot, and `refresh` for the next one.
- **Lazy loading:** below-the-fold slots can wait for an intersection observer. Above-the-fold slots request early, and they are the ones worth the priority.
- **Ad blockers:** an empty container collapses. Never leave a gap where an ad was blocked, and never hide the slot in a way that looks like a site error.
- **Offline:** the tag fails, the page carries on, and the reader's action still runs.
