#!/usr/bin/env node
// Checks the lessons protocol in this repository: every skill folder has a
// lessons.md, its SKILL.md points at that file exactly once, every entry
// carries the four fields, and no rule has left a SKILL.md without a
// declaration. Skills carry no line cap: a long SKILL.md gets a notice, never a
// failure, and the fix for growth is promotion into references/, never deleting
// a rule. Fails with the file and the field, so the message is the fix.
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';

export const CAP_LINES = 30;
// A SKILL.md past this many lines is worth a look, not a failure: the cap is a
// project rule for code, not a rule for a skill. The notice names the file and
// suggests promoting detail into a reference.
export const SIZE_NOTICE_LINES = 150;
export const DECLARATIONS = 'REMOVED-RULES.md';
export const MATCH_THRESHOLD = 0.7;
export const STOPWORDS = new Set([
  'the', 'and', 'for', 'with', 'that', 'this', 'from', 'into', 'your', 'when',
  'then', 'than', 'them', 'they', 'their', 'its', 'not', 'but', 'are', 'was',
  'were', 'has', 'have', 'had', 'you', 'his', 'her', 'she', 'him', 'one', 'two',
  'per', 'each', 'every', 'only', 'also', 'just', 'any', 'all', 'can', 'must',
  'should', 'will', 'would', 'may', 'before', 'after', 'over', 'under', 'more',
  'less', 'what', 'which', 'who', 'how', 'why', 'out', 'own', 'same', 'such',
  'like', 'onto', 'than', 'too', 'very', 'via', 'yet', 'the', 'a', 'an', 'of',
  'to', 'in', 'on', 'at', 'by', 'as', 'is', 'it', 'be', 'or', 'if', 'so', 'do',
]);
export const POINTER = '](lessons.md)';
export const FIELDS = ['what went wrong', 'the fix', 'cause', 'trigger'];
export const CAUSES = [
  "the skill's rule was wrong",
  'the thing it works on changed',
  'the agent took a shortcut',
];

export function skillDirs(root, { readdir = fs.readdirSync, exists = fs.existsSync } = {}) {
  return readdir(root, { withFileTypes: true })
    .filter((entry) => entry.isDirectory())
    .map((entry) => entry.name)
    .filter((name) => exists(path.join(root, name, 'SKILL.md')))
    .sort();
}

// One entry is a "## " heading and the four fields under it.
export function parseEntries(text) {
  const lines = text.split('\n');
  const entries = [];
  let current = null;
  let entryLineCount = 0;
  for (const line of lines) {
    if (line.startsWith('## ')) {
      current = { title: line.slice(3).trim(), fields: {}, line };
      entries.push(current);
      entryLineCount += 1;
      continue;
    }
    if (!current) continue;
    entryLineCount += 1;
    const match = /^-\s+([a-z ]+):\s*(.*)$/i.exec(line);
    if (match) current.fields[match[1].trim().toLowerCase()] = match[2].trim();
  }
  return { entries, entryLineCount: entries.length ? entryLineCount : 0 };
}

// A lessons.local.md is the user's own log. It is allowed to exist, and it must
// never be tracked: a committed one hands the user's raw notes to everyone who
// installs the repository, and collides on the next update.
export function isTracked(root, name, { run = execFileSync } = {}) {
  try {
    const out = run('git', ['ls-files', '--error-unmatch', '--', `${name}/lessons.local.md`], {
      cwd: root,
      stdio: ['ignore', 'pipe', 'ignore'],
    });
    return String(out).trim().length > 0;
  } catch {
    return false;
  }
}

// A rule line is a list item or a table row. Headings, prose, frontmatter and
// fenced code are structure, not rules, and are not compared.
export function ruleLines(text) {
  const lines = text.split('\n');
  const out = [];
  let fence = false;
  lines.forEach((line, index) => {
    if (line.trim().startsWith('```')) { fence = !fence; return; }
    if (fence) return;
    const trimmed = line.trim();
    if (!trimmed) return;
    const isItem = /^([*-]|\d+\.)\s+\S/.test(trimmed);
    const isRow = trimmed.startsWith('|') && trimmed.endsWith('|') && !/^\|[\s:-]+\|/.test(trimmed)
      && !/^\|\s*path\s*\|/i.test(trimmed) && !/^\|\s*step\s*\|/i.test(trimmed);
    if (!isItem && !isRow) return;
    const tokens = words(trimmed);
    if (tokens.length < 2) return;
    out.push({ line: trimmed, index: index + 1, tokens });
  });
  return out;
}

