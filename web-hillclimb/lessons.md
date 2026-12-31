# Lessons

Append-only. Nothing logged yet; the format and the rules are in [../LESSONS.md](../LESSONS.md).

## 2026-12-31 - setup gate, web-hillclimb
- what went wrong: the setup questions were a wall of prose in five bullets, and the gate went out rewritten: options merged onto one line, the viewport and theme choices buried mid-sentence, and asks attached to steps the agent does itself (starting the dev server, installing Playwright, capturing). The user could not tell which part was theirs to answer, and a run started before the viewports and locale were settled.
- the fix: the gate is now a verbatim template in SKILL.md (`### Send the gate exactly as written`): one numbered option per line, sub-options numbered `5.1`-`7.2`, and a `Need from you:` line only where the answer is the user's. A `### Rules for the gate` section forbids merging, rewording, reordering, dropping numbers and adding options, and a five-item `### Self-check before sending` block runs before the text goes out.
- cause: the skill's rule was wrong
- trigger: every run, before the setup questions are sent and before the first capture.
