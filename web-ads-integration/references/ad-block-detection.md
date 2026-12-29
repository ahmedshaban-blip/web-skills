# Ad blockers on the web

Read this when a slot never fills, when a reader says no ad ever appears, or when the user asks whether the site may gate on a blocker. It holds three things: how detection actually works, why it is weaker than it looks, and which policies allow acting on it. Cite this file instead of re-deriving it.

## The three techniques

1. **Bait element.** Insert an element whose class or id a filter list targets, then read its height, its display value or its client rect a tick later. Cheap, synchronous, and the most spoofable: a blocker that hides it cosmetically produces a positive, and a blocker that leaves it alone produces a negative even when it blocks every real ad request.
2. **Script onerror.** Create a script element pointing at a known ad URL and treat its error event as blocked. It reports a network-level block only, and a cached or rewritten response defeats it.
3. **Fetch probe.** Request a known ad host and treat a thrown fetch or a rejected promise as blocked. This is the technique that a blocker can answer with a fake success.

Every one of them has to run after mount, in the browser. A server render cannot see a blocker, so a decision taken during SSR is a decision taken on nothing: React and Next.js decide in an effect, and plain HTML decides in the module script.

## Why two agreeing techniques, and still only a hint

- uBlock Origin ships scriptlets that answer these probes for the page: `no-fetch-if` can return a replacement value, so a probe that should fail succeeds, and `no-xhr-if` returns an empty response. Its resource library documents both: [uBO resources](https://github.com/gorhill/uBlock/wiki/Resources-Library).
- Brave ships its own scriptlet resources for its blocking engine, so the same countermeasures exist there: [brave/adblock-resources](https://github.com/brave/adblock-resources).
- Readers report blocker detection on sites with the blocker off, which is the false positive in the wild: [Brave community](https://community.brave.app/t/ad-blocker-detected-even-with-shields-down/489396).
- Measurement work on detectors and their error rates: [a first look at ad-block detection](https://arxiv.org/abs/1605.05841), [adblocking and counter-blocking](https://arxiv.org/html/1605.05077v2).

The false positives to expect, all indistinguishable from a blocker: the reader is offline or on a captive portal, a corporate or school proxy filters the request, the ad host does not serve that region, the ad host is down, the reader runs a tracker-only blocker, or the browser is in a strict privacy mode.

So the web rule is stricter than the mobile one: two techniques must agree, the decision is taken after mount, and the default policy is the notice, not the gate.

## The four policies, asked once at setup

Ask which policy the user wants, state the default and its reason, and record it in the plan. Never choose one silently.

1. **Log and continue.** Console-only logging, no visible change.
2. **Non-blocking notice.** A line in the site's own voice, dismissible, the page always works.
3. **Gate the exact action the ad appears after.** The default on mobile, not here.
4. **Block the site at a gate screen with retry.** The strongest, and the one to argue against.

Default 2 on web, and say why: a blocker can return a fake successful response, so the web signal is weaker than the mobile one.

Ask three more, each with a default:

- **Which action is gated**: the one whose result is saved or sent, never one that only opens a view.
- **Notice frequency**: every time, once per session, or once per day. Default every time.
- **Retry**: two automatic attempts after the blocker clears, plus a manual button. Default yes.

## What the policy says

- Play's line is written for apps, and it is the clearest statement of the shape Google allows: "Your app cannot force a user to click an ad or submit personal information for advertising purposes before they can fully use an app": [Play Ads](https://support.google.com/googleplay/android-developer/answer/9857753).
- Google's own web answer to blockers is a message that asks, with an alternative beside it, and it is offered for sites rather than apps: [ad blocking recovery messages](https://support.google.com/admanager/answer/10954990). That is the sanctioned shape: ask, offer a choice, never block silently.
- On the publisher side, an ad is never a condition of use in Google's policies, and no Google policy grants a publisher the right to lock a reader out over a blocker.

State this before delivery: gating a core action reads against the Play line above, and the shape Google sanctions is asking with an alternative, or gating an opt-in rewarded unit.

## The gate the code builds

- Detection is one module, with the three probes injected so the rule is testable: `examples/ads_block_detect.js`.
- Two techniques must agree. One is a hint, and a hint never gates.
- A probe that throws or times out is unobserved, not blocked, and a thrown detector is not a verdict.
- The verdict is cached for about forty five seconds, and each probe has a timeout of about three seconds.
- Nothing is decided during SSR, and nothing blocks the page under policies 1 and 2.

## Where the evidence is thin

- No vendor publishes a false-positive rate for these techniques, and the measurement work above is old and desktop.
- No Google text addresses site-level blocking of blocker users either way; the reading here is from the Play line and the recovery-message product, and the skill says so instead of quoting a rule that does not exist.

## Sources

- [uBlock Origin resources](https://github.com/gorhill/uBlock/wiki/Resources-Library)
- [brave/adblock-resources](https://github.com/brave/adblock-resources)
- [Brave community report](https://community.brave.app/t/ad-blocker-detected-even-with-shields-down/489396)
- [A first look at ad-block detection](https://arxiv.org/abs/1605.05841)
- [Adblocking and counter-blocking](https://arxiv.org/html/1605.05077v2)
- [Play Ads policy](https://support.google.com/googleplay/android-developer/answer/9857753)
- [Ad blocking recovery messages](https://support.google.com/admanager/answer/10954990)
