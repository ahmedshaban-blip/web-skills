---
name: clean-arch-nextjs
description: Next.js Clean Architecture execution. Use when the user has approved a Clean Architecture migration plan for a Next.js project, or when another skill needs Next.js-specific client/server boundary rules after approval.
user-invocable: true
---

Before work, read [lessons.md](lessons.md), and `lessons.local.md` if it exists. Write every new lesson to `lessons.local.md`; the rules are in [LESSONS.md](../LESSONS.md).

**0. Lessons first.** Read `lessons.md` and `lessons.local.md` if it exists before anything else, and write every new lesson to `lessons.local.md` in the shape [LESSONS.md](../LESSONS.md) gives.

Executes approved Next.js Clean Architecture refactors.

## Gate

Do not mutate code unless an approved markdown plan already exists.

Before editing, verify all of these:

- the repo is Next.js
- an approval markdown file exists at `plans/<feature>-clean-arch.md` inside the project, committed with it
- the user explicitly approved that plan, which means a line in the plan reading `Approved by <owner> on <date>` and a message from that owner. An unattended run never approves its own plan: with nobody to answer, stop before editing and say which check is missing.
- the plan names Next.js as the selected execution path

If any check fails, stop and report the exact check that failed. The router this skill used to defer to is not in this repository, so there is nothing to route to and no plan is invented here.

## Next.js rules

Read the project's own rules first (`AGENTS.md`, `CLAUDE.md`, `docs/`): they win over the defaults below. The guardrails file this line used to point at is not in this repository.

Then enforce these stack-specific rules:

- Separate domain logic from route handlers, server actions, and UI.
- Keep request and response shaping in adapters, not in use cases.
- Prevent direct ORM, database, or transport leakage into pages, components, and client hooks.
- Distinguish server-only infrastructure from reusable application logic.
- Repository contracts belong inward, implementations outward.
- `app/` structure or route placement does not define the architecture by itself.
- Shared server utilities must not become cross-layer dumping grounds.
- Treat oversized Next.js presentation files as seams that should usually be decomposed.
- Inspect all presentation-layer files, not just route-entry files under `app/` or `pages/`. Do not skip files based on naming conventions.
- Apply tiered size thresholds: route-entry files above roughly 200 lines, ordinary component files above roughly 300 lines, counted as hand-written lines and not by eye: `grep -vE '^\s*$|^import ' <file> | wc -l`.
- Any file with multiple embedded local components should be flagged regardless of line count.
- If a route-entry file is oversized, extract presentational subparts into a local `components/` folder.
- If an ordinary component file (not a route entry) is oversized, extract embedded components into separate files in the same directory or a subfolder named after the parent component.
- Keep the main route-entry file responsible for composition, boundary wiring, and calling extracted components.
- Do not move business rules, transport shaping, or infrastructure calls into extracted components unless the approved plan names the exception.
- Execute decomposition for all files listed in the approved plan. Files the user excluded before approval must not be touched.

## Steps

### 1. Re-read the approved plan

Extract the target feature boundaries, dependency inversions, and file moves from the approved markdown.

Completion criterion: every planned seam to be changed in this pass is listed before editing.

### 2. Build inward contracts

Create or refine domain models, use cases, and repository interfaces first.

Completion criterion: every inward contract needed by the refactor exists before adapter rewiring.

### 3. Move adapters outward

Place route handlers, server actions, persistence adapters, external service clients, and serializers around the inner layers.

Completion criterion: transport and persistence depend inward through contracts.

### 4. Rewire server and client surfaces

Make pages, components, handlers, and actions call application-facing seams rather than raw infrastructure.

For every presentation file the approved plan identified for decomposition (route entries or ordinary components), split embedded UI sections into separate files. For route entries, extract into a local `components/` folder. For ordinary component files, extract into the same directory or a subfolder named after the parent component. Preserve the original file as the composition layer.

Completion criterion: presentation and transport surfaces no longer reach directly into infrastructure in the changed scope.

### 5. Validate the seam

Check dependency direction and document any approved exception.

Also confirm that any changed route-entry or component file remains thin enough to act mainly as composition after extraction, unless the approved plan documents an exception.

The check is three commands, not an impression:

```text
rg -n "from '.*(lib/db|lib/prisma|@/lib/db)|prisma\.|drizzle\(" app lib/domain lib/application
rg -n "fetch\(|axios" app --glob "**/*.tsx"
rg -l "use client" app | xargs rg -n "from '.*(lib/db|server-only|fs|node:)"
```

The first must return nothing outside the adapters, the second nothing inside a component that the plan did not name, and the third nothing at all: a `'use client'` file importing a server-only module is a build error waiting for the next refactor.

Completion criterion: every changed dependency points inward or is named as an approved exception.

### 6. Verify the build, not only the shape

In the App Router the compiler is not enough: a boundary mistake surfaces at `next build`, and a server-only import in a client file may not surface at all until it does. Run and report each:

```text
npx tsc --noEmit
npx next build
npm test
```

A build failure counts against this skill as much as a boundary violation. The first pass of its React sibling moved every seam correctly and still failed `tsc`, which is why this step exists here too.

### 7. Report

One page: the plan path and who approved it, the seams moved with `path:line`, the three boundary commands and their output, the three verification commands and their results, and every file that grew or shrank with its line count.