export function words(text) {
  return String(text).toLowerCase()
    .replace(/[`*_|#>\[\](){}:;,.!?"'’“”]/g, ' ')
    .split(/\s+/)
    .filter((word) => word.length >= 4 && !STOPWORDS.has(word));
}

// The same rule, reworded, keeps most of its words in one line. Below the
// threshold it counts as gone and needs a declaration.
export function stillPresent(rule, candidates) {
  if (!rule.tokens.length) return true;
  for (const candidate of candidates) {
    const pool = new Set(candidate.tokens);
    let hits = 0;
    for (const token of rule.tokens) if (pool.has(token)) hits += 1;
    if (hits / rule.tokens.length >= MATCH_THRESHOLD) return true;
  }
  return false;
}

export function parseDeclarations(text) {
  const rows = [];
  for (const line of text.split('\n')) {
    const trimmed = line.trim();
    if (!trimmed.startsWith('|') || !trimmed.endsWith('|')) continue;
    if (/^\|[\s:-]+\|/.test(trimmed)) continue;
    const cells = trimmed.slice(1, -1).split('|').map((cell) => cell.trim());
    if (cells.length < 3) continue;
    if (/^skill$/i.test(cells[0])) continue;
    rows.push({ skill: cells[0].replace(/`/g, ''), rule: cells[1], went: cells[2], why: cells[3] || '', date: cells[4] || '' });
  }
  return rows;
}

function declared(declarations, skill, rule) {
  for (const entry of declarations) {
    if (entry.skill && entry.skill !== skill) continue;
    const entryTokens = words(entry.rule);
    if (!entryTokens.length) continue;
    const pool = new Set(rule.tokens);
    let hits = 0;
    for (const token of entryTokens) if (pool.has(token)) hits += 1;
    const overlap = hits / Math.max(entryTokens.length, rule.tokens.length);
    if (overlap >= MATCH_THRESHOLD) return entry;
  }
  return null;
}

export function checkRemovedRules(root, names, deps = {}) {
  const base = deps.base || null;
  const read = deps.read || ((file) => fs.readFileSync(file, 'utf8'));
  const exists = deps.exists || fs.existsSync;
  const showFile = deps.showFile || ((ref, relPath) => execFileSync('git', ['show', `${ref}:${relPath}`], {
    cwd: root, stdio: ['ignore', 'pipe', 'ignore'],
  }).toString());
  const errors = [];
  const notices = [];
  const skipped = [];

  const declarationsFile = path.join(root, DECLARATIONS);
  const declarations = exists(declarationsFile) ? parseDeclarations(read(declarationsFile)) : [];
  if (!exists(declarationsFile)) {
    notices.push(`${DECLARATIONS} is missing: no removal can be declared, so every removed rule will fail`);
  }
  if (!base) {
    skipped.push(`removed-rule check: no base ref given (--base <ref>), so nothing was compared`);
    return { errors, notices, skipped };
  }

  for (const name of names) {
    const currentPath = path.join(root, name, 'SKILL.md');
    let previous;
    try {
      previous = showFile(base, `${name}/SKILL.md`);
    } catch {
      notices.push(`${name}/SKILL.md is new since ${base}, so there is nothing to compare`);
      continue;
    }
    const current = read(currentPath);
    const candidates = ruleLines(current);
    for (const rule of ruleLines(previous)) {
      if (stillPresent(rule, candidates)) continue;
      const entry = declared(declarations, name, rule);
      if (entry) {
        if (/^reworded/i.test(entry.went)) {
          const next = entry.went.includes('->') ? entry.went.split('->').slice(1).join('->') : '';
          const found = stillPresent({ tokens: words(next) }, candidates);
          if (!found) {
            errors.push(`${name}/SKILL.md: the rule on line ${rule.index} of ${base} is declared reworded in ${DECLARATIONS}, but the new wording is not in the file`);
          }
        }
        continue;
      }
      errors.push(`${name}/SKILL.md: the rule on line ${rule.index} of ${base} is gone and is not declared in ${DECLARATIONS}: "${rule.line.slice(0, 70)}"`);
    }
  }
  return { errors, notices, skipped };
}

