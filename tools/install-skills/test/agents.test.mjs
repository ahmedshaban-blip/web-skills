// Detection against a fake home directory: what the machine has decides, and
// an agent that is not there is still listed.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { detectAgents, AGENTS } from '../src/agents.mjs';

function fakeHome(dirs) {
  const home = fs.mkdtempSync(path.join(os.tmpdir(), 'is-home-'));
  for (const dir of dirs) fs.mkdirSync(path.join(home, dir), { recursive: true });
  return home;
}

test('a config directory means installed, and the path is the documented one', () => {
  const home = fakeHome(['.claude', path.join('.config', 'opencode'), '.cursor']);
  const rows = detectAgents(home, { bin: () => false });
  const byId = Object.fromEntries(rows.map((row) => [row.id, row]));
  assert.equal(byId['claude-code'].installed, true);
  assert.equal(byId['claude-code'].skillsPath, path.join(home, '.claude', 'skills'));
  assert.equal(byId['opencode'].installed, true);
  assert.equal(byId['opencode'].skillsPath, path.join(home, '.config', 'opencode', 'skills'));
  assert.equal(byId['cursor'].installed, true);
  assert.equal(byId['codex'].installed, false);
});

test('a binary on PATH also counts, and an absent agent is still a row', () => {
  const home = fakeHome([]);
  const rows = detectAgents(home, { bin: (name) => name === 'codex' });
  const codex = rows.find((row) => row.id === 'codex');
  assert.equal(codex.installed, true);
  assert.equal(rows.length, AGENTS.length);
  assert.ok(rows.every((row) => typeof row.skillsPath === 'string' && row.skillsPath.startsWith(home)));
});

test('pathExists is about the skills directory, not the agent', () => {
  const home = fakeHome(['.claude']);
  fs.mkdirSync(path.join(home, '.claude', 'skills'));
  const claude = detectAgents(home, { bin: () => false }).find((row) => row.id === 'claude-code');
  assert.equal(claude.pathExists, true);
});

test('every agent carries the doc its path came from', () => {
  for (const agent of AGENTS) {
    assert.match(agent.doc, /^https:\/\//, `${agent.id} has no doc url`);
  }
});
