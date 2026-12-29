# Proving ads actually serve

Read this when: Step 8, or when the user says no ads appear. `no-show.md` is the full list of causes; this file is the proof that a working integration is working.

## The log comes before the inspector

- `adsCore.diagnose()` prints one line per slot: the route, the consent state, the tag state, and the last thing that happened to that slot. `window.__adsLog` holds the same trail with timestamps.
- **A slot with no line at all was never defined.** That is a code finding, not a demand finding, and `no-show.md` starts at A1.
- `python3 scripts/preflight.py --root .` answers the code side before a browser is opened: one line per case, and a FAIL is a cause of an ad not appearing that the code still carries.

## Per route, what the proof is

| Route | The proof | Where |
|---|---|---|
| Ad Manager | the Publisher Console lists the slot, the request and the line items that competed | the steps below |
| AdSense | a live page on an approved site, with the unit's code on it and an ad in the box | the AdSense section below |
| Ezoic | their dashboard shows the site integrated and the placement serving; the page shows their ad markup | their own reporting |
| Amazon Publisher Services | the bid appears as targeting on the GPT slot in the Publisher Console, and APS reporting shows the request | the console plus their reporting |
| House | the endpoint answers, and the creative is in the page as a link with the site's disclosure | the network tab and the element itself |

- A route that fills its own slot (Ezoic, house) is proved in its own dashboard or endpoint, not in the GPT console: a slot it never defined does not exist there.
- A bid source is proved by the targeting, not by an ad: a bid that loses the auction is still a working integration.

## On Ad Manager, with the Publisher Console

1. Open the page with GPT on it and run `googletag.openConsole()` in the browser console, or add `?google_console=1` to the URL. Google documents both, plus the bookmark and the Ctrl+F10 shortcut, at `https://developers.google.com/publisher-tag/guides/publisher-console`.
2. The Ad Slots tab lists every slot the tag registered, with the size, the targeting and what came back. A slot that is not listed was never defined.
3. The Page Request tab shows the request that went out and the line items that competed.
4. For a tag check before the user has inventory, use Google's own test ad sample at `https://developers.google.com/publisher-tag/samples/display-test-ad`.
5. An ad unit with no live line item returns an empty slot. That is the designed result, not a code defect.

## On AdSense, honestly

- **AdSense publishes no test ad units and no documented test mode.** The `data-adtest` attribute that circulates in forums is not in Google's documentation, so do not build a verification story on it.
- The proof is a live page on an approved site: the Sites page shows "Ready", the unit's code is on the page, and ads appear. Google says this usually takes minutes and can take up to an hour (`https://support.google.com/adsense/answer/9274025`).
- **A local development server does not serve.** A blank box on localhost proves nothing either way, and neither does a staging domain that AdSense has not approved.
- Use the ad settings preview in the AdSense account to check placement and format, then confirm on the live page.

## What a failed fill looks like

| Symptom | Meaning | First thing to check |
|---|---|---|
| the console shows no ad returned | no line item matched, or no demand | the line item, the size, the targeting |
| the slot is not listed at all | the define never ran | the consent gate, the script, the element id |
| "already associated with another slot" | two slots on one element | the missing destroy on unmount |
| the request is in the network tab and the box stays empty | the response was empty or blocked | an ad blocker, then the account status |
| the log says `requested` and the page shows nothing | the slot has no room, or the node was replaced | the slot's width, a hidden ancestor, and `no-show.md` A7 |
| nothing in the network tab | the tag never loaded | the script element, the gate, the build mode |

- An ad blocker is the most common reason an ad does not appear on a developer's own machine. Check in a clean profile before debugging the code.

## What counts as evidence

Write into the walkthrough, for each placement the user picked: the page, the slot, the format, what the vendor's inspector showed, and the console message when it failed. A layout shift number from the browser's own performance panel is worth more than a claim that it looks fine.

What proves nothing: the build passing, an empty box, "it worked yesterday", a screenshot of a page with no console open.

## The ship checklist

- No debug or forced-region setting left in the build.
- Consent verified once with the region forced, then the forced setting removed.
- ads.txt live at the root, with the line as published.
- Every slot destroys on unmount, checked by navigating back and forth.
- No layout shift on the pages the user named, checked in the performance panel.
- The refresh cap is the user's number, in one place.