export function checkSkill(root, name, deps = {}) {
  const read = deps.read || ((p) => fs.readFileSync(p, 'utf8'));
  const exists = deps.exists || fs.existsSync;
  const tracked = deps.tracked || ((rootDir, skillName) => isTracked(rootDir, skillName, deps));
  const errors = [];
  const warnings = [];
  const skillFile = path.join(root, name, 'SKILL.md');
  const lessonsFile = path.join(root, name, 'lessons.md');
  const localFile = path.join(root, name, 'lessons.local.md');

  if (exists(localFile) && tracked(root, name)) {
    errors.push(`${name}/lessons.local.md: tracked by git, it is the user's private log and must stay ignored`);
  }

  if (!exists(lessonsFile)) {
    errors.push(`${name}/lessons.md: missing`);
  } else {
    const { entries, entryLineCount } = parseEntries(read(lessonsFile));
    for (const entry of entries) {
      for (const field of FIELDS) {
        if (!entry.fields[field]) {
          errors.push(`${name}/lessons.md: "${entry.title}" has no "${field}"`);
        }
      }
      const cause = entry.fields.cause;
      if (cause && !CAUSES.includes(cause.toLowerCase())) {
        errors.push(`${name}/lessons.md: "${entry.title}" cause "${cause}" is not one of: ${CAUSES.join(' / ')}`);
      }
    }
    if (entryLineCount > CAP_LINES) {
      errors.push(`${name}/lessons.md: ${entryLineCount} entry lines, cap is ${CAP_LINES}`);
    }
  }

  const skillText = read(skillFile);
  const pointers = skillText.split('\n').filter((line) => line.includes(POINTER)).length;
  if (pointers !== 1) {
    errors.push(`${name}/SKILL.md: ${pointers} lines point at lessons.md, expected exactly 1`);
  }
  const notices = [];
  const skillLines = skillText.split('\n').length - (skillText.endsWith('\n') ? 1 : 0);
  if (skillLines > SIZE_NOTICE_LINES) {
    notices.push(`${name}/SKILL.md: ${skillLines} lines. Skills carry no line cap; this is the point where promoting detail into references/ pays off. Never delete a rule to make room: move it and leave a pointer.`);
  }
  return { errors, warnings, notices };
}

export function validateRepo(root, deps = {}) {
  const names = skillDirs(root, deps);
  const errors = [];
  const warnings = [];
  const notices = [];
  const skipped = [];
  for (const name of names) {
    const result = checkSkill(root, name, deps);
    errors.push(...result.errors);
    warnings.push(...result.warnings);
    notices.push(...(result.notices || []));
  }
  if (!names.length) errors.push(`${root}: no skill directories found`);
  const removed = deps.checkRemovedRules === false
    ? { errors: [], notices: [], skipped: [] }
    : checkRemovedRules(root, names, deps);
  errors.push(...removed.errors);
  notices.push(...removed.notices);
  skipped.push(...removed.skipped);
  return { skills: names.length, errors, warnings, notices, skipped };
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const args = process.argv.slice(2);
  const baseFlag = args.indexOf('--base');
  const root = args.find((arg) => !arg.startsWith('--') && (baseFlag === -1 || arg !== args[baseFlag + 1])) || process.cwd();
  const base = baseFlag === -1 ? 'origin/main' : args[baseFlag + 1];
  const strict = args.includes('--strict');
  const { skills, errors, warnings, notices, skipped } = validateRepo(root, { base });
  for (const note of notices) console.log(`notice  ${note}`);
  for (const warning of warnings) console.log(`warning ${warning}`);
  for (const skip of skipped) console.log(`skipped ${skip}`);
  for (const error of errors) console.log(`error   ${error}`);
  const failed = errors.length || (strict && warnings.length);
  console.log(`${skills} skills, ${errors.length} errors, ${warnings.length} warnings, ${notices.length} notices`);
  process.exitCode = failed ? 1 : 0;
}
