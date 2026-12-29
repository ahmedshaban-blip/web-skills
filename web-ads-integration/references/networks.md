# The routes, the formats, and what ships

Read this when: Step 2, before the intensity level.

## The question

Ask which network or networks, and offer the routes. Do not ask whether the user has an account: a publisher without one cannot answer that, and `prerequisites.md` is what creates the account, the units and the IDs.

| Route | The file that ships | What it can serve | Where the facts come from |
|---|---|---|---|
| Google Ad Manager, with Open Bidding | `examples/admanager_route.js` | Ad Manager's own demand, Ad Exchange, and every partner that bids inside Ad Manager | `https://support.google.com/admanager/answer/7128453` |
| Google AdSense | `examples/adsense_route.js` | AdSense units and Auto ads, nothing else | `https://support.google.com/adsense/answer/9274634` |
| Ezoic | `examples/ezoic_route.js` | Ezoic's own auction and its own layout engine | `https://docs.ezoic.com/docs/ezoicads/integration/` |
| A house ad server | `examples/house_route.js` | the site's own sponsors, from the site's own endpoint | the contract in `prerequisites.md` |
| Amazon Publisher Services | `examples/aps_bids.js` | bids for Ad Manager slots; it is not a route | `https://master.d2q58h0bpcykiz.amplifyapp.com/getting-started.html` |

A route fills a slot. A bid source does not: it fetches a bid for a slot the route defined, attaches it as targeting, and the route requests the ad.

## The formats that exist on web, and which route has them

Every cell below is read from the source on the same row, not from memory. A route serves only the formats it declares in its own file, and the core refuses the rest with a reason, so a format nobody implements cannot ship as an empty box.

| Format | AdSense | Ad Manager | House | Source |
|---|---|---|---|---|
| display | yes | yes | yes | `https://developers.google.com/publisher-tag/reference` |
| in-feed | yes | yes, a display slot inside the feed | no | `https://support.google.com/adsense/answer/9274643` |
| in-article | yes | yes, a display slot inside the article | no | `https://support.google.com/adsense/answer/9274522` |
| native | yes: AdSense calls its in-feed and in-article units its native ad units, and its unit list has no separate native type | yes, a native ad unit with a native style, requested as a fluid slot | no | `https://support.google.com/adsense/answer/9183549`, `https://support.google.com/admanager/answer/9178980` |
| multiplex | yes, a grid unit created in the account | a native slot with the site's own layout | no | `https://support.google.com/adsense/answer/9274644` |
| anchor | yes, an Auto ads setting | no | no | `https://support.google.com/adsense/answer/15484692` |
| vignette | yes, an Auto ads setting | no | no | `https://support.google.com/adsense/answer/16531962` |
| web interstitial | no, a vignette is the nearest thing | yes, a GPT managed out-of-page slot | no | `https://developers.google.com/publisher-tag/samples/display-web-interstitial-ad` |
| rewarded | no | yes, a GPT managed out-of-page slot, mobile-optimized pages only | no | `https://developers.google.com/publisher-tag/samples/display-rewarded-ad` |

- **Anchor and vignette are settings, not units.** Turning Auto ads on also lets Google place units the user did not choose. Say that before it is turned on. The AdSense route declares them so a page can ask, and the tag decides what appears.
- **Native is real on web, on both Google routes.** AdSense describes its in-feed and in-article units as its native ad units, and its guide for creating one asks publishers to name it "Native". Ad Manager serves native from a native ad unit and a native style. The gap a reader may have met is in a route or a package, never in the network.
- **App Open is an app format.** There is no web equivalent, no route here serves it, and it is not a missing feature to apologise for. If a user asks for it, say what it is and offer the formats this skill has.
- **Ezoic is placement-based.** The page asks for a placement id and Ezoic's engine decides the unit, its size and its layout, so the adapter declares `display` and claims no per-format control. Their own docs cover the placement API.
- **Amazon Publisher Services bids on display slots here.** Their SDK also lists instream and outstream video; this skill does not implement video, and that is this skill's limit, not the SDK's.

