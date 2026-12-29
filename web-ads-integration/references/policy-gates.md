# Policy gates before monetizing

Read this when: Step 4 starts, or the site targets children or a sensitive category.

These are gates, not advice. A gate that fails means the plan stops and the user hears why, before any ad code is written.

## Gate 1: audience

- Does the site target children, or is it likely to be read mostly by them? A child-directed site changes the ad content rating, the consent path and the formats allowed.
- Set the child-directed and under-age-of-consent signals on the request. Google's tag exposes setters for both; read the current reference for their names rather than trusting a remembered one.
- A mixed audience needs the treatment per reader, not per site.

## Gate 2: placement

- No ad that covers content, a control, or navigation the reader needs.
- No ad on a page with no content: error, not found, empty, maintenance, confirmation.
- No ad that looks like the site's own UI, a button, or a system dialog.
- No ad inside a form, between the last field and the submit button, or sticky over the submit button on a small viewport.
- No ad that shifts the content after it loads.
- No incentivized click. A reward is for viewing, and only in rewarded inventory.

## Gate 3: invalid traffic

- Never click a live ad, and never ask anyone to. This is the fastest way to lose an account.
- Test on a page where a click cannot earn: Ad Manager's own test network for a tag check, and the user's own units on the live site for everything else.
- A staging domain pointed at live units is how a publisher ends up explaining invalid traffic. Say so before the user tests that way.
- An ad blocker in the user's own browser is normal. It is not a defect to fix by hiding the slot.

## Gate 4: consent and privacy

- A Google-certified CMP where the regions require one, before the first request. See `consent.md`.
- The privacy policy names the networks in use, and the site's cookie notice matches what the tag actually stores.
- A way to withdraw consent, visible on every page that carries an ad.

## Gate 5: readiness

- The site is approved and shows "Ready" in AdSense, or the network has live line items in Ad Manager.
- ads.txt is published at the site root, or there is a stated decision not to.
- Ad units exist with the real publisher ID or network code, not a sample.
- A fresh unit can take minutes to an hour before it serves on AdSense, and a fresh line item can take longer. A first-hour empty slot is not a code bug.

## What to do with a failed gate

Say which gate failed, what it would take to pass, and stop. Do not implement around a policy gate, and do not soften the wording to keep the task moving.
