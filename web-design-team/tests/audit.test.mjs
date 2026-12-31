// The audit layer's own tests: the arithmetic, the detectors, the report, and
// the three calibration fixtures that must grade the same on every run.

import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

import {
  clippedText, horizontalScroll, offViewport, overlappingPairs, overlaps, spacingHistogram,
} from '../scripts/lib/geometry.mjs';
import { RULE_IDS, scanSource } from '../scripts/lib/slop.mjs';
import { DEFAULT_SPACING, offScaleClasses, readSpacing } from '../scripts/lib/tailwind.mjs';
import { auditTokens, contrast } from '../scripts/lib/tokens.mjs';
import { SCHEMA, buildReport, diffReports, gradeFor, summaryLines } from '../scripts/lib/report.mjs';
import { domFindings, spacingFindings } from '../scripts/lib/render.mjs';
import { audit, readBrief } from '../scripts/audit.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const FIXTURES = path.join(HERE, 'fixtures');
const read = (file) => fs.readFileSync(file, 'utf8');
const fixtureFiles = (name) => ['index.html', 'styles.css']
  .map((file) => path.join(FIXTURES, name, file))
  .map((file) => ({ path: file, text: read(file) }));

test('geometry: overlap, viewport, scroll, clipping, spacing', () => {
  assert.equal(overlaps({ left: 0, top: 0, right: 10, bottom: 10 }, { left: 5, top: 5, right: 15, bottom: 15 }), true);
  assert.equal(overlaps({ left: 0, top: 0, right: 10, bottom: 10 }, { left: 10, top: 0, right: 20, bottom: 10 }), false);
  assert.equal(overlappingPairs([{ id: 'a', left: 0, top: 0, right: 10, bottom: 10 }, { id: 'b', left: 5, top: 5, right: 20, bottom: 20 }]).length, 1);
  assert.deepEqual(offViewport([{ id: 'wide', left: -20, right: 30, top: 0, bottom: 10 }], { width: 360 }), ['wide']);
  assert.equal(horizontalScroll(400, 360), true);
  assert.equal(horizontalScroll(360, 360), false);
  assert.deepEqual(clippedText([{ id: 'ok', scrollWidth: 10, clientWidth: 10, scrollHeight: 5, clientHeight: 5 },
    { id: 'cut', scrollWidth: 40, clientWidth: 10, scrollHeight: 5, clientHeight: 5 }]), ['cut']);
  const { offScale, histogram } = spacingHistogram([8, 8, 13], [0, 4, 8, 12, 16]);
  assert.equal(offScale.length, 1);
  assert.equal(offScale[0].nearest, 12);
  assert.equal(histogram[0].value, 8);
});

test('slop scan finds the tells with file and line', () => {
  const findings = scanSource(fixtureFiles('slop'));
  const rules = new Set(findings.map((finding) => finding.rule));
  for (const rule of ['default-inter', 'gradient', 'eyebrow-caps', 'lorem', 'glassmorphism', 'emoji-as-icon', 'button-arrow', 'dots-between-words']) {
    assert.ok(rules.has(rule), `${rule} was not found`);
  }
  for (const finding of findings) {
    assert.equal(finding.label, 'measured');
    assert.equal(finding.evidence.kind, 'code');
    assert.ok(finding.evidence.file && finding.evidence.line >= 1);
  }
  assert.ok(RULE_IDS.length >= 13);
});

test('a hex inside a token declaration is not a tell', () => {
  const findings = scanSource(fixtureFiles('clean'));
  assert.deepEqual(findings.map((finding) => finding.rule), []);
});

test('the tailwind adapter reads a scale and catches what leaves it', () => {
  const config = 'module.exports = { theme: { spacing: { 4: "1rem", 8: "2rem", 13: "3.25rem" } } }';
  const read = readSpacing(config);
  assert.equal(read.source, 'config');
  assert.deepEqual(read.scale, [4, 8, 13]);
  assert.equal(readSpacing('').source, 'default');
  assert.equal(readSpacing('').scale.length, DEFAULT_SPACING.length);

  const findings = offScaleClasses([{ path: 'a.jsx', text: '<div className="p-13 p-4 gap-[7px]">' }], [0, 4, 8, 12, 16]);
  const rules = findings.map((finding) => `${finding.rule}:${finding.evidence.line}`);
  assert.ok(rules.includes('off-scale-spacing:1'));
  assert.equal(findings.filter((finding) => finding.rule === 'arbitrary-spacing').length, 1);
  assert.equal(findings.filter((finding) => /p-4\b/.test(finding.message)).length, 0);
});

test('the token audit measures contrast, duplicates, orphans and the grid', () => {
  assert.equal(contrast('#000000', '#ffffff'), 21);
  const findings = auditTokens({
    colors: { surface: '#ffffff', onSurface: '#eeeeee', danger: '#cc0000', outline: '#dddddd', ghost: '#dddddd' },
    space: { s1: '8px', s2: '14px' },
    radius: { a: '2px', b: '4px', c: '6px', d: '8px', e: '10px', f: '12px' },
    pairs: [['onSurface', 'surface']],
  }, 'surface danger outline');
  const rules = new Set(findings.map((finding) => finding.rule));
  assert.ok(rules.has('pair-contrast'));
  assert.ok(rules.has('duplicate-colour'));
  assert.ok(rules.has('spacing-off-grid'));
  assert.ok(rules.has('radius-scale'));
  assert.ok(rules.has('orphan-token'));
  const contrastFinding = findings.find((finding) => finding.rule === 'pair-contrast');
  assert.equal(contrastFinding.label, 'measured');
  assert.ok(contrastFinding.evidence.value < 4.5);
});

