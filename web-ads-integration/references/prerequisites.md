# Prerequisites: every value, where it comes from

Read this when: Step 4d, before any code is planned.

## How to use it

- Print the checklist for the route the user chose, in this order, and walk it with the user one item at a time.
- For each item: say what the value is, the exact page to open, and exactly what to paste back.
- **A missing value stops the step.** Ask for it and wait. Do not continue with a guess.
- **Never invent an ID and never leave a placeholder that looks real.** No zero-filled slot, no `YOUR_CLIENT`, no example network code. If the user has not supplied it, the plan is not ready.
- Record each value in the plan with the page it came from. These IDs are not secrets; a password or a code is, and is never collected in chat.

## AdSense

1. **The account.** `https://adsense.google.com`. Sign up or sign in. **Paste back**: that the account exists.
2. **Add the site.** Sites, then New site, then the bare domain with no path. The steps are on `https://support.google.com/adsense/answer/12169212`. **Paste back**: the exact site the user added.
3. **Connect and verify ownership.** AdSense offers the ad code, an ads.txt line, or a meta tag; the user picks one. Described on `https://support.google.com/adsense/answer/7584263`. **Paste back**: which method the user used.
4. **The review status.** The Sites page, and the status column, described on `https://support.google.com/adsense/answer/12131223`. The site must reach "Ready". A review usually takes a few days and can take two to four weeks; while it is pending the site does not serve and no code changes that. **Paste back**: the status the user sees.
5. **The publisher ID.** Account, Settings, Account information, on `https://support.google.com/adsense/answer/105516`. It looks like `pub-` and sixteen digits. **Paste back**: the publisher ID.
6. **One ad unit per placement.** Ads, By ad unit, Display ads, then a name and a shape, on `https://support.google.com/adsense/answer/9274025`. The unit's `data-ad-slot` is a ten digit number. **Paste back**: one slot ID per placement, with the placement named.
7. **The AdSense code.** The site-level snippet carrying the user's `client`, which also enables Auto ads, described on `https://support.google.com/adsense/answer/9274634`. It goes in the page head, once.
8. **ads.txt.** At the site root, one line: `google.com, <publisher ID without pub->, DIRECT, f08c47fec0942fa0`. Not mandatory, strongly recommended, and the guide is `https://support.google.com/adsense/answer/12171612`. **Paste back**: the URL where the file is live, and the line as published.
9. **A consent platform.** A Google-certified CMP for EEA, UK and Switzerland traffic, or the AdSense GDPR message. `https://support.google.com/adsense/answer/13554116`. **Paste back**: which one, or that those regions are out of scope.
10. **The policy centre.** Check it before the plan. A violation can block serving for the site. `https://support.google.com/adsense/answer/48182` and `https://support.google.com/publisherpolicies/answer/10502938`.

## Ad Manager

1. **The network.** `https://admanager.google.com`, an existing network or a new one. **Paste back**: that it exists.
2. **The network code.** Admin, then the network code, described on `https://support.google.com/admanager/answer/7674889`. It looks like a slash and eight digits. **Paste back**: the network code.
3. **One ad unit per placement.** Inventory, Ad units, New ad unit, on `https://support.google.com/admanager/answer/10477477`. Its code path is the network code plus the unit name. **Paste back**: one path per placement.
4. **A line item on each unit.** An ad unit with no line item returns nothing, so a slot that shows an empty box is the expected result, not a code bug. Start from `https://support.google.com/admanager` for the current trafficking steps. **Paste back**: that a line item is live, or that the user will traffic it later.
5. **The formats the user wants.** Web interstitial: `https://support.google.com/admanager/answer/9840201`. Rewarded for web: `https://support.google.com/admanager/answer/9116812`. Both need their own ad unit and their own line item.
6. **The GPT tag.** The library from `https://developers.google.com/publisher-tag/guides/get-started`. Only from Google's domain, and only once per page.
7. **Consent.** A certified CMP as above. A web interstitial needs consent for Purpose 1 of the TCF when the user runs the TCF.
8. **ads.txt.** The Ad Manager line for the user's network, at the site root, in the same file as any other authorized seller.

## What stops the plan

Any value above that the user has not supplied. The plan waits for it, or leaves that placement out and says so. There is no third option, and a placeholder is not one.
