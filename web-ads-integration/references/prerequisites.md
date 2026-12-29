# Prerequisites: every value, where it comes from

Read this when: Step 5d, before any code is planned.

## How to use it

- Print the checklist for the route the user chose, in this order, and walk it with the user one item at a time.
- For each item: say what the value is, the exact page to open, and exactly what to paste back.
- **A missing value stops the step.** Ask for it and wait. Do not continue with a guess.
- **Never invent an ID and never leave a placeholder that looks real.** No zero-filled slot, no `YOUR_CLIENT`, no example network code.
- Record each value in the plan with the page it came from. These IDs are not secrets; a password or a code is, and is never collected in chat.

## AdSense

1. **The account**, at `https://adsense.google.com`. **Paste back**: that the account exists.
2. **Add the site**: Sites, New site, the bare domain with no path, per `https://support.google.com/adsense/answer/12169212`. **Paste back**: the exact site added.
3. **Verify ownership**: the ad code, an ads.txt line or a meta tag, the user's pick, per `https://support.google.com/adsense/answer/7584263`. **Paste back**: which method.
4. **The review status**: the Sites page, per `https://support.google.com/adsense/answer/12131223`. The site must reach "Ready"; a review usually takes days and can take two to four weeks, and no code change moves it. **Paste back**: the status the user sees.
5. **The publisher ID**: Account, Settings, Account information, `https://support.google.com/adsense/answer/105516`. It starts with `pub-`. **Paste back**: the ID.
6. **One unit per placement**: Ads, By ad unit, then the type (display, in-feed, in-article, multiplex), per `https://support.google.com/adsense/answer/9274025`. **Paste back**: one `data-ad-slot` value per placement, with the placement named.
7. **The ad code**: the site-level snippet carrying the user's client, `https://support.google.com/adsense/answer/9274634`. **Paste back**: nothing, the client in item 5 is what the code needs.
8. **ads.txt**: at the site root, one line per authorized seller, `https://support.google.com/adsense/answer/12171612`. **Paste back**: the URL where the file is live.
9. **A consent platform**: a Google-certified CMP for EEA, UK and Switzerland traffic, `https://support.google.com/adsense/answer/13554116`. **Paste back**: which one, or that those regions are out of scope.
10. **The policy centre**: check it before the plan, `https://support.google.com/adsense/answer/48182`. **Paste back**: that it was checked.

## Ad Manager

1. **The network**, at `https://admanager.google.com`. **Paste back**: that it exists.
2. **The network code**: Admin, then the network code, `https://support.google.com/admanager/answer/7674889`. It is a slash and eight digits. **Paste back**: the network code.
3. **One ad unit per placement**: Inventory, Ad units, New ad unit, `https://support.google.com/admanager/answer/10477477`. **Paste back**: one code path per placement.
4. **A native ad unit and a native style** for every native placement: the unit and the style must both use the fluid size, `https://support.google.com/admanager/answer/9178980`. **Paste back**: the unit path and that the style exists.
5. **A line item on each unit.** An ad unit with no line item returns nothing, so an empty box is the expected result, not a code bug. **Paste back**: that a line item is live, or that the user will traffic it later.
6. **The formats the user wants.** Web interstitial: `https://support.google.com/admanager/answer/9840201`. Rewarded for web: `https://support.google.com/admanager/answer/9116812`. Each needs its own ad unit and its own line item.
7. **The GPT tag**, from `https://developers.google.com/publisher-tag/guides/get-started`. Only from Google's domain, and only once per page.
8. **Consent**: a certified CMP as above, and Purpose 1 of the TCF for a web interstitial.
9. **ads.txt**: the Ad Manager line for the user's network, at the site root, in the same file as any other authorized seller.
10. **A Content-Security-Policy, if the site sets one**: `Content-Security-Policy` in `next.config`, `vercel.json`, `_headers`, `netlify.toml` or the server. **Paste back**: yes or no. A yes means the route sets `csp: true` in `CONFIG.route`, which turns on the cross-domain rendering a CSP needs.

## Ad Manager with bidding partners

1. **The partner agreement**: the publisher's own contract with each partner, before Ad Manager can connect to it, `https://support.google.com/admanager/answer/7128453`. **Paste back**: which partners have a contract.
2. **Each partner added as a yield partner**, from that partner's own onboarding page. **Paste back**: the partners that now appear in Ad Manager.
3. **A yield group** holding the bidding partners for the placements they serve. **Paste back**: the group name and which ad units it covers.
4. **Each partner's ads.txt line**, in the same root file. **Paste back**: the lines as published, or the URL of the file.
5. **The CMP's vendor list**, with every partner on it. **Paste back**: that the partners are listed.

## Amazon Publisher Services

1. **The APS account**, from `https://aps.amazon.com/`. Their Web SDK documentation describes the SDK as beta, and the plan says that word to the user. **Paste back**: that the account exists.
2. **The publisher account id**, the value the SDK loads its config with, per `https://master.d2q58h0bpcykiz.amplifyapp.com/getting-started.html`. **Paste back**: the account id.
3. **The slot sizes**, because APS bids per size: the width and height of each slot the adapter will bid on, set on the element as `data-aps-sizes`. **Paste back**: one size per placement.
4. **The Ad Manager route**, because APS bids into GPT slots and is not a route of its own. **Paste back**: nothing, it is the route from the checklist above.

## Ezoic

1. **The account and the site**, at `https://www.ezoic.com/`, then Integrate Your Site. Their JavaScript integration is the one their docs recommend, `https://docs.ezoic.com/docs/ezoicads/integration/`. **Paste back**: that the site is added.
2. **The site id** the header script carries. **Paste back**: the id.
3. **One placement per ad spot**, created in the dashboard, per `https://docs.ezoic.com/docs/ezoicads/implementation/`. The placement id is the number the placeholder uses. **Paste back**: one placement id per placement.
4. **ads.txt**, managed from their dashboard. **Paste back**: the URL where the file is live.
5. **The privacy scripts left where they are.** Ezoic requires them first, and a tag manager or a caching plugin that moves them breaks the consent order. **Paste back**: that nothing defers or reorders them.

## A house ad server

1. **The endpoint**: a URL on the site's own domain that answers with one creative as JSON, `{href, src, alt}`, or an empty object when there is no fill. **Paste back**: the URL.
2. **One creative per placement**, from the site's own sponsors, with the click target and the image. **Paste back**: which placements have a sponsor.
3. **The label**: a house ad is an ad, so it carries the site's own disclosure. **Paste back**: where that disclosure sits.

## What stops the plan

Any value above that the user has not supplied. The plan waits for it, or leaves that placement out and says so. There is no third option, and a placeholder is not one.
