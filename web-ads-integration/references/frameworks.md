# Per-format wiring, and the React, Next.js and HTML rules

Read this when: Step 6 writes an adapter or a page, and always before wiring a trigger.

## One method per format

| Format | Route | Define | Show |
|---|---|---|---|
| display, in-feed, in-article | AdSense or Ad Manager | a unit snippet, or `defineSlot` | rendered in place, no show call |
| anchor, vignette, side rail | AdSense Auto ads | a setting, no slot call | the tag decides |
| web interstitial | Ad Manager | `defineOutOfPageSlot` with the interstitial format | `display` from the reader's action |
| rewarded | Ad Manager | `defineOutOfPageSlot` with the rewarded format | `display`, then the granted event |

- A rewarded trigger calls the rewarded path and nothing else. Never route a reward through an interstitial: the ad does not show and the granted event never fires.
- The reward fires from the slot's granted event, once. Guard it, so a repeat event cannot grant twice.
- `defineOutOfPageSlot` can return null on a page that does not support the format, so check it before you do anything else with it.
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
- Do not define a slot during render. Render an empty element with the reserved height, and do the tag work in an effect.
- A slot element must never be reused for a second slot. Two slots on one element is the console error that follows a missing cleanup.

## Next.js

- The ad is client-side. The component that owns the slot is a client component, and the page around it can stay a server component.
- Load the tag with `next/script`. `afterInteractive` is the default and is right for the vendor tag; `beforeInteractive` is only for a tag that has to exist before hydration.
- Do not render the ad element's content on the server. Render the wrapper with its reserved height and let the client fill it, so hydration does not produce a mismatch and the layout does not move.
- Mount the tag once, in the layout, not in a component that unmounts on navigation.
- The app router and the pages router put that layout in different files. Ask which one the user is on before writing it.

## Plain HTML/CSS/JS

- The tag goes in the head, once, and the unit goes in the body where the ad should appear.
- A page that is not a single page app loads the tag again on the next page. That is the same rule with a page boundary, not an exception.
- Every unit is pushed once. A second push for the same unit is the most common cause of a slot that renders empty.

## On every framework

- **Route change:** destroy the slots the old page owned. A slot bound to a removed element throws, and the next page's slot then fails with it.
- **Refresh:** Google's guidance is not to refresh more often than every 30 seconds, and only where the slot is viewable. The user's cap decides; this file does not set one.
- **Lazy loading:** below-the-fold slots can wait for an intersection observer. Above-the-fold slots request early, and they are the ones worth the priority.
- **Ad blockers:** an empty container collapses. Never leave a gap where an ad was blocked, and never hide the slot in a way that looks like a site error.
- **Offline:** the tag fails, the page carries on, and the reader's action still runs.
