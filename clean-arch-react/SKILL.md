---
name: clean-arch-react
description: React Clean Architecture execution. Use when the user has approved a Clean Architecture migration plan for a React project, or when another skill needs React-specific boundary rules after approval.
user-invocable: true
---

Before work, read [lessons.md](lessons.md), and `lessons.local.md` if it exists. Write every new lesson to `lessons.local.md`; the rules are in [LESSONS.md](../LESSONS.md).

**0. Lessons first.** Read `lessons.md` and `lessons.local.md` if it exists before anything else, and write every new lesson to `lessons.local.md` in the shape [LESSONS.md](../LESSONS.md) gives.

Executes approved React Clean Architecture refactors.

## Gate

Do not mutate code unless an approved markdown plan already exists.

Before editing, verify all of these:

- the repo is React, not Next.js-first
- an approval markdown file exists at `plans/<feature>-clean-arch.md` inside the project, committed with it
- the user explicitly approved that plan, which means a line in the plan reading `Approved by <owner> on <date>` and a message from that owner. An unattended run never approves its own plan: with nobody to answer, stop before editing and say which check is missing.
- the plan names React as the selected execution path

If any check fails, stop and report the exact check that failed. The router this skill used to defer to is not in this repository, so there is nothing to route to and no plan is invented here.

## React rules

Read the project's own rules first (`AGENTS.md`, `CLAUDE.md`, `docs/`): they win over the defaults below. The guardrails file this line used to point at is not in this repository.

Then enforce these stack-specific rules:

- UI components must not own API clients, storage drivers, or SDK calls.
- Domain logic must live outside component trees and outside styling concerns.
- Use cases or application services should coordinate user actions.
- Hooks may compose UI behavior, but must not become hidden infrastructure containers.
- Repository or gateway contracts belong inward, implementations outward.
- State libraries, HTTP clients, browser storage, and third-party adapters belong in outer layers.
- Avoid `shared/` or `utils/` as dumping grounds for mixed-layer code.
- Treat oversized React presentation files as seams that should usually be decomposed.
- Inspect all presentation-layer files, not just page or route-entry files. Do not skip files based on naming conventions.
- Apply tiered size thresholds: page or route-entry files above roughly 200 lines, ordinary component files above roughly 300 lines, counted as hand-written lines and not by eye: `grep -vE '^\s*$|^import ' <file> | wc -l`.
- Any file with multiple embedded local components should be flagged regardless of line count.
- If a page file is oversized, extract presentational subparts into a local `components/` folder.
- If an ordinary component file (not a page) is oversized, extract embedded components into separate files in the same directory or a subfolder named after the parent component.
- Keep the main page file responsible for composition, hook usage, state wiring, and calling extracted components.
- Do not move business rules or infrastructure calls into extracted components; keep them UI-focused unless the approved plan says otherwise.
- Execute decomposition for all files listed in the approved plan. Files the user excluded before approval must not be touched.

## Steps

### 1. Re-read the approved plan

Extract the target feature boundaries, dependency inversions, and file moves from the approved markdown.

Completion criterion: every planned seam to be changed in this pass is listed before editing.

### 2. Build inward contracts

Create or refine domain models, use cases, and repository or gateway interfaces first.

Completion criterion: every inward contract needed by the refactor exists before adapter rewiring.

### 3. Move adapters outward

Place fetch clients, storage access, analytics, and SDK integrations behind outward implementations.

Completion criterion: external side effects are reachable through inward-facing contracts.

### 4. Rewire UI

Make components and hooks call use cases, facades, or application services instead of raw integrations.

For every presentation file the approved plan identified for decomposition (pages, route entries, or ordinary components), split embedded UI sections into separate files. For pages, extract into a local `components/` folder. For ordinary component files, extract into the same directory or a subfolder named after the parent component. Preserve the original file as the composition layer.

Completion criterion: presentation no longer reaches directly into infrastructure in the changed scope.

### 5. Validate the seam

Check dependency direction and document any approved exception.

Also confirm that any changed page, route-entry, or component file remains thin enough to act mainly as composition after extraction, unless the approved plan documents an exception.

The check is two commands, not an impression:

```text
rg -n "fetch\(|localStorage|indexedDB|axios" src/features/<feature>/components
rg -n "from '\.\./data" src/features/<feature>/domain
```

Both must return nothing, or the line they return is a named exception in the plan.

Completion criterion: every changed dependency points inward or is named as an approved exception.

### 6. Verify the build, not only the shape

A refactor that satisfies the dependency direction and fails the compiler is not done. Run the project's own commands and report each result:

```text
npm run lint
npm run typecheck
npm test
npm run build
```

A `tsc` error counts against this skill as much as a boundary violation: the first pass of this skill on a real project moved every seam correctly and still failed `tsc` on a constructor parameter property the project's compiler settings forbid.

### 7. Report

One page: the plan path and who approved it, the seams moved with `path:line`, the two dependency commands and their output, the four verification commands and their results, and every file that grew or shrank with its line count.

