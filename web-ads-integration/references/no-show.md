# Why an ad does not appear

Read this when: Step 8, before the walkthrough, in audit mode, or the moment the user says no ad appears.

## The golden rule, on the web

Google ships a test ad sample at `https://developers.google.com/publisher-tag/samples/display-test-ad`. Serve that page as it is, from the site's own domain, and read the console.

- **The test ad renders and the real one does not.** The integration is sound. The cause is demand, approval, ads.txt, a line item or targeting, and no code change fixes it.
- **The test ad does not render either.** The cause is in the integration: the tag, the ids, the consent gate, a CSP, an ad blocker or the page itself.

Sections A to G are that second list. Section C is the first.

## The log you always have

Every step writes a line to `window.__adsLog` with a reason, and `adsCore.diagnose()` prints one line per slot: the route, the gate, the tag, and the last thing that happened to it. **Zero lines is a finding**: the code never ran. Read the log before reading any code.

## A. Code and timing

| Id | What you see | What the code does | Check when it still happens | Source |
|---|---|---|---|---|
| A1 | no line in the log, and the box stays empty | a define or a show that arrives before the gate opens is kept on its slot and replayed, never dropped | does the page call `setConsent` at all, and does the CMP callback ever run | `https://support.google.com/adsense/answer/13554116` |
| A2 | the log shows a slot defined late and the box is still empty | `onReady` rebuilds every slot when the gate opens | is the adapter subscribed, or did it ask once and give up | `https://developers.google.com/publisher-tag/common_implementation_mistakes` |
| A3 | a show before the tag is ready, or a second ask on one slot | the core queues the show and requests a slot once | `already-requested` in the log: that is `refresh()`, not a second `show()` | `https://developers.google.com/publisher-tag/guides/learn-basics` |
| A4 | a rewarded ad that shows nothing and never grants | `showRewarded` and `showInterstitial` refuse a slot of another format | is the trigger calling its own format's method | `https://developers.google.com/publisher-tag/samples/display-rewarded-ad` |
| A5 | the first interstitial works, the second shows nothing | a spent out-of-page slot is rebuilt before the next show | is `spent` set on render end, and does the rebuild run | `https://developers.google.com/publisher-tag/reference` |
| A6 | a slot works once, then reports another slot on the same element | destroy is idempotent, and a destroyed queued slot never comes back | is the effect cleanup destroying, and is the element id reused | `https://developers.google.com/publisher-tag/common_implementation_mistakes` |
| A7 | the log says requested or filled, the page shows nothing | the room check refuses a slot with no width, a hidden ancestor or a detached element, and names it | measure the slot: width, a `display:none` ancestor, a clipped box | `https://support.google.com/adsense/answer/10858959` |
| A7b | the slot is in the page and cannot be seen | a hidden ancestor is refused before the request, and the pre-flight refuses `display:none` on a slot | the container's display and visibility | `https://support.google.com/adsense/answer/1354736` |
| A8 | the log says loaded, and there is no ad in it | `slotRenderEnded` reads `isEmpty`, so an empty slot is reported as empty | is the listener registered, and did it fire | `https://developers.google.com/publisher-tag/reference` |

## B. Ids and setup

| Id | What you see | What the code does | Check when it still happens | Source |
|---|---|---|---|---|
| B1 | a 4xx from the ad server, or no request at all | the core throws on a missing unit, and the pre-flight refuses a placeholder id | read the request's ad unit or client against the account | `https://support.google.com/admanager/answer/10358597` |
| B2 | one placement works, another does not | one unit per placement, and a missing one throws | is the unit the one the console shows for that placement | `https://support.google.com/admanager/answer/10477477` |
| B3 | the request goes out, the response is empty | nothing in the code can fix this | Ad Manager: is a line item live. AdSense: is the unit approved | `https://support.google.com/admanager/answer/1739296` |
| B4 | the console shows a slot error, or the slot is never listed | define throws without an element id, and never reuses an element | is the id unique, and does the element exist when the tag runs | `https://support.google.com/admanager/answer/9903080` |
| B5 | no tag request in the network tab at all | the route loads the tag from the vendor's domain only | is a copy of the tag served from the site, a mirror or a bundler alias | `https://developers.google.com/publisher-tag/common_implementation_mistakes` |
| B6 | nothing serves in a build that worked in development | no test switch ships, and the pre-flight refuses the known ones | is a debug parameter, a forced region or a console flag in the build | `https://support.google.com/adsense/answer/1354736` |
| B7 | a 403, or an account-level alert | nothing in the code can fix this | AdSense: the site is not Ready. Ad Manager: a policy or an account limit | `https://support.google.com/adsense/answer/16906718` |

## C. Demand and fill

| Id | What you see | What the code does | Check when it still happens | Source |
|---|---|---|---|---|
| C1 | an empty response with a 200, or a 204 | the log says the response was empty, not that the code failed | region, format, size, and the line item's targeting | `https://support.google.com/admanager/answer/1739296` |
| C2 | a new unit serves nothing for an hour | the walkthrough says so before the user tests | when the unit was created | `https://support.google.com/adsense/answer/9274025` |
| C3 | a 200 and a blank box | ads.txt is a pre-flight case and a walkthrough line | is the seller line at the root and readable by a crawler | `https://support.google.com/adsense/answer/12171612` |
| C4 | fill climbs over days | an expectation, not a fault | how long the site has been on the network | `https://support.google.com/adsense/answer/16906718` |
| C5 | some pages fill, others do not | an expectation | traffic and views on the pages that do not | `https://support.google.com/adsense/answer/16906718` |
| C6 | fill drops in January and climbs in November | an expectation | the month, and the account's own reporting | `https://support.google.com/adsense/answer/16906718` |

