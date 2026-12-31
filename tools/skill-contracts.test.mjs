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