test('the report grades, flags an estimate, and diffs', () => {
  assert.equal(gradeFor('design', []).grade, 'A');
  assert.equal(gradeFor('design', [{ dimension: 'design', severity: 'P0' }]).grade, 'D');
  assert.equal(gradeFor('design', [{ dimension: 'design', severity: 'P1' }]).grade, 'B');

  const judged = Array.from({ length: 3 }, (_, i) => ({ rule: 'r', dimension: 'design', severity: 'P2', label: 'judged', evidence: { where: 'w', value: i } }));
  const report = buildReport({ meta: { commit: 'abc' }, brief: { complete: true }, checks: [{ id: 'render', status: 'skipped', reason: 'no playwright' }], findings: judged, skipped: [{ check: 'render', reason: 'no playwright' }] });
  assert.equal(report.schema, SCHEMA);
  assert.equal(report.estimated, true);
  const lines = summaryLines(report, 8);
  assert.ok(lines.length <= 8);
  assert.ok(lines.some((line) => line.includes('skipped render')));

  const previous = { generatedAt: 'then', findings: [{ rule: 'a', evidence: { file: 'x', line: 1 } }] };
  const next = { findings: [{ rule: 'a', evidence: { file: 'x', line: 1 } }, { rule: 'b', evidence: { file: 'y', line: 2 } }] };
  assert.deepEqual(diffReports(previous, next), { previous: 'then', added: 1, fixed: 0, unchanged: 1 });
});

test('the DOM checks read a snapshot without a browser', () => {
  const snapshot = {
    scrollWidth: 420, innerWidth: 360, innerHeight: 800,
    rects: [
      { id: 'a', left: 0, top: 0, right: 300, bottom: 40, area: 12000 },
      { id: 'b', left: 10, top: 10, right: 60, bottom: 60, area: 2500 },
      { id: 'c', left: 20, top: 20, right: 70, bottom: 70, area: 2500 },
      { id: 'wide', left: 300, top: 0, right: 420, bottom: 20, area: 2400 },
    ],
    texts: [{ id: 't', scrollWidth: 90, clientWidth: 40, scrollHeight: 20, clientHeight: 20 }],
    gaps: [8, 13],
    families: ['Georgia'],
  };
  const findings = domFindings(snapshot, { viewport: 360, theme: 'light', locale: 'en' }, 'shot.png');
  const rules = new Set(findings.map((finding) => finding.rule));
  for (const rule of ['horizontal-scroll', 'off-viewport', 'clipped-text', 'overlap']) assert.ok(rules.has(rule), rule);
  assert.ok(findings.every((finding) => finding.evidence.crop === 'shot.png'));
  assert.equal(spacingFindings(snapshot, [0, 4, 8, 12, 16], { viewport: 360 }).length, 1);
});

test('the calibration fixtures grade the same way every run', async () => {
  const run = async (name) => audit(
    { src: [path.join(FIXTURES, name)], brief: path.join(FIXTURES, name, 'brief.md'), viewports: [360], themes: ['light'], locales: ['en'] },
    { playwright: null, axe: null },
  );

  const slop = await run('slop');
  assert.equal(slop.blocked, false);
  const design = slop.report.grades.find((grade) => grade.dimension === 'design');
  assert.ok(['D', 'F'].includes(design.grade), `slop graded ${design.grade}`);
  assert.ok(slop.findings.some((finding) => finding.severity === 'P0'));

  const clean = await run('clean');
  assert.deepEqual(clean.findings, []);
  assert.equal(clean.report.grades.find((grade) => grade.dimension === 'design').grade, 'A');

  const borderline = await run('borderline');
  assert.equal(borderline.findings.length, 1);
  assert.equal(borderline.findings[0].rule, 'monospace-label');
  assert.equal(borderline.report.grades.find((grade) => grade.dimension === 'design').grade, 'B');

  for (const result of [slop, clean, borderline]) {
    const render = result.report.checks.find((check) => check.id === 'render');
    assert.equal(render.status, 'skipped');
    assert.match(render.reason, /playwright is not installed/);
    assert.ok(result.report.skipped.some((entry) => /playwright is not installed/.test(entry.reason)));
  }
});

test('without a brief the audit refuses to evaluate', async () => {
  const result = await audit({ src: [], brief: path.join(FIXTURES, 'missing.md') }, { playwright: null, axe: null });
  assert.equal(result.blocked, true);
  assert.match(result.skipped[0].reason, /brief/);
  assert.equal(readBrief(path.join(FIXTURES, 'clean', 'brief.md')).complete, true);
});

test('a grade with skipped checks is marked provisional', async () => {
  const result = await audit({ src: [path.join(FIXTURES, 'clean', 'src')], brief: path.join(FIXTURES, 'clean', 'brief.md') }, { playwright: null, axe: null });
  assert.ok(result.report.checks.some((check) => check.status === 'skipped'));
  assert.match(result.report.summary, /provisional/);
});

test('a css file is read for its custom properties', async () => {
  const css = ':root { --surface: #f4efe6; --ink: #1a1a1a; }';
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'tokens-'));
  const file = path.join(dir, 'index.css');
  fs.writeFileSync(file, css);
  const result = await audit({ src: [], brief: path.join(FIXTURES, 'clean', 'brief.md'), tokens: file }, { playwright: null, axe: null });
  const check = result.report.checks.find((entry) => entry.id === 'tokens');
  assert.equal(check.status, 'measured');
  assert.match(check.reason, /css custom properties/);
});