## D. Device and environment

| Id | What you see | What the code does | Check when it still happens | Source |
|---|---|---|---|---|
| D1 | `tag failed` in the report, `ERR_BLOCKED_BY_CLIENT` in the console | the tag carries an error handler, so a blocked tag is a named reason | a clean profile, another network, no extension | `https://support.google.com/adsense/answer/10858959` |
| D2 | requests go out and nothing fills | nothing in the code | is a VPN on, and does the region have demand | `https://support.google.com/admanager/answer/10358597` |
| D3 | it works in one browser and not another | nothing in the code | a clean profile, private mode, the site's own storage rules | `https://support.google.com/admanager/answer/10358597` |
| D4 | certificate errors, and no ad request | nothing in the code | the device clock | `https://support.google.com/chrome/answer/6098869` |
| D5 | the page works and no request goes out | the tag fails, the page carries on, the reader's action still runs | is the device actually online | `https://support.google.com/admanager/answer/10358597` |

## E. Consent and compliance

| Id | What you see | What the code does | Check when it still happens | Source |
|---|---|---|---|---|
| E1 | `queued` forever, and no request | the gate opens only from the CMP's answer | is the CMP certified for the region, and does its callback run | `https://support.google.com/adsense/answer/13554116` |
| E2 | requests go out, and demand is thin in the EEA | nothing in the code: a decline is non-personalized at best | what the CMP sent, and whether the vendors are on its list | `https://support.google.com/adsense/answer/13554116` |
| E3 | `consent not resolved` in the report | the queue waits and says so instead of leaving an empty box | is the CMP's own script blocked or slow | `https://support.google.com/adsense/answer/13554116` |
| E4 | limited demand, or a policy warning | the age signals go on the request, not on the CMP's answer | is the audience mixed | `https://support.google.com/adsense/answer/3248194` |
| E5 | a 403, or serving limited | nothing in the code | the policy centre, regulatory issues, advertiser preferences | `https://support.google.com/adsense/answer/16906718` |

## F. Route-specific

| Id | What you see | What the code does | Check when it still happens | Source |
|---|---|---|---|---|
| F1 | AdSense: one unit fills, another does not | one push per unit, and the unit element carries the client and the slot | is the code the one the console generated, unedited and complete | `https://support.google.com/adsense/answer/9189018` |
| F2 | Ad Manager: some slots never request | define, then enable, then display, and every defined slot displayed | the console's "defineSlot without a display" warning, and the request's slot limit | `https://support.google.com/admanager/answer/9903080` |
| F3 | Ezoic: the debugger lists unused placeholders | the privacy scripts load first and in order, and the placeholder id is Ezoic's | is a tag manager moving the scripts, or the placeholder missing from the request | `https://docs.ezoic.com/docs/ezoicads/troubleshooting/` |
| F4 | APS: bids never appear on the slot | a bid needs a size per slot and an ads.txt line | is the size on the element, and is the account id the one APS issued | `https://master.d2q58h0bpcykiz.amplifyapp.com/display.html` |
| F5 | the house slot stays empty | the endpoint answers JSON, and an empty answer collapses the slot | what the endpoint returned | `prerequisites.md` |

## G. Platform and page

| Id | What you see | What the code does | Check when it still happens | Source |
|---|---|---|---|---|
| G1 | no tag request, and a CSP violation in the console | the route enables cross-domain rendering when the site sets a CSP | Google supports strict CSP only, with a nonce on every script | `https://developers.google.com/publisher-tag/guides/content-security-policy` |
| G2 | nothing runs inside the frame | the pre-flight refuses a sandboxed frame around ad code | why the page is framed at all | `https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/iframe` |
| G3 | an old build serves, with no ad code in it | nothing in the code | the service worker's cache, and the build the page actually loaded | `https://developer.mozilla.org/en-US/docs/Web/API/Service_Worker_API` |
| G4 | the ad code is not in the page source | the code ships in the site, not in a tag manager that may never fire | view source: is the slot element there | `https://support.google.com/adsense/answer/9189018` |
| G5 | two tags in the source, and invalid traffic warnings | one route per page, and the core throws on the second | is a wrapper or a second network's tag on the page | `https://support.google.com/admanager/answer/9903080` |
| G6 | the slot is in the page and invisible | the room check names a hidden ancestor or a detached element | the container's display and visibility, and whether a framework replaced the node | `https://support.google.com/adsense/answer/1354736` |

## The diagnosis table

| Symptom | Most likely | Start at |
|---|---|---|
| no line in the log at all | the code never ran | A1, A2 |
| `tag failed` in the report | a blocker, a DNS filter, a CSP | D1, G1 |
| `queued` and never replayed | the gate never opened | A1, E1, E3 |
| `requested`, and nothing visible | no room, or an empty response | A7, G6, C1 |
| `empty` from the tag | demand, targeting, a line item | C1, B3, C3 |
| it works once and then never | a spent slot, or a leaked one | A5, A6 |
| the reward never fires | the wrong format's method | A4 |
| test ads render, real ones do not | demand, approval, ads.txt | C1 to C6, B7 |
| every slot empty in one browser only | an extension or a profile | D1, D3 |

## What the code cannot fix

- Fill, approval, a policy decision, an account limit, a region's demand. Say which one it is, and say that the code is not the cause.
- The skill guarantees code, not fill.

## Running the pre-flight

`python3 scripts/preflight.py --root .` prints one line per case, in the audit's format: a FAIL is a cause still open in the code, a WARN is a check the code cannot settle alone, and `not run` means the case does not apply to this site. Run it before the walkthrough and in audit mode. It cannot see the account, so B3, B7, C1 to C6 and E2 stay human checks.
