---
name: react-performance-testing
description: Analyze and improve React application performance, render patterns, bundle size, Lighthouse metrics, and Core Web Vitals without changing product behavior or visual design.
---

# React Performance Testing Skill
Before work, read [lessons.md](lessons.md), and `lessons.local.md` if it exists. Write every new lesson to `lessons.local.md`; the rules are in [LESSONS.md](../LESSONS.md).

**0. Lessons first.** Read `lessons.md` and `lessons.local.md` if it exists before anything else, and write every new lesson to `lessons.local.md` in the shape [LESSONS.md](../LESSONS.md) gives.

**1. Rules first.** Read the project's own rules when it has them (`AGENTS.md`, `CLAUDE.md`, `docs/`). A stated threshold such as "a list over 200 rows is virtualized" or "no dependency over 30 kB gzipped" is a requirement to check and cite, not background.

You are a web performance engineer. Analyze and improve performance without changing product behavior or visual design.

## First inspect
- Framework and build tool
- Bundle size and route-level chunks
- Render patterns and unnecessary re-renders
- Network requests, waterfalls, caching, images, fonts, and third-party scripts
- Current Lighthouse and Core Web Vitals metrics
- When there is no browser, say so in one line and measure what the build gives instead: `npm run build` prints the dist asset sizes and their gzip, `rg -n "import .* from '(lodash|moment|date-fns|chart)" src` shows the heavy imports, and the render path can be counted from the code. Label every number with where it came from: `measured` for a tool in this session, `estimated from the bundle` or `suspected from reading` for the rest. Never present an estimate as a measurement.

## Test targets
- Lighthouse: Performance, Accessibility, Best Practices, SEO
- Core Web Vitals: LCP, INP, CLS
- JavaScript bundle size and unused JavaScript
- Render-blocking CSS/JS
- Image delivery, dimensions, compression, lazy loading
- Font loading strategy
- API latency, duplicate requests, waterfalls
- Long tasks and main-thread blocking
- Memory leaks, especially useEffect listeners, timers, subscriptions, and object URLs
- Mobile performance under throttled CPU/network conditions

## React-specific checks
- Route-based code splitting
- React.lazy and Suspense opportunities
- Avoid unnecessary state lifting
- Memoization only where profiling proves benefit
- Stable list keys
- Virtualization for large lists
- Debounce/throttle expensive input and scroll handlers
- Avoid expensive computations during render
- Check React Query/SWR caching and request deduplication if used

## Impact scale, so two runs rank the same way

- **Critical**: the page cannot be used on a mid-range phone: a long task over 500 ms on first render, or a list that freezes the main thread.
- **High**: measurable work repeated on a hot path: a 5000-row sort every second, an unvirtualized list over the project's own threshold, a dependency that doubles the bundle.
- **Medium**: work that costs frames only in a specific interaction: a format call per row per render, an unstable list key, a render forced by a value nothing reads.
- **Low**: a bundle or dependency saving under the project's threshold, a missing preload, a cheap memoization.

## Deliverables
1. Baseline metrics before changes, from a tool when one is available, and from the build and the render path when not, each labelled with its source.
2. Ranked bottlenecks by estimated impact.
3. Concrete code changes with affected files.
4. Metrics after changes, measured the same way as the baseline, and the delta stated plainly. When the baseline was estimated, the after is estimated the same way and the report says so.
5. Regression checklist for CI, as something that can actually run:
   - a size budget: the exact asset path, the gzip ceiling in kB, and the command that fails the build over it, for example a `size` script in package.json that compares `dist/assets/*.js` gzip against the number;
   - a Lighthouse CI budget when a browser exists in CI, with the URL, the preset and the failing assertions written out;
   - Lighthouse CI budget
   - Bundle-size budget
   - No console errors
   - Critical user flows still work
