# Decisions: which route, and what each one really covers

Read this when: Step 5a starts, before you ask which formats the user wants.

## The question that decides the architecture

Ask one thing before the format list: one network, or several?

- **AdSense** is the simple route: one script, units created in the AdSense account, Auto ads available, and Google decides which ad fills the space. Good for content sites, blogs, small tools.
- **Ad Manager** is the control route: GPT builds the request, the user defines every slot, sizes, targeting and line items, and can run house ads, direct deals, the web interstitial and rewarded units. It is also the only route that holds several networks at once, through Open Bidding. It means the user has to traffic a line item, or the slot returns nothing.
- **Both** is real and common: AdSense for the open-auction in-page units, Ad Manager for the formats AdSense does not have. That is two accounts and two sets of IDs, and on one page it is one route at a time: AdSense units can also arrive through Ad Manager as a line item, which is how a site runs both without two tags.
- **Ezoic** is the outsourced route: their auction, their layout engine, their scripts. A site on Ezoic is not also on Ad Manager.
- **A house ad server** is the no-network route: the site's own sponsors, the site's own endpoint. It is a first step, not a destination, and a site that later adds Ad Manager moves its sponsors into line items.

## The decision test

Any "yes" below points at Ad Manager:

1. The user wants the web interstitial or rewarded units.
2. The user wants more than one network bidding on the same slot.
3. The user wants direct deals, house ads or specific creatives in a specific slot.
4. The user needs per-slot sizes and targeting the user controls.
5. The user already has an Ad Manager network with line items.

Every "no", and no network yet, points at AdSense: it is faster to get serving and it needs no line items.

## What each route really covers

| Format | AdSense | Ad Manager | Ezoic | House |
|---|---|---|---|---|
| Display, in-feed, in-article | yes, a unit per placement | yes, a GPT slot | yes, a placement | yes |
| Native | yes, through its in-feed and in-article units | yes, a native ad unit with a native style | their engine decides | no |
| Multiplex | yes | a native slot with the user's own layout | their engine decides | no |
| Anchor, vignette, side rail | yes, through Auto ads | no | their engine decides | no |
| Web interstitial | no | yes, GPT out-of-page | no | no |
| Rewarded | **no** | yes, GPT out-of-page | no | no |

- **AdSense has no rewarded format.** If the user wants a reward for watching, the route is Ad Manager, and the reward is the user's to deliver.
- **AdSense has no test ad units and no documented test mode.** A `data-adtest` attribute circulates in forums and is not in Google's documentation; do not build a verification story on it. `verification.md` says what to do instead.
- **Auto ads is a setting, not code.** Turning it on places ads the user did not choose. Say that before it is turned on, and treat the pages it may touch as part of the placement proposal.
- **App Open is an app format.** No route here has it, and that is not a gap to fill.

## What this skill ships, stated plainly

| Route | Today | What ships here |
|---|---|---|
| Google Ad Manager | official GPT library | `admanager_route.js`, plus `aps_bids.js` when the user has an APS account |
| Google AdSense | official script and units | `adsense_route.js` |
| Ezoic | their JavaScript integration and placement API | `ezoic_route.js` |
| Amazon Publisher Services | their Web SDK, documented as beta | `aps_bids.js` |
| A house ad server | the user's own endpoint | `house_route.js` |
| Mediavine, Raptive | they take the ad stack over, invitation only | no file, and `networks.md` says why |
| Criteo, Index Exchange, OpenX, PubMatic, Sovrn and the rest of the Open Bidding list | server-side demand partners | no file: they arrive through Open Bidding |

## The honest-scope rule

- Every route above ships code, and every format a route serves is declared in that file. A route with neither is not offered.
- Never write adapter code against a vendor API you have not read today. A remembered method name is not reading it.
- When the user picks a network with no file here, the plan offers two routes: the Ad Manager route with that network as a bidding partner, or a new route file the user approves as its own work.
- A community React wrapper is not the vendor's tag. Read what it wraps before you let it into the plan.
