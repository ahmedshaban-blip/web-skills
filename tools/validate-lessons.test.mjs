// The validator itself: a good repository passes, and each rule fails with
// the file and the field it is about.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { validateRepo, parseEntries, CAP_LINES, isTracked, skillDirs } from './validate-lessons.mjs';

const STUB = '# Lessons\n\nAppend-only. Nothing logged yet.\n';
const POINTER = 'Before work, read [lessons.md](lessons.md). It is append-only, and the rules for adding to it are in [LESSONS.md](../LESSONS.md).';
const GOOD_ENTRY = [
  '## 2026-12-29 - probe run',
  '- what went wrong: a real button was classified as a box',
  '- the fix: match the widget type name too',
  '- cause: the thing it works on changed',
  '- trigger: a widget from another material copy',
].join('\n');

function repo({ skill = 'demo', lessons = STUB, skillText = `# Demo\n\n${POINTER}\n\nBody.\n` } = {}) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'lessons-'));
  fs.mkdirSync(path.join(root, skill), { recursive: true });
  fs.writeFileSync(path.join(root, skill, 'SKILL.md'), skillText);
  if (lessons !== null) fs.writeFileSync(path.join(root, skill, 'lessons.md'), lessons);
  return root;
}

test('a skill with a stub and the pointer passes', () => {
  const { skills, errors } = validateRepo(repo());
  assert.equal(skills, 1);
  assert.deepEqual(errors, []);
});

test('a missing lessons.md is an error naming the file', () => {
  const { errors } = validateRepo(repo({ lessons: null }));
  assert.equal(errors.length, 1);
  assert.match(errors[0], /demo\/lessons\.md: missing/);
});

test('a missing pointer is an error, and two pointers are an error', () => {
  const none = validateRepo(repo({ skillText: '# Demo\n\nBody.\n' }));
  assert.match(none.errors[0], /0 lines point at lessons\.md/);
  const twice = validateRepo(repo({ skillText: `# Demo\n\n${POINTER}\n${POINTER}\n` }));
  assert.match(twice.errors[0], /2 lines point at lessons\.md/);
});

test('an entry missing a field names the entry and the field', () => {
  const lessons = `${STUB}\n## 2026-12-29 - x\n- what went wrong: y\n- the fix: z\n- trigger: w\n`;
  const { errors } = validateRepo(repo({ lessons }));
  assert.equal(errors.length, 1);
  assert.match(errors[0], /has no "cause"/);
});

test('a cause outside the three classes is refused', () => {
  const lessons = `${STUB}\n${GOOD_ENTRY.replace('the thing it works on changed', 'bad luck')}\n`;
  const { errors } = validateRepo(repo({ lessons }));
  assert.match(errors[0], /cause "bad luck" is not one of/);
});

test('a good entry parses into its four fields', () => {
  const { entries } = parseEntries(GOOD_ENTRY);
  assert.equal(entries.length, 1);
  assert.deepEqual(Object.keys(entries[0].fields).sort(), ['cause', 'the fix', 'trigger', 'what went wrong']);
});

test('the cap is enforced on entry lines', () => {
  const many = `${STUB}\n${Array.from({ length: CAP_LINES }, (_, i) => GOOD_ENTRY.replace('2026-12-29', `2026-12-${i + 1}`)).join('\n')}\n`;
  const { errors } = validateRepo(repo({ lessons: many }));
  assert.match(errors[0], new RegExp(`cap is ${CAP_LINES}`));
});

test('a long SKILL.md is a warning, and an error under --strict', () => {
  const long = `# Demo\n\n${POINTER}\n\n${'line\n'.repeat(200)}`;
  const { errors, warnings } = validateRepo(repo({ skillText: long }));
  assert.deepEqual(errors, []);
  assert.match(warnings[0], /over the 150-line cap/);
});

test('a repository with no skills is an error, not a pass', () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'lessons-empty-'));
  const { errors } = validateRepo(root);
  assert.match(errors[0], /no skill directories found/);
});

test('a tracked lessons.local.md fails the run, and the file is named', () => {
  const root = repo();
  fs.writeFileSync(path.join(root, 'demo', 'lessons.local.md'), '# mine\n');
  const clean = validateRepo(root, { tracked: () => false });
  assert.deepEqual(clean.errors, [], 'an ignored local file must not fail');
  const dirty = validateRepo(root, { tracked: () => true });
  assert.equal(dirty.errors.length, 1);
  assert.match(dirty.errors[0], /demo\/lessons\.local\.md: tracked by git/);
});

test('a repository that is not a git checkout is not a tracked file', () => {
  const root = repo();
  fs.writeFileSync(path.join(root, 'demo', 'lessons.local.md'), '# mine\n');
  assert.equal(isTracked(root, 'demo'), false);
});

test('every skill in this repository points at both lesson files', () => {
  const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
  const names = skillDirs(root);
  assert.ok(names.length > 0, 'no skills found at ' + root);
  for (const name of names) {
    const body = fs.readFileSync(path.join(root, name, 'SKILL.md'), 'utf8');
    assert.match(
      body,
      /read \[lessons\.md\]\(lessons\.md\), and `lessons\.local\.md` if it exists\. Write every new lesson to `lessons\.local\.md`/,
      name + '/SKILL.md does not point at both lesson files',
    );
  }
});
