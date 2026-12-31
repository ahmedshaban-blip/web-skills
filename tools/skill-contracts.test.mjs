// Pins the instruction changes each skill earned from a real project. One test
// per gap, so a later edit cannot quietly undo the fix.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';

const root = path.resolve(import.meta.dirname, '..');
const read = (skill) => fs.readFileSync(path.join(root, skill, 'SKILL.md'), 'utf8');

test('react-web-app-audit: lessons is a step, not a sentence', () => {
  const text = read('react-web-app-audit');
  assert.match(text, /\*\*0\. Lessons first\.\*\*/);
  assert.ok(text.indexOf('**0. Lessons first.**') < text.indexOf('## Audit Procedure'));
});

test('react-web-app-audit: a project that is not a git repository has a fallback', () => {
  const text = read('react-web-app-audit');
  assert.match(text, /not a git repository/);
  assert.match(text, /never initialise one to get a revision/);
});

test('react-web-app-audit: the audit names what it is allowed to write', () => {
  const text = read('react-web-app-audit');
  assert.match(text, /may write two things and nothing else/);
  assert.match(text, /\.agent\/react-web-app-audit\//);
  assert.match(text, /Add `\.agent\/` to the project's `\.gitignore`/);
});

test('react-web-app-audit: the inventory has commands and a map file', () => {
  const text = read('react-web-app-audit');
  assert.match(text, /\.agent\/react-web-app-audit\/map\.md/);
  assert.match(text, /rg -n "dangerouslySetInnerHTML/);
});

test('react-web-app-audit: a fix prompt is not demanded for every small finding', () => {
  const text = read('react-web-app-audit');
  assert.match(text, /for every Critical, High and Medium finding/);
  assert.match(text, /one sentence of correction direction/);
});

test('react-web-app-audit: a sibling report is cited, not repeated', () => {
  const text = read('react-web-app-audit');
  assert.match(text, /\.agent\/web-security-testing\//);
  assert.match(text, /cite that report instead of filing the same/);
});

test('react-web-app-audit: a check that cannot run does not force BLOCKED', () => {
  const text = read('react-web-app-audit');
  assert.match(text, /not run \(no browser\)/);
  assert.match(text, /BLOCKED is for a check the conclusion depends on/);
});

test('react-web-app-audit: the gates are ranked', () => {
  const text = read('react-web-app-audit');
  assert.match(text, /`lint` is housekeeping/);
  assert.match(text, /never decides the verdict/);
});

test('react-web-app-audit: a fresh clone is not a blocked audit', () => {
  const text = read('react-web-app-audit');
  assert.match(text, /record the gate as `not installed`/);
  assert.match(text, /a fresh clone is not a blocked audit/i);
});

test('react-seo-enhancer: lessons and the project rules are steps, and the long form is reachable', () => {
  const text = read('react-seo-enhancer');
  assert.match(text, /\*\*0\. Lessons first\.\*\*/);
  assert.match(text, /\*\*1\. Rules first\.\*\*/);
  assert.match(text, /\[react-seo-enhancer\.md\]\(react-seo-enhancer\.md\)/);
});

test('react-seo-enhancer: severities are defined so two runs agree', () => {
  const text = read('react-seo-enhancer');
  assert.match(text, /## Severity, so two runs agree/);
  assert.match(text, /\*\*Critical\*\*: a page that must rank cannot be indexed at all/);
});

test('react-seo-enhancer: an unattended run audits and does not implement', () => {
  const text = read('react-seo-enhancer');
  assert.match(text, /When nobody can answer, audit and report only/);
  assert.match(text, /not an inference from silence/);
});

test('react-seo-enhancer: React 19 native metadata comes before a package', () => {
  const text = read('react-seo-enhancer');
  assert.match(text, /hoisted into the document head/);
  assert.match(text, /reach for react-helmet-async only on React 18 or below/);
});

test('react-seo-enhancer: the validation has a local fallback', () => {
  const text = read('react-seo-enhancer');
  assert.match(text, /When those tools are not available, do it from the build instead/);
  assert.match(text, /which of the two routes you used/);
});

test('react-seo-enhancer: a client-only SPA is called out before metadata', () => {
  const text = read('react-seo-enhancer');
  assert.match(text, /a client-only SPA that serves an empty root is not indexable/);
  assert.match(text, /outranks every metadata detail below/);
});

test('react-performance-testing: a run without a browser measures the build and labels every number', () => {
  const text = read('react-performance-testing');
  assert.match(text, /When there is no browser, say so in one line/);
  assert.match(text, /Never present an estimate as a measurement/);
  assert.match(text, /estimated from the bundle/);
});

test('react-performance-testing: lessons and the project rules are steps', () => {
  const text = read('react-performance-testing');
  assert.match(text, /\*\*0\. Lessons first\.\*\*/);
  assert.match(text, /\*\*1\. Rules first\.\*\*/);
  assert.match(text, /a requirement to check and cite, not background/);
});

test('react-performance-testing: the impact scale is defined', () => {
  const text = read('react-performance-testing');
  assert.match(text, /## Impact scale, so two runs rank the same way/);
  assert.match(text, /\*\*High\*\*: measurable work repeated on a hot path/);
});

test('react-performance-testing: the CI budget names a command and a ceiling', () => {
  const text = read('react-performance-testing');
  assert.match(text, /the gzip ceiling in kB, and the command that fails the build over it/);
  assert.match(text, /the delta stated plainly/);
});

test('vercel-react-best-practices: the project shape decides which categories apply', () => {
  const text = read('vercel-react-best-practices');
  assert.match(text, /\*\*2\. Shape first\.\*\*/);
  assert.match(text, /Skip every `server-` rule/);
  assert.match(text, /Opening all 72 costs more than the review/);
});

test('vercel-react-best-practices: a Next.js rule is translated or marked not applicable', () => {
  const text = read('vercel-react-best-practices');
  assert.match(text, /## Applying a rule to a project that is not Next\.js/);
  assert.match(text, /reported as `not applicable`, with the reason, not as a finding/);
});

test('vercel-react-best-practices: the review has an order, a conflict rule and a verification', () => {
  const text = read('vercel-react-best-practices');
  assert.match(text, /ordered by the `impact:` the rule file carries/);
  assert.match(text, /reported as a conflict with both citations, not applied silently/);
  assert.match(text, /Verification after applying/);
});

test('vercel-react-best-practices: the rule count matches the pack', () => {
  const text = read('vercel-react-best-practices');
  assert.match(text, /Contains 70 rules across 8 categories/);
});

test('clean-arch-react: the gate stops instead of routing to a skill this repo does not have', () => {
  const text = read('clean-arch-react');
  assert.match(text, /The router this skill used to defer to is not in this repository/);
  assert.doesNotMatch(text, /\[clean-arch-router\]\(/);
});

test('clean-arch-react: the plan lives in the project and approval is defined', () => {
  const text = read('clean-arch-react');
  assert.match(text, /plans\/<feature>-clean-arch\.md` inside the project, committed with it/);
  assert.match(text, /Approved by <owner> on <date>/);
  assert.match(text, /An unattended run never approves its own plan/);
});

test('clean-arch-react: the size threshold has a counting command', () => {
  const text = read('clean-arch-react');
  assert.match(text, /counted as hand-written lines and not by eye/);
  assert.match(text, /grep -vE/);
});

test('clean-arch-react: the boundary check and the build are commands', () => {
  const text = read('clean-arch-react');
  assert.match(text, /The check is two commands, not an impression/);
  assert.match(text, /rg -n "fetch\\\(\|localStorage\|indexedDB\|axios"/);
  assert.match(text, /### 6\. Verify the build, not only the shape/);
  assert.match(text, /npm run typecheck/);
});

test('clean-arch-react: lessons is a step', () => {
  assert.match(read('clean-arch-react'), /\*\*0\. Lessons first\.\*\*/);
});

test('clean-arch-nextjs: the gate stops, the plan lives in the project, approval is defined', () => {
  const text = read('clean-arch-nextjs');
  assert.match(text, /\*\*0\. Lessons first\.\*\*/);
  assert.match(text, /The router this skill used to defer to is not in this repository/);
  assert.doesNotMatch(text, /\[clean-arch-router\]\(/);
  assert.match(text, /plans\/<feature>-clean-arch\.md` inside the project, committed with it/);
  assert.match(text, /An unattended run never approves its own plan/);
});

test('clean-arch-nextjs: the server and client boundary is checked by commands', () => {
  const text = read('clean-arch-nextjs');
  assert.match(text, /The check is three commands, not an impression/);
  assert.match(text, /a `'use client'` file importing a server-only module is a build error waiting/);
  assert.match(text, /npx next build/);
  assert.match(text, /### 6\. Verify the build, not only the shape/);
});

test('web-security-testing: lessons and the project rules are steps', () => {
  const text = read('web-security-testing');
  assert.match(text, /\*\*0\. Lessons first\.\*\*/);
  assert.match(text, /\*\*1\. Rules first\.\*\*/);
});

test('web-security-testing: the listed checks have commands, and the bundle is proved', () => {
  const text = read('web-security-testing');
  assert.ok(text.includes('dangerouslySetInnerHTML|innerHTML|document\\.write'));
  assert.ok(text.includes('grep -oE'));
  assert.ok(text.includes('sk_live|sk_test|AIza|ghp_|xox[baprs]-'));
  assert.match(text, /a public environment variable is only a leak once it is built into the output/);
});

test('web-security-testing: the authorization matrix has a file and a shape', () => {
  const text = read('web-security-testing');
  assert.match(text, /\.agent\/web-security-testing\/matrix\.md/);
  assert.match(text, /never blank and never assumed/);
});

test('web-security-testing: a section the project has nothing for is skipped out loud', () => {
  const text = read('web-security-testing');
  assert.match(text, /Skip what the project does not have, and say so in one line/);
  assert.match(text, /buries the three findings that matter/);
});

test('web-security-testing: the report has a path and a verdict', () => {
  const text = read('web-security-testing');
  assert.match(text, /\.agent\/web-security-testing\/report\.md/);
  assert.match(text, /`NO FINDINGS`, `FINDINGS`, or `BLOCKED`/);
});

test('avoid-ai-design: the scanner finds decorative numerals that live in the copy module', async () => {
  const { spawnSync } = await import('node:child_process');
  const os = await import('node:os');
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'sd6-'));
  fs.writeFileSync(
    path.join(dir, 'strings.ts'),
    "export const s = { features: [{ step: '01' }, { step: '02' }, { step: '03' }] };",
  );
  fs.writeFileSync(
    path.join(dir, 'Cards.tsx'),
    'export function C() { return <ul>{s.features.map((f) => <li><span>{f.step}</span></li>)}</ul>; }',
  );
  const run = spawnSync('node', [path.join(root, 'avoid-ai-design', 'scripts', 'detect.mjs'), '--json', dir], {
    encoding: 'utf8',
  });
  const report = JSON.parse(run.stdout);
  assert.ok(
    report.findings.some((finding) => finding.id === 'SD6'),
    'SD6 did not fire on numerals held in a strings module',
  );
});

test('avoid-ai-design: lessons is a step and the project rules are read', () => {
  const text = read('avoid-ai-design');
  assert.match(text, /\*\*0\. Lessons first\.\*\*/);
  assert.match(text, /Read the project's own rules too/);
  assert.match(text, /the scanner reads that file too/);
});

test('avoid-ai-design: a value in a span is not an accented headline word', async () => {
  const { spawnSync } = await import('node:child_process');
  const os = await import('node:os');
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'sd5-'));
  fs.writeFileSync(
    path.join(dir, 'List.tsx'),
    'export function L({ n }) { return <section><h2>Records <span className="count">{n}</span></h2></section>; }',
  );
  const clean = spawnSync('node', [path.join(root, 'avoid-ai-design', 'scripts', 'detect.mjs'), '--json', dir], {
    encoding: 'utf8',
  });
  assert.equal(
    JSON.parse(clean.stdout).findings.some((finding) => finding.id === 'SD5'),
    false,
    'SD5 fired on a count, not on an accented word',
  );

  fs.writeFileSync(
    path.join(dir, 'Head.tsx'),
    'export function H() { return <h1>Cairo <span className="accent">photographed</span></h1>; }',
  );
  const hit = spawnSync('node', [path.join(root, 'avoid-ai-design', 'scripts', 'detect.mjs'), '--json', dir], {
    encoding: 'utf8',
  });
  assert.equal(
    JSON.parse(hit.stdout).findings.some((finding) => finding.id === 'SD5'),
    true,
    'SD5 stopped seeing a real accented word',
  );
});

test('frontend-design: the plan has a file, the floor has numbers, the scanner runs', () => {
  const text = read('frontend-design');
  assert.match(text, /\*\*0\. Lessons first\.\*\*/);
  assert.match(text, /\.agent\/frontend-design\/<page>\.md/);
  assert.match(text, /body text at 4\.5:1 against its background/);
  assert.match(text, /tap targets at least 44 by 44/);
  assert.match(text, /node \.\.\/avoid-ai-design\/scripts\/detect\.mjs/);
  assert.match(text, /`DELIVERED` with the plan path and the scan result, or `HELD`/);
});

test('web-motion-design: the per-row numbers win over the mode table, and an unattended run picks a pace', () => {
  const skill = fs.readFileSync(path.join(root, 'web-motion-design', 'SKILL.md'), 'utf8');
  assert.ok(
    skill.includes('Where `references/motion.md` §1 states numbers for a specific row, those win'),
    'the mode table no longer says the per-row numbers win',
  );
  assert.ok(
    skill.includes('450 ms, a 16 px rise and a 35 ms stagger'),
    'the worked example of the table and the row disagreeing is gone',
  );
  assert.ok(
    skill.includes('When no one can answer'),
    'an unattended run has no instruction for the pace question',
  );
});

test('design-auditor: routes to skills that exist here, and its tools read a real project', () => {
  const skill = fs.readFileSync(path.join(root, 'design-auditor', 'SKILL.md'), 'utf8');
  assert.ok(skill.includes('The commands this skill used to name'), 'the note that the old targets are not installed is gone');
  assert.ok(!skill.includes('### Hand-off to interface-refinement'), 'the hand-off still names a skill this repo does not have');
  assert.ok(skill.includes('Run from the skill folder (`design-auditor`)'), 'the run folder is still the wrong path');
  assert.ok(fs.existsSync(path.join(root, 'design-auditor', 'tests', 'test_auditor_gaps.py')), 'the tool fixes are not pinned');
});

test('web-performance-optimization: a client-rendered app reports its root component as the page', () => {
  const skill = fs.readFileSync(path.join(root, 'web-performance-optimization', 'SKILL.md'), 'utf8');
  assert.ok(skill.includes('the map reports the root component its entry mounts as the one page'), 'the SPA entry rule is gone');
  assert.ok(skill.includes('`Review.tsx` and `Overview.tsx` are not'), 'the whole-word page-name rule is gone');
  assert.ok(fs.existsSync(path.join(root, 'web-performance-optimization', 'tests', 'test_perf_map.py')), 'the map tests are gone');
});

test('web-ads-integration: its own examples pass its pre-flight, and a site with no ads is not pre-flighted', () => {
  const rules = JSON.parse(fs.readFileSync(path.join(root, 'web-ads-integration', 'scripts', 'preflight_rules.json'), 'utf8'));
  const a4 = rules.rules.find((rule) => rule.id === 'A4');
  assert.ok(a4.exclude.includes('_route\\.js$'), 'A4 still flags the route file that owns the vendor tag');
  const skill = fs.readFileSync(path.join(root, 'web-ads-integration', 'SKILL.md'), 'utf8');
  assert.ok(skill.includes('no ad integration in this project'), 'the empty-site pre-flight rule is missing');
});

test('web-ui-screenshot: a Chrome on the machine is enough, and check reads a raw dump', () => {
  const dom = fs.readFileSync(path.join(root, 'web-ui-screenshot', 'scripts', 'dom.js'), 'utf8');
  assert.ok(dom.includes("channel: 'chrome'"), 'the launcher no longer tries the installed Chrome');
  assert.ok(dom.includes('importFrom'), 'playwright is still resolved from the skill folder only');
  const wspec = fs.readFileSync(path.join(root, 'web-ui-screenshot', 'scripts', 'wspec.py'), 'utf8');
  assert.ok(wspec.includes('"elements" in raw'), 'check no longer accepts a raw dom.js dump');
  assert.ok(!wspec.includes('fspec approve'), 'the error message still names a command that does not exist');
});

test('web-hillclimb: a Chrome already on the machine captures, and a missing browser is one line', () => {
  const script = fs.readFileSync(path.join(root, 'web-hillclimb', 'scripts', 'hillclimb.py'), 'utf8');
  assert.equal((script.match(/chromium\.launch\(\{ headless: true, channel: 'chrome' \}\)/g) || []).length, 2,
    'both launch sites must try the installed Chrome');
  assert.ok(script.includes('NO_BROWSER_MESSAGE'), 'a missing browser is not turned into an actionable line');
  assert.ok(script.includes('CHROME_PATH'), 'CHROME_PATH is not honoured');
});

test('web-pilot: a Chrome on the machine drives the page, and a stale bridge restarts itself', () => {
  const bridge = fs.readFileSync(path.join(root, 'web-pilot', 'scripts', 'wp_bridge.mjs'), 'utf8');
  assert.ok(bridge.includes("channel: 'chrome'"), 'the bridge no longer falls back to the installed Chrome');
  assert.ok(bridge.includes('CHROME_PATH'), 'CHROME_PATH is not honoured');
  const pilot = fs.readFileSync(path.join(root, 'web-pilot', 'scripts', 'web_pilot.py'), 'utf8');
  assert.ok(pilot.includes('daemon_stamp_matches'), 'a bridge daemon started from an older copy is never restarted');
});
