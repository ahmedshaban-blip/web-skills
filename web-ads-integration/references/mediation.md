# Ad Manager with Open Bidding: several networks, one tag

Read this when: Step 2 chose the mediator, or Step 7 wires the partners.

## What ships

- `examples/admanager_route.js` and nothing else for the partners. Google's own description of Open Bidding is the reason: it invites third-party supply-side platforms to compete for the inventory in one auction, and it uses the existing Google tag with no additional technical integration.
- `examples/aps_bids.js` only when the user has an Amazon Publisher Services account, because APS bids beside GPT rather than inside it.
- No partner script, no partner key, no partner initialization in the site's code. The work is the contract, the yield group, the ads.txt line and the reporting.

## Order of work

1. **The Ad Manager network.** The route file is already there from Step 7; the network code and the ad units come from `prerequisites.md`.
2. **The partner contract.** The publisher must already have an agreement with each bidding partner before Ad Manager can connect to it. Google states this plainly, and the plan says it to the user before a partner is named.
3. **The partner, added as a yield partner.** In Ad Manager, the partner is added once, from their own onboarding page.
4. **A yield group per placement shape.** Bidding partners go in one group, so reporting stays readable and the floors are set once.
5. **The ads.txt lines.** Each partner has its own authorized-seller line. A missing line loses that partner's demand, and the file is checked in the walkthrough.
6. **Consent.** The certified CMP passes the TCF string to the tag; a partner that is not covered by the CMP's vendor list does not get a lawful bid. `consent.md`.
7. **Protections.** Blocking rules do not apply to bidding partners by default. If the user needs them to, the creative filter is a setting on the partner, and the plan says so.
8. **Verify.** Open the Publisher Console, read which line items competed, and check the partner's own reporting against Ad Manager's.

## What the site's code looks like

- One `loadTag`, one `define` per placement, one `show`. There is no per-partner call anywhere in the page.
- `disableInitialLoad` plus a `refresh` once consent resolves is the hold-back pair in `consent.md`; it is also what lets a bid attach before the single request goes out.
- A bid source registered with `useBids` is prepared between `display` and the request. That is the order Amazon's guide uses for APS, and it composes with the hold-back pair.

## Bidding, a waterfall, and a wrapper

- **Open Bidding is server-side.** Partners are called by Ad Manager at the same time, so the page carries no partner latency and no partner code to break.
- **A client-side wrapper is a different animal.** It runs its own auction in the browser and then hands the winner to GPT. That is a second auction on the same request, and the page carries the wrapper's weight. If the user already runs one, name what it costs; do not add it as a third path.
- **A waterfall is not available on web the way it is on mobile.** There is no code-level fallback chain here: a second tag on the page is a second auction, not a fallback.

## What can go wrong

- **A partner configured but never bidding:** the yield group is missing the partner, or the partner's own account is not live.
- **Bids arriving but no ad:** the ad unit is not the one the partner was told about, or the line item does not cover the size.
- **Reporting that does not match:** the partner is bidding on a different ad unit than the one the site requests.
- **Consent that does not reach the partner:** the CMP's vendor list does not include it, so its bid is not lawful and is dropped.
- **A second route on the same site:** Ezoic or a wrapper next to Ad Manager means two auctions, and the core refuses the second route by design.
