# The walkthrough

Read this when: Step 7 writes the summary the user reads.

## Rules

- One page. `file:line` for anything the user may want to open. No code blocks except a single call the user has to type themselves.
- Short sentences. No score, no praise, no restating the plan.
- Anything not implemented is listed as not implemented, in its own line.

## The template

```markdown
## Ads: what changed
Route: <AdSense | Ad Manager> (<account>, <publisher ID or network code>), checked <date>.
Framework: <React | Next.js app router | Next.js pages router | plain HTML> <version read today>.
Implemented: <formats>. Not implemented: <formats or networks, with why>.

| Format | Placement | Trigger | Cap |
|---|---|---|---|
| in-article | /blog/[slug] | always | none |

Files: <path:line> each, one line.
Consent: <CMP, regions, gate location, withdrawal control>.
Script: <where the tag loads, once>.
Caps: <file:line>.
Verification: <pages checked, what the vendor inspector showed, console messages>.
Left for you: <ad units, line items, ads.txt, policy centre>.
```

## Lines the user always gets

- AdSense publishes no test ad units: the first real ad appears on an approved site, usually within an hour of the unit being created.
- A site review can take days and occasionally weeks, and no code change moves it.
- ads.txt at the site root is how buyers verify the inventory.
- Test and debug settings are gone from the build, or still in it and why.
- Which networks or formats are only planned here, so the user is not surprised later.
