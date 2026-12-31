#!/usr/bin/env node
// The audit runner. One pass over the source, the tokens and (when Playwright is
// installed) the rendered page, then one JSON report and a short summary. The
// heavy lifting is local; the model reads the summary, not the images.

import fs from 'node:fs';
import path from 'node:path';
import { scanSource } from './lib/slop.mjs';
import { readSpacing, offScaleClasses, DEFAULT_SPACING } from './lib/tailwind.mjs';
import { auditTokens } from './lib/tokens.mjs';
import { buildReport, diffReports, summaryLines } from './lib/report.mjs';
import { loadAxe, loadPlaywright, renderMatrix, spacingFindings } from './lib/render.mjs';

const SKIP_DIRS = new Set(['node_modules', '.git', 'dist', 'build', '.next', 'out', 'coverage', '.audit']);

function parseArgs(argv) {
  const args = { src: [], viewports: [360, 768, 1440], themes: ['light', 'dark'], locales: ['en', 'ar'] };
  for (let i = 2; i < argv.length; i += 1) {
    const flag = argv[i];
    const value = argv[i + 1];
    switch (flag) {
      case '--url': args.url = value; i += 1; break;
      case '--brief': args.brief = value; i += 1; break;
      case '--src': args.src.push(value); i += 1; break;
      case '--tokens': args.tokens = value; i += 1; break;
      case '--tailwind': args.tailwind = value; i += 1; break;
      case '--out': args.out = value; i += 1; break;
      case '--shots': args.shots = value; i += 1; break;
      case '--prev': args.prev = value; i += 1; break;
      case '--viewports': args.viewports = value.split(',').map(Number); i += 1; break;
      case '--themes': args.themes = value.split(','); i += 1; break;
      case '--locales': args.locales = value.split(','); i += 1; break;
      case '--strict': args.strict = true; break;
      case '--help': args.help = true; break;
      default: throw new Error(`unknown flag: ${flag}`);
    }
  }
  return args;
}

function walk(dir, out = []) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    if (entry.name.startsWith('.') || SKIP_DIRS.has(entry.name)) continue;
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) walk(full, out);
    else out.push(full);
  }
  return out;
}

export function readBrief(file) {
  if (!file || !fs.existsSync(file)) return { path: file || null, complete: false, missing: ['the brief file does not exist'] };
  const text = fs.readFileSync(file, 'utf8');
  const field = (name) => {
    const match = new RegExp(`\\*\\*${name}:?\\*\\*\\s*(.+)`, 'i').exec(text);
    return match ? match[1].trim() : null;
  };
  const fields = {
    productType: field('product type'),
    domain: field('domain'),
    users: field('users'),
    job: field('job'),
    identity: field('identity'),
    reference: field('reference'),
  };
  const missing = Object.entries(fields).filter(([, value]) => !value).map(([name]) => name);
  return { path: file, complete: missing.length === 0, fields, missing };
}

