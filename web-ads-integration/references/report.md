# The walkthrough

Read this when: Step 8 writes the summary the user reads.

## Rules

- One page. `file:line` for anything the user may want to open. No code blocks except a single call the user has to type themselves.
- Short sentences, in the language of the conversation. No score, no praise, no restating the plan. Field labels inside the text stay in that language too.
- Anything not implemented is listed as not implemented, in its own line, with the reason.

## The template

```markdown
## Ads: what changed
Route: <Ad Manager with <n> bidding partners | AdSense | Ezoic | house> (<account>, <network code or publisher ID>), checked <date>.
Framework: <React | Next.js app router | Next.js pages router | plain HTML> <version read today>.
Formats served: <the formats the route declares>. Not served by this route: <formats, with why>.
Implemented: <files>. Not implemented: <networks or formats, with why>.

| Format | Placement | Trigger | Cap |
|---|---|---|---|
| in-article | /blog/[slug] | always | none |

Files: <path:line> each, one line.
Consent: <CMP, regions, gate location, withdrawal control>.
Script: <which route loads which tag, once>.
Caps: <file:line>.
Verification: <pages checked, what the route's inspector showed, console messages>.
Left for you: <ad units, line items, partners, ads.txt, policy centre>.
```

## Lines the user always gets

- AdSense publishes no test ad units: the first real ad appears on an approved site, usually within an hour of the unit being created.
- A site review can take days and occasionally weeks, and no code change moves it.
- ads.txt at the site root is how buyers verify the inventory, and every bidding partner needs its own line.
- Test and debug settings are gone from the build, or still in it and why.
- Which networks or formats this route does not serve, so the user is not surprised later.
- The code is checked; the fill is not promised. The network decides whether an ad is served.
