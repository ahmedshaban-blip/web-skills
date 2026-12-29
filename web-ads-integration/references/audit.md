# Audit mode

Read this when: Step 0 answered audit mode.

## What it is

- It inspects an integration that already exists and verifies it. It never becomes an integration on its own.
- The site must already have ads. Run Discover first; if there is no ad code, say so and stop.
- Scope is the user's: one named page, several, or every page. Audit only what the user named, and say what you did not look at.
- **Per framework**: every case carries what it applies to. `spa` means React or Next.js, `mpa` means a plain multi-page site, `adsense` and `admanager` mean that route. A case that does not apply is reported as not run, never as a failure.
- **It never edits code.** It reports, then asks whether to fix. A fix is integration work: its own plan, its own approval, and the seven steps.

## The cases

Each case is reported on its own line. Case ids are stable, so a report can be compared with the next audit. Run `python3 scripts/preflight.py --root .` before the cases below: it answers the code side, one line per case in `no-show.md`, and the cases here are the browser side.
### 1. Script and units

| Id | Applies to | Case | How to check |
|---|---|---|---|
| S1 | all | The tag loads once | one script element per page, from the vendor's own domain |
| S2 | all | One push per unit | no second push for the same unit or element |
| S3 | all | IDs match the account | the client or network code matches the account the site belongs to |
| S4 | spa | No duplicate slot on one element | the console shows no slot already associated with that element |

### 2. Consent

| Id | Applies to | Case | How to check |
|---|---|---|---|
| C1 | all | A certified CMP is present | the CMP in use is on Google's certified list, or it is Google's own message |
| C2 | all | No request before consent | nothing goes out until the gate opens |
| C3 | all | Withdrawal is reachable | a visible control on every page that carries an ad |
| C4 | admanager | Purpose 1 for a web interstitial | the interstitial does not run without it |
| C5 | all | Age signals | child-directed and under-age signals set when the audience needs them |

### 3. Layout

| Id | Applies to | Case | How to check |
|---|---|---|---|
| L1 | all | Height reserved | the wrapper has a height before the tag runs |
| L2 | all | Nothing shifts | no layout shift when an ad fills or fails |
| L3 | all | Not over a control | no ad covers a button, a link or navigation |
| L4 | adsense | Anchor does not cover a control | the overlay clears the site's own controls |
| L5 | all | Blocked ads collapse | an ad blocker leaves no gap |

### 4. Routing and lifecycle

| Id | Applies to | Case | How to check |
|---|---|---|---|
| R1 | spa | Slots are destroyed on unmount | leaving a page frees its slots |
| R2 | spa | Development double mount is handled | define is idempotent, cleanup frees the slot |
| R3 | spa | No leak after navigation | navigate back and forth a few times and watch the console |
| R4 | all | Refresh respects a cap | no refresh faster than every 30 seconds, and inside the user's number |

### 5. Formats and rewards

| Id | Applies to | Case | How to check |
|---|---|---|---|
| F1 | all | The format is the one declared | the call matches the format on the page |
| F2 | admanager | The out-of-page slot is defined once | one define, null checked |
| F3 | admanager | The reward fires once | one granted event, guarded |
| F4 | admanager | The reader opts in | an opt-in screen before the rewarded ad |

### 6. Policy

| Id | Applies to | Case | How to check |
|---|---|---|---|
| Y1 | all | No ad on a page with no content | error, empty, maintenance and confirmation pages are clean |
| Y2 | all | No ad in a form or on a checkout | fields, submit button and payment steps are clean |
| Y3 | all | No incentivized clicks | nothing asks for a click, and no reward is paid for one |
| Y4 | all | Ad density | ads do not crowd the content on any page |
| Y5 | adsense | Auto ads is a decision, not a default | the user knows which pages it may place units on |

### 7. Readiness and versions

| Id | Applies to | Case | How to check |
|---|---|---|---|
| V1 | adsense | The site is approved | the Sites page shows "Ready" |
| V2 | all | ads.txt | the file is at the root and the publisher line is present |
| V3 | all | Versions, classified | each framework and vendor API read today, and every update classified as material or routine |
| V4 | admanager | A line item is live | an ad unit with no line item serves nothing, by design |

### 8. Failure and proof

| Id | Applies to | Case | How to check |
|---|---|---|---|
| X1 | all | Offline | the page works and the reader's action still runs |
| X2 | all | No endless spinner | nothing waits on an ad |
| X3 | all | No console error | no thrown error from the tag on any audited page |
| X4 | all | The proof is real | the vendor's own inspector was opened, not just the page loaded |

### 9. Networks and mediation

| Id | Applies to | Case | How to check |
|---|---|---|---|
| N1 | all | One route on the page | one ad tag family in the page source, not two |
| N2 | all | The format is one the route has | the call matches a format the route declares, and no format is faked with another |
| N3 | admanager | Partners are inside Ad Manager | no partner script in the page, and the partners appear in the network and in ads.txt |
| N4 | all | No second auction | no wrapper, no second network's tag, and no Ezoic next to GPT or AdSense |
| N5 | all | A beta or invitation-only product is named as such | the report says so where it applies |

### 10. Why nothing renders

| Id | Applies to | Case | How to check |
|---|---|---|---|
| W1 | all | An early request is queued, not dropped | a slot defined before the gate opens shows `queued` then `replayed` in the log |
| W2 | all | Every slot says why it did not render | `adsCore.diagnose()` has a line per slot, and a reason on the empty ones |
| W3 | all | A tag that never arrives is named | blocking the tag leaves `tag failed` in the log, not a silent page |
| W4 | spa | The slot rebuilds when the gate opens | the component subscribes to `onReady` instead of asking once on mount |
| W5 | admanager | An empty render is read from the tag | `slotRenderEnded` is listened to, and `isEmpty` is reported as empty |
| W6 | all | The pre-flight was run | its output is in the report, and every FAIL is fixed or named with why |

## Version updates

Case V3 is not a number comparison. Read the framework's current version from the project, and each vendor API from the vendor's own page, at audit time. Then classify:
- **Material**: a breaking change, a policy or consent requirement, a deprecation that affects this site, or a required migration.
- **Routine**: no material effect on this site.
- **Routine**: say plainly that it is not material, and offer it as an ordinary choice. **Material**: put the change inside the choice itself: what changes, and what happens if the user skips it. "There is a newer version" is not an acceptable choice.
- The decision is always the user's, and an audit never performs an update on its own.

## The report

One line per case, in the order above:

```text
C2 | PROBLEM | High | src/ads/slot.jsx:41 | a slot was requested before the CMP resolved
L1 | PASS
R1 | PASS | spa, not run on a plain HTML site
```

- `PASS` or `PROBLEM`, then the case id, then a severity for a problem, then `file:line`, then one sentence.
- Severity: **Critical** means no ad ever serves, a policy breach, invalid traffic, or a broken page. **High** means a format that does not work, a leak, or a layout shift on a page the user named. **Medium** means it works with a visible defect or a wrong placement. **Low** means style, naming or a missing note.
- End with the counts, the cases not run and why, and one question: fix these now? A yes starts integration work with a plan and approval. A no closes the audit.

## What an audit does not do

- It does not fix, refactor, reformat or "while I was there" anything.
- It does not ask for an intensity level: it reads which level the site behaves like and reports it, with the evidence (`intensity.md`).
- It does not audit a site with no ads.
- It does not claim a case passed from reading alone when the case needs a browser. Say "not run, needs a browser" instead of guessing.
- It does not run an `spa` case on a plain HTML site, or an `admanager` case on an AdSense site, and it does not report those as failures.
