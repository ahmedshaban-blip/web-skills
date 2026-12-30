// The package contract: the bin resolves, --help works through it, and the
// README's three commands are the ones the code actually accepts.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../..');
const PKG = JSON.parse(fs.readFileSync(path.join(ROOT, 'package.json'), 'utf8'));
const BIN = Object.values(PKG.bin || {})[0];

test('the package exposes exactly one bin, and it is the installer', () => {
  assert.equal(Object.values(PKG.bin || {}).length, 1);
  const target = path.join(ROOT, BIN);
  assert.ok(fs.existsSync(target), BIN + ' does not exist');
  assert.ok(fs.readFileSync(target, 'utf8').startsWith('#!/usr/bin/env node'), 'the bin needs a node shebang');
  assert.ok(PKG.files.some((entry) => BIN.startsWith(entry.replace(/\/$/, ''))), 'the bin must be inside files[]');
  assert.equal(PKG.private, true, 'the package is not published');
  assert.equal(PKG.license, 'UNLICENSED', 'the repository has no licence, so the package must not claim one');
});

test('--help works through the bin, with no prompt and exit 0', () => {
  const out = execFileSync(process.execPath, [path.join(ROOT, BIN), '--help'], { encoding: 'utf8' });
  assert.match(out, /install-skills - install a repository's skills/);
  for (const flag of ['--list', '--agents', '--all', '--copy', '--update', '--yes', '--force']) {
    assert.ok(out.includes(flag), 'help does not mention ' + flag);
  }
});

test('the README carries the three entry points, and each matches the code', () => {
  const readme = fs.readFileSync(path.join(ROOT, 'README.md'), 'utf8');
  assert.match(readme, /npx skills add ahmedshaban-blip\/(flutter|web)-skills/);
  assert.match(readme, /npx github:ahmedshaban-blip\/(flutter|web)-skills/);
  assert.ok(readme.includes('node ' + BIN), 'the local command must use the bin path: ' + BIN);
  assert.match(readme, /node \.\\tools\\install-skills\\install-skills\.mjs/, 'no Windows example');
  assert.match(readme, /lessons\.local\.md/, 'the README must say what happens to local lessons');
  assert.match(readme, /relative to the working directory/, 'the README must explain the local failure');
});
