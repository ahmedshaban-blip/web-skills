#!/usr/bin/env node
// Checks the lessons protocol in this repository: every skill folder has a
// lessons.md, its SKILL.md points at that file exactly once, every entry
// carries the four fields, and no file is over the cap. Fails with the file
// and the field, so the message is the fix.
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';

export const CAP_LINES = 30;
export const SKILL_CAP_LINES = 150;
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
  const skillLines = skillText.split('\n').length - (skillText.endsWith('\n') ? 1 : 0);
  if (skillLines > SKILL_CAP_LINES) {
    warnings.push(`${name}/SKILL.md: ${skillLines} lines, over the ${SKILL_CAP_LINES}-line cap`);
  }
  return { errors, warnings };
}

export function validateRepo(root, deps = {}) {
  const names = skillDirs(root, deps);
  const errors = [];
  const warnings = [];
  for (const name of names) {
    const result = checkSkill(root, name, deps);
    errors.push(...result.errors);
    warnings.push(...result.warnings);
  }
  if (!names.length) errors.push(`${root}: no skill directories found`);
  return { skills: names.length, errors, warnings };
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const root = process.argv[2] || process.cwd();
  const strict = process.argv.includes('--strict');
  const { skills, errors, warnings } = validateRepo(root);
  for (const warning of warnings) console.log(`warning ${warning}`);
  for (const error of errors) console.log(`error   ${error}`);
  const failed = errors.length || (strict && warnings.length);
  console.log(`${skills} skills, ${errors.length} errors, ${warnings.length} warnings`);
  process.exitCode = failed ? 1 : 0;
}
