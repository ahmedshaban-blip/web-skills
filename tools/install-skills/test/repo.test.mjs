// A repository is a local path when one exists, and a shallow clone otherwise.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { resolveRepo, isRepoSpec } from '../src/repo.mjs';
import { listSkills } from '../src/skills.mjs';

test('a local path is used as it is, without cloning', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'is-repo-'));
  let called = false;
  const result = resolveRepo(dir, { run: () => { called = true; } });
  assert.equal(result.source, 'local');
  assert.equal(result.cloned, false);
  assert.equal(called, false);
});

test('owner/repo is cloned shallow into the cache', () => {
  const cache = fs.mkdtempSync(path.join(os.tmpdir(), 'is-cache-'));
  const calls = [];
  const run = (cmd, args) => {
    calls.push([cmd, ...args]);
    fs.mkdirSync(path.join(cache, 'acme__skills', '.git'), { recursive: true });
    return { status: 0, stderr: '' };
  };
  const result = resolveRepo('acme/skills', { cache, run });
  assert.equal(result.cloned, true);
  assert.equal(calls[0][0], 'git');
  assert.ok(calls[0].includes('--depth'));
  assert.equal(calls[0].at(-1), path.join(cache, 'acme__skills'));
});

test('a failed clone says why', () => {
  const cache = fs.mkdtempSync(path.join(os.tmpdir(), 'is-cache-'));
  const run = () => ({ status: 128, stderr: 'repository not found' });
  assert.throws(() => resolveRepo('acme/missing', { cache, run }), /repository not found/);
});

test('neither a path nor owner/repo is refused', () => {
  assert.equal(isRepoSpec('acme/skills'), true);
  assert.equal(isRepoSpec('/tmp/x'), false);
  assert.throws(() => resolveRepo('/nope/nowhere'), /not a local path/);
});

test('skills are directories holding a SKILL.md, at the root or under skills/', () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'is-repo-'));
  for (const dir of ['deploy', 'review', path.join('skills', 'nested'), 'not-a-skill']) {
    fs.mkdirSync(path.join(root, dir), { recursive: true });
  }
  for (const dir of ['deploy', 'review', path.join('skills', 'nested')]) {
    fs.writeFileSync(path.join(root, dir, 'SKILL.md'), 'x');
  }
  const names = listSkills(root).map((skill) => skill.name);
  // Root skills first, then skills/, each sorted.
  assert.deepEqual(names, ['deploy', 'review', 'nested']);
});
