# Ad intensity: three levels

Read this when: Step 2, before placement discovery.

## Why the level comes first

The level decides how deep placement discovery goes and what the plan proposes. Asking after discovery forces a second analysis of the same pages and costs the tokens twice. So it is asked before the inventory is read.

## The three levels, and what each one costs

| Level | Revenue | Reader experience | Say it to the user like this |
|---|---|---|---|
| Intensive | highest | the price is paid here | "ads in more places, and the site feels like it" |
| Normal | balanced | balanced | "ads where they fit, without crowding the page" |
| Light | less | comfortable | "one or two ads at most, and the page stays calm" |

State the tradeoff, not just the name. A level picked without hearing the cost is a level that gets changed after the first build.

## What the level changes

Frequency, and nothing else.

| | Display | In-feed | In-article | Anchor | Vignette | Web interstitial | Rewarded |
|---|---|---|---|---|---|---|---|
| Intensive | most pages | every feed | every article | on | on | natural breaks | wherever something can be unlocked |
| Normal | primary pages | main feeds | long articles | on | off | rare, at a real break | where there is something to unlock |
| Light | one or two pages at most | the main feed only | none | off | off | none | only if the user asks |

- **Anchor, vignette and side rail are AdSense Auto ads formats.** Turning Auto ads on also lets Google place in-page units the user did not choose. Say that before it is turned on.
- **The web interstitial and rewarded are Ad Manager.** On AdSense the closest thing to an interstitial is a vignette, and it belongs to Auto ads.

## What no level changes

These hold at Intensive, Normal and Light, and are not negotiable:

- No ad request before consent resolves, in any region that requires consent.
- No ad on a page with no content: error, not found, empty state, maintenance, a thank-you or confirmation page.
- No ad inside a form, over a control, or between the last field and the submit button.
- No ad that shifts the layout: the slot reserves its height before the ad fills.
- No incentivized click. A reward is for viewing, and only in rewarded inventory.
- Legal and policy pages carry no ad at any level: a reader there is checking a fact.

A level raises frequency. It never lifts a safety rule.

## What "first visit" means on the web

First visit is the first page view of a session, before consent resolves and before the reader has read anything:

- No interstitial and no vignette on that first navigation.
- No ad may be requested before the consent gate opens.
- An onboarding or welcome flow gets no ad, at any level, for the same two reasons: there is nothing to interrupt yet, and consent has not resolved.

## Sign-in and sign-up

Intensive and Normal may carry a display unit on the sign-in and sign-up pages, and only when the page has room. The permission comes with conditions:

- Never inside the form, and never between the last field and the submit button.
- Never sticky over the submit button on a small viewport.
- Never covering the page's only control.
- Light keeps both pages ad-free, consistent with its one-or-two-pages rule.

## In an audit

Audit mode does not ask for a level. It reads what the site already does, names the level that behaviour matches, and reports it as an observation with the evidence: which pages carry a unit, whether Auto ads is on, where an interstitial or vignette fires, how many slots a page carries. If the behaviour sits between two levels, say which parts match which.
