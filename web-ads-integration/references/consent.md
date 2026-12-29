# Consent and regions

Read this when: Step 4e, or any step that turns the ad gate on.

## The rule

- **A Google-certified CMP is required** when serving personalized ads to readers in the EEA and the UK (since 16 January 2024) and in Switzerland (since 31 July 2024). The CMP has to integrate with the IAB Transparency and Consent Framework. Google publishes the requirement and the certified list at `https://support.google.com/adsense/answer/13554116`.
- **No ad request before consent resolves.** Not a request that fails quietly, and not a request that is cancelled later: nothing goes out.
- **Do not hand-roll a consent banner and call it compliant.** A custom dialog is not a certified CMP, and the requirement is about the CMP, not about the wording.
- **Do not detect the region in code.** The CMP decides what is required, per reader and per message configuration. Guessing a region is how a site shows nothing in one market or a form where it is not needed.

## What to use

- **AdSense or Ad Manager, no third-party CMP:** Google's own privacy and messaging product, with a GDPR message published for the regions served. It is the shortest route to compliant and it is free.
- **A third-party CMP:** the user picks one from Google's certified list. The integration is the CMP's script plus its callback; the site's code only reads the result.

## The order in code

1. The CMP loads and resolves, on every page view that can carry an ad.
2. Its callback sets the core's gate: `adsCore.setConsent(true)`.
3. Only then does the page define and request a slot.
4. On withdrawal, the gate closes and no new request goes out. Slots already on the page are left alone; do not rip live ads out mid-read.

GPT gives a clean way to hold the request: `googletag.setConfig({ disableInitialLoad: true })` before the service is enabled, then `refresh` once consent resolves. Google's own React sample uses exactly this pair. The AdSense snippet is requested by the tag itself, so the gate is the page's: no unit snippet and no `push` until consent resolves.

## Formats with their own consent conditions

- **Web interstitial:** it needs local storage, so on a TCF integration it needs consent for Purpose 1 before it can function. `https://support.google.com/admanager/answer/9840201`.
- **Rewarded:** the reader opts in to watch, which is its own consent moment on top of the regional one. The opt-in screen and the reward are theirs to build and deliver.
- **Personalized against non-personalized:** a reader who declines still gets non-personalized ads where the route allows it. Say that plainly instead of telling the user the site will show nothing.

## Age and child-directed sites

- A child-directed site is a policy gate first: `policy-gates.md`.
- Set the child-directed and under-age-of-consent signals on the request itself. The CMP's answer does not carry them to the ad request.
- A mixed audience needs the treatment per reader.

## Withdrawal

- Every page that carries an ad needs a visible way back into the CMP. A footer link that reopens it is enough.
- Consent is per reader and per browser, not per session. Do not ask again on every navigation.

## A gate that never opens

- The queue waits for the CMP's answer, so a CMP that never answers leaves every slot queued and the page empty. The report says `consent not resolved`, and that is a different fault from a CMP that answered no.
- The usual cause is the CMP's own script, blocked by the same extension or the same policy that would block the ad tag. Check the CMP's script in the network tab before the ad code.
- A CMP that answers no is a decision, not a fault: the gate stays shut, no request goes out, and the walkthrough says so.

## Testing consent

- Force the EEA path in the CMP's own debug or preview mode, once, and confirm no request leaves before the answer.
- Remove the forced setting before shipping. A debug region left in production is a defect, not a setting.
