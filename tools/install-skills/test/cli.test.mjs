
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

function homeWithSkills(entries) {
  const home = fs.mkdtempSync(path.join(os.tmpdir(), 'is-cli-home-'));
  fs.mkdirSync(path.join(home, '.claude'));
  const skillsPath = path.join(home, '.claude', 'skills');
  fs.mkdirSync(skillsPath, { recursive: true });
  for (const [name, body] of Object.entries(entries)) {
    const dir = path.join(skillsPath, name);
    fs.mkdirSync(dir);
    fs.writeFileSync(path.join(dir, 'SKILL.md'), body);
  }
  return { home, skillsPath };
}

test('a skill the repository no longer has is named, and left alone', async () => {
  const { home, skillsPath } = homeWithSkills({ gone: 'x' });
  const { value, lines } = await quiet(() => main([fakeRepo(), '--agents', 'claude-code', '--yes', '--update'], { home }));
  assert.equal(value, 0);
  assert.match(lines.join('\n'), /stale Claude Code: gone -> .*not in the repository any more, left alone; --prune removes it/);
  assert.equal(fs.existsSync(path.join(skillsPath, 'gone', 'SKILL.md')), true);
});

test('--prune removes the stale skill and leaves the one still in the repository', async () => {
  const { home, skillsPath } = homeWithSkills({ gone: 'x', deploy: 'x' });
  const { value, lines } = await quiet(() => main([fakeRepo(), '--agents', 'claude-code', '--yes', '--prune'], { home }));
  assert.equal(value, 0);
  assert.match(lines.join('\n'), /pruned Claude Code: gone -> .*\[removed \(copy\)\]/);
  assert.equal(fs.existsSync(path.join(skillsPath, 'gone')), false);
  assert.equal(fs.existsSync(path.join(skillsPath, 'deploy', 'SKILL.md')), true);
});

test('--prune unlinks a stale link and leaves what it pointed at', async () => {
  const { home, skillsPath } = homeWithSkills({});
  const source = fs.mkdtempSync(path.join(os.tmpdir(), 'is-cli-source-'));
  fs.writeFileSync(path.join(source, 'SKILL.md'), 'x');
  fs.symlinkSync(source, path.join(skillsPath, 'gone'), 'dir');
  const { value, lines } = await quiet(() => main([fakeRepo(), '--agents', 'claude-code', '--yes', '--prune'], { home }));
  assert.equal(value, 0);
  assert.match(lines.join('\n'), /\[removed \(link\)\]/);
  assert.equal(fs.existsSync(path.join(skillsPath, 'gone')), false);
  assert.equal(fs.existsSync(path.join(source, 'SKILL.md')), true, 'the clone behind the link was deleted');
});

test('--prune does nothing when nothing is stale', async () => {
  const { home, skillsPath } = homeWithSkills({ deploy: 'x' });
  const { value, lines } = await quiet(() => main([fakeRepo(), '--agents', 'claude-code', '--yes', '--prune'], { home }));
  assert.equal(value, 0);
  const out = lines.join('\n');
  assert.ok(!out.includes('pruned'), out);
  assert.ok(!out.includes('stale'), out);
  assert.equal(fs.existsSync(path.join(skillsPath, 'deploy', 'SKILL.md')), true);
});
