// Selection parsing and the flag surface: an explicit selection or nothing.
import test from 'node:test';
import assert from 'node:assert/strict';
import { parseSelection, parseArgs } from '../src/cli.mjs';

test('numbers pick rows, a picks all, empty picks none', () => {
  assert.deepEqual(parseSelection('1,3', 4), [0, 2]);
  assert.deepEqual(parseSelection(' 2 ', 4), [1]);
  assert.deepEqual(parseSelection('a', 3), [0, 1, 2]);
  assert.deepEqual(parseSelection('', 3), []);
  assert.deepEqual(parseSelection('3,1,3', 3), [0, 2]);
});

test('a number that is not on the table is an error, not a guess', () => {
  assert.throws(() => parseSelection('9', 4), /no agent number 9/);
  assert.throws(() => parseSelection('0', 4), /no agent number 0/);
  assert.throws(() => parseSelection('x', 4), /no agent number x/);
});

test('flags map to one selection', () => {
  assert.deepEqual(parseArgs(['acme/skills', '--agents=claude-code,codex']).agents, ['claude-code', 'codex']);
  assert.deepEqual(parseArgs(['acme/skills', '--agents', 'claude-code,codex']).agents, ['claude-code', 'codex']);
  assert.throws(() => parseArgs(['acme/skills', '--agents']), /needs a value/);
  assert.equal(parseArgs(['acme/skills', '--all']).all, true);
  assert.equal(parseArgs(['acme/skills', '--copy']).copy, true);
  assert.equal(parseArgs(['acme/skills', '--yes']).yes, true);
  assert.equal(parseArgs(['acme/skills', '--list']).list, true);
  assert.equal(parseArgs(['./local']).target, './local');
  assert.equal(parseArgs(['--help']).help, true);
  assert.equal(parseArgs(['-h']).help, true);
  assert.equal(parseArgs(['acme/skills', '--force']).force, true);
});

test('conflicting or unknown flags are refused', () => {
  assert.throws(() => parseArgs(['acme/skills', '--all', '--agents=codex']), /--agents names the agents .*--all means every installed agent/);
  assert.throws(() => parseArgs(['acme/skills', '--nope']), /unknown flag/);
});
