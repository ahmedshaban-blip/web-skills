#!/usr/bin/env node
// Install the skills of a repository into the agents on this machine.
// See README.md for the agents, the paths and the flags.
import readline from 'node:readline/promises';
import { stdin, stdout } from 'node:process';
import { main } from './src/cli.mjs';

const argv = process.argv.slice(2);
const interactive = !argv.some((arg) => arg.startsWith('--agents') || arg === '--all' || arg === '--list');
const rl = interactive ? readline.createInterface({ input: stdin, output: stdout }) : null;
const ask = rl ? (question) => rl.question(question) : null;

main(argv, { ask })
  .then((code) => {
    if (rl) rl.close();
    process.exitCode = code;
  })
  .catch((error) => {
    if (rl) rl.close();
    console.error(`error: ${error.message}`);
    process.exitCode = 1;
  });