## The shapes

Name the shape before writing code. The answer space is three:

| Shape | In the site | What it costs |
|---|---|---|
| One route | one route file | the lightest build, one auction |
| One mediator, other networks inside it | the Ad Manager route, partners in Ad Manager, optionally APS bids | one tag, one consent path, one console, partners managed in Ad Manager |
| Separate routes for separate sites | one route per site | two code paths, two sets of IDs, and never both on one page |

- **Recommend the mediator when there is more than one network.** It is one GPT integration, one consent flow, one place where demand competes, and no partner code to keep current.
- **Two routes on one page is a defect, not a preference.** Two tags, two auctions and two consent paths on one page is how a publisher ends up explaining invalid traffic. The core throws on the second route, and `adsense_route.js` plus `admanager_route.js` in one build fails at import.
- **A house route and a mediator are not a pair.** A site on Ad Manager runs its own sponsors as line items inside Ad Manager. `house_route.js` is for a site with no mediator and no network account.
- **A wrapper is a second auction.** A client-side header bidding wrapper next to Ad Manager means two auctions on one request; Open Bidding exists so the site does not need one. If the user already runs a wrapper, say what it costs instead of adding a third.

## Networks that ship no code here, and why

| Network | Why no file | The route to offer |
|---|---|---|
| Criteo, Index Exchange, OpenX, PubMatic, Sovrn, TripleLift, Magnite, Media.net, Outbrain, Equativ, InMobi | they are demand partners that bid server-side into an ad server; a publisher does not paste their script | Open Bidding, through the Ad Manager route |
| Mediavine, Raptive | they take the ad stack over, they are invitation-based, and the site's own ad code becomes theirs | apply, then their integration replaces this code |
| Any network with no documented web tag and no Open Bidding path | nothing to write against today | say so, and offer the routes above |

- **The managed networks' doors move.** Journey by Mediavine lists a sessions-per-month floor, Raptive lists a pageviews-per-month floor, and both were read on the day this was written (`https://journeymv.com/getting-started-with-journey-by-mediavine/`, `https://help.raptive.com/hc/en-us/articles/360032840891-Who-is-eligible-for-Raptive`). Read the page again before quoting a number, and never quote one from here.
- **A partner needs its own contract.** Ad Manager connects to a bidding partner only when the publisher already has an agreement with that partner. Google says so on the Open Bidding page, and the plan says it to the user before any partner is named.

## A route whose own page says beta

Amazon's Web SDK documentation describes it as beta. It ships here with that word attached, in the plan, in the walkthrough and in `prerequisites.md`, and the alternative is named beside it: a direct line item in Ad Manager, or the same demand through Open Bidding. A beta integration is a choice the user makes with the fact in front of them, never a quiet default.

## Extending this skill with another network

The shape is fixed, and adding a network does not change it:

1. One file in `examples/`: a route with `formats`, `loadTag`, `define`, `show`, `refresh` and `destroy`, or a bid source with `loadTag` and `prepare`.
2. One entry in `prerequisites.md`: the account, the site or app registration, the ids, and the page each value comes from.
3. One row in the route table and one in the format matrix, each with its source.
4. One case in the smoke suite, and one line in the samples job so it is checked on every run.

No change to the core, no change to a page. If a network cannot be written that way, it is not supported yet and the plan says so.

## What no route changes

- **The skill guarantees code, not fill.** Whether an ad is served depends on the network's demand, the account's standing and the unit's age. Say it in the plan and in the walkthrough.
- A new unit can take minutes to an hour on AdSense, and longer on a line item.
- Each route needs its own account, its own site registration and its own ids, walked through in `prerequisites.md`.
- Consent is required before any request on every route. `consent.md` says what each one needs.
