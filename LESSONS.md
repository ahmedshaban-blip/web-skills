# Lessons

How a skill learns from a correction. Every skill folder carries a `lessons.md`;
this file is the protocol for all of them. Short rules, because they have to be
followed in the middle of work, not studied.

## What counts as a correction

A correction counts without anyone saying the word:

- the result was fixed after it was delivered;
- any objection or change request came back;
- a test or a CI run failed after the skill ran;
- the agent noticed its own output contradicts the evidence;
- the same mistake happened twice.

A change of preference is not a correction. When it is ambiguous which one it
was, ask one short question, then write.

## What an entry carries

One entry per correction, and every entry has all four:

- **what went wrong** - the observable failure, not the intention;
- **the fix** - what was done instead;
- **the cause class** - one of: the skill's rule was wrong / the thing it works
  on changed / the agent took a shortcut;
- **the trigger** - the situation that says the lesson applies.

A lesson tied to a version carries the version.

The shape, so the validator can read it:

```markdown
## 2026-12-29 - <where it happened>
- what went wrong: <the observable failure>
- the fix: <what was done instead>
- cause: <one of the three classes>
- trigger: <when this applies>
```

## Where a lesson is written

In the skill folder's `lessons.local.md`, because that is what the next run
reads and what belongs to the user. It is ignored by git, so a lesson stays on
the machine it was written on until the user decides otherwise. One source of
truth: a lesson that only exists in an installed copy is wiped by the next
install, which is why an update carries `lessons.local.md` over.

## Two files, and who writes which

`lessons.md` is the author's curated file. The skill never writes to it: it is
read on every run, and it holds the lessons that earned their place.

`lessons.local.md` is the user's own raw log. Every new lesson goes there, in
the skill folder, and the ignore rule keeps it out of every commit.

Promotion is the author's decision, never the agent's: a lesson becomes a
script, a test, a rule in `SKILL.md` or a line in a reference only when the
author promotes it. A lesson worth sharing is moved into `lessons.md`
deliberately, by the author, and never by the skill on its own.

## Promotion

A lesson that becomes permanent moves, in this order, and only as far as it has
to:

1. a script, if code can enforce it;
2. a test, if a test can catch it;
3. the `SKILL.md` body, only if it must apply on every run and cannot be code;
4. the reference file for the one situation it applies to.

A lesson that can be a test becomes a test immediately, so CI catches it and
nobody has to remember it.

Promotion is never automatic. At the cap the agent presents a structured list -
error, fix, destination - and the user approves all of it, picks some, or
rejects it; then the file is trimmed.

## The cap

`lessons.local.md` holds 30 lines of entries. Past that it is a backlog, not a
lesson file: present the list, get the decision, trim.

## Why a skill has no line cap

The 150-line cap is a rule for code in a project, not a rule for a skill. It came
into the skills by imitation, and it did harm: a file at its limit puts pressure
on the next edit, and the easiest edit is to delete a rule that looks redundant.

So there is no cap on `SKILL.md` or on a reference, and nothing fails on length.
Three things replace it:

- **Growth is by promotion, never by deletion.** When a `SKILL.md` grows, the
  detail moves into a reference and a pointer line stays behind, exactly as
  `## Promotion` says. A rule is deleted only because the rule was wrong.
- **A size notice, not a limit.** Past 150 lines the validator prints the line
  count and suggests promoting detail. It never fails, and it never fails under
  `--strict` either.
- **A removal must be declared.** The validator compares every `SKILL.md` with
  the base branch and fails when a rule line disappeared without an entry in
  `REMOVED-RULES.md`, which records where the rule went and why. A reworded rule
  is recognised when most of its words survive; below that it is declared.

## Reporting

Every lesson is reported to the user in one line, so it can be vetoed. A lesson
written and never mentioned is a rule the user never agreed to.

## What a skill never does

- It never rewrites its own rules in the middle of a run.
- It never deletes a rule the user wrote.
- It never generalises a lesson from one case.
