# Decisions: AdSense, Ad Manager, or both

Read this when: Step 4a starts, before you ask which formats the user wants.

## The question that decides the architecture

Ask one thing before the format list: does the user want the simple route, or full control?

- **AdSense** is the simple route: one script, units created in the AdSense account, Auto ads available, and Google decides which ad fills the space. Good for content sites, blogs, small tools.
- **Ad Manager** is the control route: GPT builds the request, the user defines every slot, sizes, targeting and line items, and can run house ads, direct deals and the web interstitial or rewarded formats. It also means the user has to traffic a line item, or the slot returns nothing.
- **Both** is real and common: AdSense for the open-auction in-page units, Ad Manager for the formats AdSense does not have. It is two routes and two sets of IDs, not one.

## The decision test

Any "yes" below points at Ad Manager:

1. The user wants the web interstitial or rewarded units.
2. The user wants direct deals, house ads or specific creatives in a specific slot.
3. The user needs per-slot sizes and targeting the user controls.
4. The user already has an Ad Manager network with line items.

Every "no", and no network yet, points at AdSense: it is faster to get serving and it needs no line items.

## What each route really covers

| Format | AdSense | Ad Manager |
|---|---|---|
| Display, in-feed, in-article | yes, a unit per placement | yes, a GPT slot |
| Multiplex (grid of native units) | yes | native slot, the user's own layout |
| Anchor, vignette, side rail | yes, through Auto ads | no, these are AdSense formats |
| Web interstitial | no | yes, GPT out-of-page slot |
| Rewarded | **no** | yes, GPT out-of-page slot |
| Video | limited | yes |

- **AdSense has no rewarded format.** If the user wants a reward for watching, the route is Ad Manager, and the reward is the user's to deliver.
- **AdSense has no test ad units and no documented test mode.** A `data-adtest` attribute circulates in forums and is not in Google's documentation; do not build a verification story on it. `verification.md` says what to do instead.
- **Auto ads is a setting, not code.** Turning it on places ads the user did not choose. Say that before it is turned on, and treat the pages it may touch as part of the placement proposal.

## What this skill ships, stated plainly

| Route | Today | What ships here |
|---|---|---|
| Google AdSense | official script and units | full adapter and working code |
| Google Ad Manager | official GPT library | full adapter and working code |
| Ezoic, Mediavine, Raptive | their own script and their own slots | plan only, **no implementation ships** |
| Amazon Publisher Services | their own tag | plan only, **no implementation ships** |
| A house ad server | the user's own endpoint | plan only, **no implementation ships** |

## The honest-scope rule

- If you are not writing the adapter for a network, say so in one line in the plan and in the walkthrough. Never list a network as supported because it is in a table.
- Never write adapter code against a vendor API you have not read today. A remembered method name is not reading it.
- When the user picks a network with no implementation here, the plan offers two routes: the AdSense or Ad Manager route for the formats they cover, or a new adapter the user approves as its own work.
- A community React wrapper is not Google's tag. Read what it wraps before you let it into the plan.
