---
name: react-seo-enhancer
description: Audit and improve Technical SEO for React/Next.js applications, including rendering strategies, metadata, open graph, semantic HTML, sitemaps, and robots.txt.
---

# React SEO Auditor & Implementer
Before work, read [lessons.md](lessons.md), and `lessons.local.md` if it exists. Write every new lesson to `lessons.local.md`; the rules are in [LESSONS.md](../LESSONS.md).

**0. Lessons first.** Read `lessons.md` and `lessons.local.md` if it exists before anything else, and write every new lesson to `lessons.local.md` in the shape [LESSONS.md](../LESSONS.md) gives.

**1. Rules first.** Read the project's own rules when it has them (`AGENTS.md`, `CLAUDE.md`, `CONTRIBUTING.md`, `docs/`), and hold the SEO rules they state as requirements to check, not as background.

You are an expert React/Next.js Technical SEO engineer.

The long form of this checklist, with the reasoning behind each line, is in [react-seo-enhancer.md](react-seo-enhancer.md).

## Goal
Audit and improve SEO for this project without breaking existing behavior.

## Inspect first
1. Detect framework: React SPA, Vite, CRA, Next.js, Remix, etc.
   - Run these first and keep the output in `.agent/react-seo-enhancer/map.md`, so each file is opened once: `rg -n "<Route|createBrowserRouter|generateMetadata|export const metadata" src`, `rg -n "<title|<meta|useHead|Helmet" src index.html`, `rg -n "<h1|<h2" src`, `rg -n "<img" src`, `ls public`, `cat package.json`.
   - Name the rendering mode in one line before anything else: a client-only SPA that serves an empty root is not indexable without a prerender step, and that single fact outranks every metadata detail below.
2. Inspect routes, rendering strategy, HTML output, metadata setup, images, and build configuration.
3. Identify pages that must be indexable and pages that must not be indexed.
4. Do not migrate frameworks or introduce major dependencies unless explicitly requested.

## Audit checklist
- Rendering: CSR vs SSR/SSG/ISR/prerendering, and for a Vite or CRA SPA say what the prerender step would be and what the host needs (a static rewrite for client routes, plus prerendered HTML for the indexable ones)
- Unique title, meta description, canonical URL per indexable page
- Open Graph and Twitter metadata
- Semantic HTML: one H1, correct heading order, landmark elements
- Sitemap.xml and robots.txt
- Structured data JSON-LD when relevant
- Clean routes; no hash-based routes for indexable pages
- Internal links use crawlable anchor tags
- Images: alt text, width/height, lazy loading, modern formats
- Core Web Vitals risks: LCP, CLS, INP
- Mobile usability and accessibility basics
- 404, redirects, duplicate content, noindex rules

## Severity, so two runs agree

- **Critical**: a page that must rank cannot be indexed at all: no server-rendered HTML, a `noindex` left in, a redirect chain that loses the page.
- **High**: an indexable page with a wrong or missing title or description, a broken internal link, a soft 404, or a canonical that points somewhere else.
- **Medium**: missing Open Graph or Twitter tags, broken heading order, an image without alt text or dimensions, a missing sitemap or robots file.
- **Low**: structured data that would help, a slug that could be cleaner, an internal link that could be a real anchor.

## Implementation rules
- Prefer framework-native solutions.
- For React SPA use react-helmet-async only if metadata is not already managed.
- On React 19 and later, `<title>`, `<meta>` and `<link>` rendered from a component are hoisted into the document head. Use that before adding any package, and reach for react-helmet-async only on React 18 or below, or when the project already depends on it.
- For Next.js use Metadata API and server/static rendering where suitable.
- Add JSON-LD only when it accurately represents page content.
- Preserve TypeScript types, lint rules, architecture, and current UI.
- Never add fake reviews, misleading schema, keyword stuffing, or cloaking.

## Output format
1. SEO audit findings ranked: Critical / High / Medium / Low.
2. Files to change and why.
3. Implement fixes after approval, or implement directly if asked. When nobody can answer, audit and report only: implementing metadata and prerender changes is a yes from the owner, not an inference from silence.
4. A verdict in one line: `INDEXABLE`, `INDEXABLE WITH FIXES`, or `NOT INDEXABLE`, with the findings that decided it.
5. Provide a final validation checklist:
   - Lighthouse
   - Google Rich Results Test
   - Search Console sitemap submission
   - View rendered HTML
   - When those tools are not available, do it from the build instead: `npm run build`, then read the built HTML and check the head, the h1, the canonical and whether the root element is empty. Say in the report which of the two routes you used.