export async function audit(args, deps = {}) {
  const readFile = deps.readFile || ((file) => fs.readFileSync(file, 'utf8'));
  const exists = deps.exists || fs.existsSync;
  const checks = [];
  const skipped = [];
  const findings = [];

  const brief = readBrief(args.brief);
  if (!brief.complete) {
    checks.push({ id: 'brief', status: 'skipped', reason: 'step 0 is not done' });
    return { blocked: true, brief, checks, findings, skipped: [{ check: 'every evaluation', reason: 'the brief file is missing or incomplete: ' + (brief.missing || []).join(', ') }] };
  }
  checks.push({ id: 'brief', status: 'measured', reason: 'read once, every stage reads it' });

  const files = args.src.flatMap((dir) => (exists(dir) ? walk(dir) : [])).map((file) => ({ path: file, text: readFile(file) }));
  findings.push(...scanSource(files));
  checks.push({ id: 'slop.source', status: 'measured', reason: `${files.length} source file(s) scanned` });

  let spacing = [...DEFAULT_SPACING];
  if (args.tailwind && exists(args.tailwind)) {
    const read = readSpacing(readFile(args.tailwind));
    spacing = read.scale;
    checks.push({ id: 'tailwind.scale', status: 'measured', reason: `scale read from ${args.tailwind} (${read.source})` });
  } else {
    checks.push({ id: 'tailwind.scale', status: 'skipped', reason: 'no tailwind config given; the default scale was used' });
  }
  findings.push(...offScaleClasses(files, spacing));

  if (args.tokens && exists(args.tokens)) {
    const tokens = /\.css$/i.test(args.tokens) ? cssTokens(readFile(args.tokens)) : JSON.parse(readFile(args.tokens));
    findings.push(...auditTokens(tokens, files.map((file) => file.text).join('\n')));
    checks.push({ id: 'tokens', status: 'measured', reason: /\.css$/i.test(args.tokens) ? 'the css custom properties were audited' : 'the token file was audited' });
  } else {
    checks.push({ id: 'tokens', status: 'skipped', reason: 'no token file given' });
    skipped.push({ check: 'tokens', reason: 'no token file given' });
  }

  const playwright = deps.playwright !== undefined ? deps.playwright : await loadPlaywright();
  const axeSource = deps.axe !== undefined ? deps.axe : await loadAxe();
  let shots = [];
  if (!playwright) {
    checks.push({ id: 'render', status: 'skipped', reason: 'playwright is not installed' });
    skipped.push({ check: 'render matrix, DOM checks and axe', reason: 'playwright is not installed' });
  } else if (!args.url) {
    checks.push({ id: 'render', status: 'skipped', reason: 'no url given' });
    skipped.push({ check: 'render matrix', reason: 'no url was given, so nothing was rendered' });
  } else {
    const cells = [];
    for (const viewport of args.viewports) for (const theme of args.themes) for (const locale of args.locales) cells.push({ viewport, theme, locale });
    const outDir = args.shots || '.audit/shots';
    fs.mkdirSync(outDir, { recursive: true });
    const rendered = await renderMatrix({ chromium: playwright.chromium, url: args.url, cells, outDir, axeSource });
    shots = rendered.shots;
    findings.push(...rendered.findings);
    skipped.push(...rendered.skipped);
    checks.push({ id: 'render', status: 'measured', reason: `${cells.length} cell(s) rendered` });
  }

  const meta = {
    commit: deps.commit || process.env.GITHUB_SHA || null,
    url: args.url || null,
    src: args.src,
    viewports: args.viewports,
    themes: args.themes,
    locales: args.locales,
    node: process.version,
    playwright: playwright ? 'installed' : null,
    axe: axeSource ? 'installed' : null,
  };
  const report = buildReport({ meta, brief, checks, findings, skipped });
  report.shots = shots;
  if (args.prev && exists(args.prev)) report.diff = diffReports(JSON.parse(readFile(args.prev)), report);
  return { blocked: false, report, checks, findings, skipped, brief };
}

// A project that keeps its tokens in CSS custom properties is the common case for
// a Vite app; the JSON token file was the only form the runner accepted before.
function cssTokens(css) {
  const colors = {};
  for (const match of css.matchAll(/(--[a-z0-9-]+)\s*:\s*(#[0-9a-fA-F]{3,8})\b/g)) colors[match[1]] = match[2];
  return { colors };
}

async function main() {
  const args = parseArgs(process.argv);
  if (args.help) {
    console.log('node scripts/audit.mjs --brief .agent/design/page.md --src src [--url http://localhost:3000] [--tokens tokens.json|src/index.css] [--tailwind tailwind.config.js] [--out .audit/report.json] [--prev .audit/last.json] [--strict]');
    return;
  }
  const result = await audit(args);
  if (result.blocked) {
    console.error('step 0 is not done: ' + (result.skipped[0] ? result.skipped[0].reason : 'the brief is missing'));
    process.exitCode = 2;
    return;
  }
  if (args.out) {
    fs.mkdirSync(path.dirname(args.out), { recursive: true });
    fs.writeFileSync(args.out, JSON.stringify(result.report, null, 2));
  }
  for (const line of summaryLines(result.report)) console.log(line);
  if (result.report.diff) console.log(`diff: ${result.report.diff.added} new, ${result.report.diff.fixed} fixed, ${result.report.diff.unchanged} unchanged`);
  if (args.strict && result.findings.some((finding) => finding.severity === 'P0')) process.exitCode = 1;
}

if (import.meta.url === `file://${process.argv[1]}`) {
  main().catch((error) => { console.error(error.message); process.exitCode = 2; });
}
