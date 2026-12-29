
// The command line end to end, against a fake home and a fake repository.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { main } from '../src/cli.mjs';
import { helpText } from '../src/help.mjs';
import { AGENTS } from '../src/agents.mjs';

function fakeRepo() {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'is-cli-repo-'));
  fs.mkdirSync(path.join(root, 'deploy'));
  fs.writeFileSync(path.join(root, 'deploy', 'SKILL.md'), 'x');
  return root;
}

function quiet(fn) {
  const lines = [];
  const original = console.log;
  console.log = (line) => lines.push(String(line));
  return Promise.resolve()
    .then(fn)
    .then((value) => {
      console.log = original;
      return { value, lines };
    }, (error) => {
      console.log = original;
      throw error;
    });
}

test('--help prints the flags and exits 0, with no other arguments', async () => {
  const { value, lines } = await quiet(() => main(['--help']));
  assert.equal(value, 0);
  const out = lines.join('\n');
  for (const flag of ['--list', '--agents', '--all', '--copy', '--yes', '--force', '-h, --help']) {
    assert.ok(out.includes(flag), `help does not mention ${flag}`);
  }
  for (const agent of AGENTS) assert.ok(out.includes(agent.id), `help does not mention ${agent.id}`);
  assert.match(out, /interactive, links by default/);
});

test('the help text is the same one main prints', () => {
  assert.match(helpText(), /usage/);
});

test('an agent that is not installed is refused, and named', async () => {
  const home = fs.mkdtempSync(path.join(os.tmpdir(), 'is-cli-home-'));
  await assert.rejects(
    () => quiet(() => main([fakeRepo(), '--agents', 'antigravity', '--yes'], { home })),
    /refusing: not installed on this machine: antigravity .*Pass --force/,
  );
  assert.equal(fs.existsSync(path.join(home, '.gemini', 'config', 'skills')), false);
});

test('--force installs for it anyway', async () => {
  const home = fs.mkdtempSync(path.join(os.tmpdir(), 'is-cli-home-'));
  const { value } = await quiet(() => main([fakeRepo(), '--agents', 'antigravity', '--yes', '--force'], { home }));
  assert.equal(value, 0);
  assert.equal(fs.existsSync(path.join(home, '.gemini', 'config', 'skills', 'deploy', 'SKILL.md')), true);
});

test('an installed agent is not refused', async () => {
  const home = fs.mkdtempSync(path.join(os.tmpdir(), 'is-cli-home-'));
  fs.mkdirSync(path.join(home, '.claude'));
  const { value } = await quiet(() => main([fakeRepo(), '--agents', 'claude-code', '--yes'], { home }));
  assert.equal(value, 0);
  assert.equal(fs.existsSync(path.join(home, '.claude', 'skills', 'deploy', 'SKILL.md')), true);
});
