# Evidence, labels and the grade

Read this when a finding is about to be written, or a grade is about to be claimed.

## No evidence, no grade

A finding carries one of three, and nothing else counts:

- **a code location** - `file:line`, for anything read out of the source.
- **a measured value** - a contrast ratio, a pixel width, a millisecond, an axe node count.
- **a screenshot crop** - the path of the capture and the region in it.

A finding with none of the three is dropped before the report is written, and the count of dropped ones is reported (`findingsWithoutEvidence`) rather than hidden.

## Two labels, and what they mean

- **measured** - produced by a tool: the scan, the render checks, axe, the token audit, a performance trace.
- **judged** - a reading by the critic: the concept is generic, the hierarchy buries the job, the signature element is decoration.

A judged finding also carries a confidence: `high` when it follows from the brief in one step, `medium` when it needs an argument, `low` when it is a suspicion worth recording.

## The grade, and when it is an estimate

Grades are computed from findings by dimension, with fixed weights (P0 40, P1 15, P2 5), so the same findings always give the same grade. Every grade names its basis: the count and the weight behind it.

When more than half of the findings are judged rather than measured, the report sets `estimated: true` and the summary says so in one line. A report that is mostly judgement never presents its grade as a measurement.

## Calibration

`tests/fixtures/` holds three pages: `slop` (known tells), `clean` (none), `borderline` (exactly one). `tests/audit.test.mjs` grades all three and fails if a detector drifts, so the audit cannot quietly become stricter or looser between runs.

Add a fixture when a new rule is added: the rule gets a page that trips it and a page that does not.
