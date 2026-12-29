# The report, and the approval that follows it

Read this when: Step 4 writes the report, or optimize mode reports a delta.

## Two layers

Layer one is the page the person reads: a verdict, at most three findings, the question. Layer two is the appendix: every finding with its raw evidence, every case, every id, the counts. Layer two is opened only on request, and layer one never sends them there to understand what is wrong.

## Layer one: the shape

```text
<the verdict: one sentence, how bad it is and where the real problem is>

1. <label: the moment> <what they will feel, in one line>
   <label: the reason> <why it happens, in one line>
   <label: the fix> <the change that removes it, in one line>

2. <the same three lines>

3. <the same three lines>

<one line when there are more findings: how many, and that they are in the appendix>

<the question>
```

- **The verdict is the first line, and it is one sentence.** How bad it is, and the one thing that is really costing them. No preamble, no method, no "I measured".
- **Three findings at most**, heaviest first, ordered by impact. Nine findings is not a longer report, it is a worse one: the rest wait in the appendix, and the line after the three says how many are there.
- **Three lines per finding**: the moment, the reason, the fix. No fourth line, no blank line inside a finding, no sub-points.
- **The labels are the conversation's, not this file's.** Three short plain words, the same three on every finding, in the language the conversation is in. In English they read like "What you feel", "Why", "The fix". The five field names below are this skill's record vocabulary and never appear on the page, so a report written in another language carries none of these English words.
- **No case id, no metric name, no file path, no raw number in layer one.** The proof is the appendix's job.

## The three lines

1. **The moment**: something specific that happens to them, with the trigger that produces it: the first open on their phone, the tap on a product, the first scroll, the third hour in the dashboard. If they cannot picture themselves hitting it, it is not written yet.
2. **The reason**: what happens inside, in the words they would use. One cause, not a list of causes. Where the cause needs a number, that number becomes the effect they feel.
3. **The fix**: one line, the change that removes the cause. Not the steps, not a task list.

## A number becomes an effect

A number they did not ask for is a number they cannot use. The raw figure stays in the appendix; layer one carries what it does to them. The sentences here are English because this file is English; the report you write uses the conversation's language.

| The measurement | What they read instead |
|---|---|
| long tasks and blocking time on load | the page freezes for about half a second when you tap |
| bytes the first view downloads against what it shows | the page downloads three times what it displays |
| unused share of the stylesheet | most of the stylesheet is never used and it still delays the first paint |
| frame times during the first scroll | the first scroll stutters |
| requests fired by one screen | one screen asks the network for dozens of things to show a handful |

## Layer two: the appendix

At the end of the report under its own heading, or a separate file the report names. Three parts, in this order:

1. **Every finding with its five data points**, in this order: Symptom, You will notice, Cause, Location, Evidence. Here the numbers are raw: the trace, the panel, the throttle, the file and line, the case id.
2. **The case list**: one line per case, `id | PASS or PROBLEM | severity | location`, so the next audit compares with this one line by line.
3. **The counts**: how many cases were checked, how many problems, how many passed, how many were not run and why.

A table is fine and a short block per finding is fine. What the appendix never is: a second report that repeats layer one.

## Not proven

One or two sentences at the end of the appendix, in the conversation's language: what could not be established, and what would establish it. Not a list of ids, not a code list.

## Severity

One word, in the case list, never in layer one:

- **Critical**: a page that does not load, a crash, a tab that runs out of memory, a request storm that costs the user money.
- **High**: a wait or a stutter they will notice on the route they use most, or a defect that grows worse over a session.
- **Medium**: noticeable on a slow connection or an older phone, or a cost they pay without feeling it.
- **Low**: a missed saving, a naming or config nit, a case that passes with a caveat.

## Rules

- Order by impact, heaviest first, not by case id.
- Every number carries where it came from, in the appendix.
- A number you did not read in this run is not evidence. Say what you would measure instead.
- Nothing is fixed in audit mode. The report ends with the question, and the answer decides whether optimize mode starts.
- Layer one fits on a page. If the three findings and the question do not fit, a finding is too long.

## The closing question

The last line of layer one, and a real choice: each option says how many findings it covers, in words, and what it changes for them. The count matches the appendix, and the options are ones they would actually choose between.

A yes is the start of optimize mode, not a licence to change anything the report did not name.

## Optimize mode: the delta

After the approved fixes, re-measure the same cases the same way, on the same profile. The delta keeps the layer one shape: one line per fix, what they feel now, and the before and after.

```text
Changed: <file:line> per fix, one line each
Before: <the measurement the report carried>
After: <the same measurement, same method>
Still open: <how many, and where they are in the appendix>
```

A fix with no before and after number is not done. A number measured a different way is not a comparison, and saying so is better than a false delta.
