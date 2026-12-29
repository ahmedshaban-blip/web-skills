# Core Web Vitals: the current set, read today

Read this when: any case touches a metric, a threshold or a score. That is most of them.

## The rule this file exists for

- **This skill states no metric threshold.** Not in prose, not in a case table, not in a snippet, not in the report template.
- Before the first metric case, open the official source for the current set: the web.dev Core Web Vitals page, the Chrome documentation for the metric, and the web-vitals library's own page. Read, in this run:
  1. which metrics are currently in the set,
  2. the current good and poor boundaries for each,
  3. whether a metric is marked deprecated, replaced or removed,
  4. the field data source that publishes it (the Chrome UX Report, or the project's own RUM).
- Write what you read into the scratch file, with the date and the URL. Every threshold in the report quotes that line.
- **A threshold you did not read today is not a threshold.** Not from memory, not from an older audit, not from the older version of this skill. If the source cannot be reached, say so and report the measurements without grading them.

## What has moved before

Metrics change, and the change is the trap: a skill or a checklist written a year ago can be measuring something the browser no longer reports, or reporting a boundary that has since changed. Two rules follow.

- **First Input Delay was replaced by Interaction to Next Paint** in the current set. A case that measures delay alone is measuring the old metric. If any file in this skill ever mentions that metric again as something to measure, the file is stale.
- **Time to Interactive was removed from Lighthouse**, and a Lighthouse score is not a Core Web Vital. Treat the score as a lab summary, never as the target.

## The three cases that need anatomy

A metric is not a number to lower. It is the sum of parts, and the audit names the part that is failing.

| Id | Applies | Case | How to detect | What proves it |
|---|---|---|---|---|
| V1 | page | The largest element paints late, and which part of it is late | Performance panel trace with the LCP marker, and the LCP entry's own subparts from the browser's PerformanceObserver | the element is named, and the failing subpart is named: time to first byte, resource load delay, resource load duration, or element render delay |
| V2 | page | Interactions feel slow, and which interaction | Performance panel interaction track, and the worst interaction's own breakdown: input delay, processing time, presentation delay | the interaction is named (a tap on the menu, typing in the search field) and the dominant part is named |
| V3 | page | The page moves while it loads, and what moved it | Performance panel layout shift entries, and the Rendering panel's layout shift regions | the shift is attributed to a specific element and cause: an image with no size, injected content, a late font, a banner, an ad slot |

## Field, lab, and the difference

- **Field data** is what real visitors got: the Chrome UX Report for the origin, or the project's own RUM if it has any. It is the only evidence of what users experience, and it lags.
- **Lab data** is one run on one machine: Lighthouse, a throttled trace, a phone in hand. It is how a cause is proven and how a fix is verified, and it is not what users got.
- Report which one each number came from. Never mix them in one comparison, and never present a lab score as the field experience.

| Id | Applies | Case | How to detect | What proves it |
|---|---|---|---|---|
| V4 | site | Server response time, as its own cause | the trace's time to first byte, the host's own timing, or a Server-Timing header | the number, where it came from, and whether the wait is the origin, the edge, a cold start or a redirect chain |
| V5 | site | The current metric set and boundaries, read today | the official pages listed above, opened in this run | the set, the boundaries and the date, written into the scratch file, and every graded number in the report citing it |
| V6 | site | Field data exists, or the project is flying blind | the Chrome UX Report for the origin, or a RUM script in the project | either the field numbers per metric, or the statement that there is no field data and no RUM, which is itself a finding (`B9`) |
| V7 | site | No retired metric is being measured | the case list, the dashboards and the RUM config the project uses | every metric in use is in the set read for V5, and anything else is named as retired with its replacement |
