# Removed skill rules

Skills carry no line cap, so a rule leaves a `SKILL.md` only because the rule was
wrong, never because the file was full. Growth is by promotion: the detail moves
into a reference and a pointer line stays behind.

This file is where a rule that leaves a `SKILL.md` is declared.
`tools/validate-lessons.mjs` compares every `SKILL.md` with its version on the
base branch and fails on a rule that disappeared without an entry here.

## What counts as a rule

A list item (`* `, `- `, `1. `) or a table row. Headings, prose and fenced code
are structure and are not compared.

A rule that is only reworded is still the same rule and needs no entry: the check
recognises it when at least 70% of its words survive in one line of the new file.
Below that, declare it.

## Format

| Skill | Rule that left | Where it went | Why | Date |
| --- | --- | --- | --- | --- |
| `skill-name` | the old line, enough of it to identify | `references/file.md` when it moved, or `reworded: <old> -> <new>` | one short reason | YYYY-MM-DD |

## Declarations

| Skill | Rule that left | Where it went | Why | Date |
| --- | --- | --- | --- | --- |
