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
