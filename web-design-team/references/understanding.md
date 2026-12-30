# Step 0: understanding the product

Read this when a page is about to be evaluated or designed, before anything else.

Evaluation without a model of the product is taste with a score. Step 0 writes the model once, and every later stage reads that file instead of re-scanning the project.

## The one scan

One pass, and its output goes into the file:

```
rg -n "createBrowserRouter|<Route |app/.*page\.(tsx|jsx|vue|svelte)" src app pages 2>/dev/null
ls src/features/*/components src/components app 2>/dev/null
head -40 README.md package.json 2>/dev/null
ls src/core/theme tokens.ts src/styles 2>/dev/null
```

## The brief file

`.agent/design/<page>.md` opens with these fields, in this shape, because the audit runner parses them:

```markdown
- **Product type:** dashboard, storefront, marketing site, docs or internal tool
- **Domain:** what the business actually does, in one line
- **Users:** who arrives, on what device, in what state of mind
- **Job:** the one thing the page exists for, in the user's words
- **Identity:** what the product already looks like, and the one thing that makes it itself
- **Reference:** what "generic" is measured against: the brand's own material, a physical artefact, or a product the user named
- **Concept:** one line, from the Design Lead
```

A missing field blocks evaluation: `node scripts/audit.mjs --brief <file>` exits 2 and names the fields. That is deliberate. A grade without the brief is a grade of the auditor's taste.

## Rules

- Filled from the project and the user's words, never invented. If the user has not said, ask once, in one message, for all the missing fields together.
- The identity and the reference are what a generic page is measured against. A page that is right for its product and unlike the reference is a judgement to argue, not a rule broken.
- Written once per page. An edit updates the delta in the file, not the whole thing, and the file keeps the date of the change.
- Every later stage reads the file. No stage re-scans the project, which is where the token cost stays down.
- The Design Lead owns the concept line; nobody else edits it.
