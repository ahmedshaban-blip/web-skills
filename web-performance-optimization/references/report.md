# The report, and the approval that follows it

Read this when: Step 4 writes the report, or optimize mode reports a delta.

## Shape

```text
Performance audit: <project>, <scope: page /path or the whole site>, <date>
Measured: <device and network profile the numbers came from>

1. Symptom: <what kind of problem this is>
   You will notice: <a concrete moment, with the trigger, in plain words>
   Cause: <what actually happens, and why it produces the moment above>
   Location: <file:line, or the component, hook, query or effect>
   Evidence: <the measurement or the code that proves it>

2. Symptom: ...
   ...

Cases: <n> checked, <n> problems, <n> passed, <n> not run (ids and why)
Not proven: <what could not be established, and what would establish it>
Fix now? <the question>
```

## The five fields

1. **Symptom**: the category, in two or three words: slow first open, jank on scroll, memory growth, bytes shipped, battery drain, network cost, slow route change.
2. **You will notice**: a moment the user will recognise, with the trigger that produces it: first open, a tap, a scroll, a route change, an hour into a session, a slow connection, an old phone. No metric name, no file name, no jargon. If they cannot picture themselves hitting it, it is not written yet.
3. **Cause**: the mechanism, in the present tense: what runs, in what order, and why that produces the moment above. Not "the bundle is large"; rather what is in it and what pulls it in.
4. **Location**: `file:line`, or the component, hook, query, effect or config key. The place a fix would be made.
5. **Evidence**: the panel, the trace, the profile, the build report or the code that proves the cause, with the numbers you read in this run.

Each field stays short: one line, two at most. Ten findings are ten five-line blocks, never a paragraph.

## Severity

One word, in the case list, never in the finding block:

- **Critical**: a page that does not load, a crash, a tab that runs out of memory, a request storm that costs the user money.
- **High**: a wait or a stutter the user will notice on the route they use most, or a defect that grows worse over a session.
- **Medium**: noticeable on a slow connection or an older phone, or a cost the user pays without feeling it.
- **Low**: a missed saving, a naming or config nit, a case that passes with a caveat.

## Rules

- Order by impact, heaviest first, not by case id.
- Every number carries where it came from: the panel, the throttle, the device, or the file and line.
- A number you did not read in this run is not evidence. Say what you would measure instead.
- Nothing is fixed in audit mode. The report ends with the question, and the answer decides whether optimize mode starts.
- The case list at the end is for the record: one line per case, `id | PASS or PROBLEM | severity | location`, so the next audit can be compared with this one.

## The closing question

One question, in the user's words, offering the choice plainly: fix the findings now, fix only the critical and high ones, or stop at the report. A yes is the start of optimize mode, not a licence to change anything the report did not name.

## Optimize mode: the delta

After the approved fixes, re-measure the same cases the same way, on the same profile, and report the same five fields for anything still open, plus:

```text
Changed: <file:line> per fix, one line each
Before: <the measurement the report carried>
After: <the same measurement, same method>
Still open: <case ids, and why they were left>
```

A fix with no before and after number is not done. A number measured a different way is not a comparison, and saying so is better than a false delta.
