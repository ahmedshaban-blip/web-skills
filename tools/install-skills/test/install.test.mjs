// Link versus copy, and the check that decides whether the install counted.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { installSkill, verifySkill, findElsewhere } from '../src/install.mjs';

function source() {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'is-src-'));
  const skill = path.join(dir, 'deploy');
  fs.mkdirSync(skill);
  fs.writeFileSync(path.join(skill, 'SKILL.md'), '---\nname: deploy\n---\n\nDo the thing.\n');
  return skill;
}

test('a link verifies through the target path', () => {
  const src = source();
  const target = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'is-tgt-')), 'skills', 'deploy');
  const result = installSkill({ sourceDir: src, targetPath: target, mode: 'link' });
  assert.equal(result.installed, true);
  assert.equal(fs.lstatSync(target).isSymbolicLink(), true);
  assert.equal(verifySkill(target).ok, true);
});

test('a copy is a real directory with its own SKILL.md', () => {
  const src = source();
  const target = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'is-tgt-')), 'skills', 'deploy');
  installSkill({ sourceDir: src, targetPath: target, mode: 'copy' });
  assert.equal(fs.lstatSync(target).isSymbolicLink(), false);
  assert.equal(fs.readFileSync(path.join(target, 'SKILL.md'), 'utf8').includes('Do the thing'), true);
  assert.equal(verifySkill(target).ok, true);
});

test('an existing target is left alone', () => {
  const src = source();
  const target = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'is-tgt-')), 'deploy');
  fs.mkdirSync(target, { recursive: true });
  const result = installSkill({ sourceDir: src, targetPath: target, mode: 'link' });
  assert.equal(result.installed, false);
  assert.match(result.reason, /left alone/);
});

test('the check fails when the skill is not at the path the agent reads', () => {
  const wrong = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'is-wrong-')), 'skills', 'deploy');
  assert.deepEqual(verifySkill(wrong), { ok: false, reason: 'nothing at that path' });

  const empty = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'is-empty-')), 'deploy');
  fs.mkdirSync(empty);
  assert.deepEqual(verifySkill(empty), { ok: false, reason: 'no SKILL.md through that path' });

  const blank = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'is-blank-')), 'deploy');
  fs.mkdirSync(blank);
  fs.writeFileSync(path.join(blank, 'SKILL.md'), '   \n');
  assert.match(verifySkill(blank).reason, /empty/);
});

test('a skill found somewhere else is reported, because that is the trap', () => {
  const home = fs.mkdtempSync(path.join(os.tmpdir(), 'is-home-'));
  const claude = path.join(home, '.claude', 'skills');
  const agents = path.join(home, '.agents', 'skills');
  fs.mkdirSync(path.join(agents, 'deploy'), { recursive: true });
  fs.writeFileSync(path.join(agents, 'deploy', 'SKILL.md'), 'x');
  assert.deepEqual(findElsewhere('deploy', [claude, agents]), [agents]);
});

test('an update refreshes a copy and keeps the user\'s lessons.local.md', () => {
  const src = source();
  const target = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'is-upd-')), 'skills', 'deploy');
  installSkill({ sourceDir: src, targetPath: target, mode: 'copy' });
  const local = path.join(target, 'lessons.local.md');
  fs.writeFileSync(local, '# my log\n\n## 2026-12-29 - mine\n- what went wrong: x\n');
  fs.writeFileSync(path.join(src, 'SKILL.md'), '---\nname: deploy\n---\n\nDo the new thing.\n');
  fs.writeFileSync(path.join(target, 'stale.md'), 'old\n');

  const result = installSkill({ sourceDir: src, targetPath: target, mode: 'copy', update: true });
  assert.equal(result.updated, true);
  assert.equal(result.preserved, true);
  assert.equal(fs.readFileSync(path.join(target, 'SKILL.md'), 'utf8').includes('Do the new thing'), true);
  assert.equal(fs.existsSync(path.join(target, 'stale.md')), false, 'a stale file survived the refresh');
  assert.match(fs.readFileSync(local, 'utf8'), /my log/);
  assert.equal(verifySkill(target).ok, true);
});

test('without --update an existing copy is still left alone', () => {
  const src = source();
  const target = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'is-noup-')), 'skills', 'deploy');
  installSkill({ sourceDir: src, targetPath: target, mode: 'copy' });
  fs.writeFileSync(path.join(target, 'lessons.local.md'), 'mine\n');
  const result = installSkill({ sourceDir: src, targetPath: target, mode: 'copy' });
  assert.equal(result.installed, false);
  assert.match(result.reason, /left alone/);
  assert.equal(fs.readFileSync(path.join(target, 'lessons.local.md'), 'utf8'), 'mine\n');
});

test('an update on a link is a no-op, because the link already sees the source', () => {
  const src = source();
  const target = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'is-updlink-')), 'skills', 'deploy');
  installSkill({ sourceDir: src, targetPath: target, mode: 'link' });
  const result = installSkill({ sourceDir: src, targetPath: target, mode: 'link', update: true });
  assert.equal(result.installed, false);
  assert.equal(fs.lstatSync(target).isSymbolicLink(), true);
});

test('--update refreshes an existing copy without --copy being repeated', () => {
  const src = source();
  const target = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'is-updnocopy-')), 'skills', 'deploy');
  installSkill({ sourceDir: src, targetPath: target, mode: 'copy' });
  fs.writeFileSync(path.join(target, 'lessons.local.md'), '# mine\n');
  fs.writeFileSync(path.join(src, 'SKILL.md'), '---\nname: deploy\n---\n\nDo the newer thing.\n');

  const result = installSkill({ sourceDir: src, targetPath: target, mode: 'link', update: true });
  assert.equal(result.updated, true);
  assert.equal(result.preserved, true);
  assert.equal(fs.readFileSync(path.join(target, 'SKILL.md'), 'utf8').includes('Do the newer thing'), true);
  assert.equal(fs.readFileSync(path.join(target, 'lessons.local.md'), 'utf8'), '# mine\n');
});

test('--update repoints a link that aims at an older copy of the source', () => {
  const src = source();
  const oldSrc = source();
  const target = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'is-relink-')), 'skills', 'deploy');
  fs.mkdirSync(path.dirname(target), { recursive: true });
  fs.symlinkSync(oldSrc, target, 'dir');

  const result = installSkill({ sourceDir: src, targetPath: target, mode: 'link', update: true });
  assert.equal(result.relinked, true);
  assert.equal(fs.realpathSync(target), fs.realpathSync(src));
  assert.equal(verifySkill(target).ok, true);
});
