# Never touch the app's logic

The pre-flight cases are L1 (the app's own access pattern), L2 (an ad that throws cannot break the page) and L3 (the diff guard).

Read this when: Step 6 plans the files, Step 7 writes the connection point, or the user says the ads broke something.

## The rule

1. **The work is additive.** Ad code plus one connection point. No edit to flow, navigation, state, routing, request handling or business logic, and no change to what a button, a link or a form does.
2. **Use the app's own way of reaching things.** Read how the app already gets to its own objects and follow it exactly. Never introduce a provider, a dependency, a DI registration or a singleton the app does not already have.
3. **An ad never blocks the app.** A slot that is not ready, a request that throws, a tag that never loads: the app's own action completes and the ad is skipped silently. An ad is never on the critical path of a navigation, a save or a submit.
4. **No refactor, rename, reorder or cleanup outside the ad surface**, even when it looks wrong. Write it in the walkthrough and leave it alone.
5. **Proof, not promises.** The flow behaves identically with the ad removed, an ad failure changes no behaviour, and a change to any file outside the ad surface is a defect rather than a note.

## The case that produced it

A Flutter app kept its ad object on `AdCore.instance`. The integration wrote `context.read<AdCore>()`, assuming a registered provider. That threw before `Navigator.push`, so the result page never opened and the interstitial never showed, from one line. The web equivalent is the same mistake with different names: `useContext(AdContext)` where the app passes the object down, `useAds()` where the app already has a hook, or a `new AdClient()` where the app's client is created once and handed in.

- **Read first**: how does the app reach its own object on the page that carries the ad? A prop, a context it already created, a hook it already has, a module it already imports. Follow that.
- **Never create the second way.** Two ways to reach the same object is how an integration ends up with an unregistered provider, a second client, and a navigation that throws.
- If the app has no way to reach it, the connection point passes the ad placement as a prop or an argument. That is the one line the app is allowed to gain.

## The connection point

- One file outside the ad surface changes, and it changes by adding the mount, the call, or the prop. It removes nothing.
- The mount is wrapped so a throw cannot reach the app: the adapter and the page's own call site are inside a `try`, and the failure is a log line, not an exception in the flow.
- If the ad needs an action's result, the action runs first and the ad is asked afterwards. Never the other way round.

## The diff guard (case L3)

`python3 scripts/preflight.py --root . --diff-guard <base-ref>` reads `git diff --numstat` from that ref and reports every file outside the ad surface:

- **More than one file outside the ad surface** is a FAIL: that is more than a connection point, and it is case L3 in the pre-flight.
- **Any deletion outside the ad surface** is a FAIL: that is a refactor or a cleanup.
- **More than three added lines** in that one connection point is a FAIL: that is logic, not a mount.
- The ad surface is the ads directory, `ads.txt`, and the files this skill added. Everything else is the app.

## What the walkthrough says

- The one connection point, with its `file:line`.
- That the flow was exercised with the ads removed, and that an ad failure changed nothing.
- Anything the ad surface made you notice outside it, as a note, not as a change.
