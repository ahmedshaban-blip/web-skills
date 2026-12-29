// Where the skills come from: a local checkout the caller already has, or a
// shallow clone of a GitHub repository kept in a cache directory.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';

export function cacheRoot(env = process.env, platform = process.platform) {
  const base = env.XDG_CACHE_HOME ||
    (platform === 'win32' ? (env.LOCALAPPDATA || path.join(os.homedir(), 'AppData', 'Local')) : path.join(os.homedir(), '.cache'));
  return path.join(base, 'install-skills');
}

export function isRepoSpec(input) {
  return /^[\w.-]+\/[\w.-]+$/.test(input);
}

export function resolveRepo(input, { exists = fs.existsSync, cache = cacheRoot(), run = spawnSync } = {}) {
  if (!input) throw new Error('give a repository (owner/repo) or a local path');
  if (exists(input)) {
    return { root: path.resolve(input), source: 'local', cloned: false };
  }
  if (!isRepoSpec(input)) {
    throw new Error(`not a local path and not owner/repo: ${input}`);
  }
  const [owner, repo] = input.split('/');
  const target = path.join(cache, `${owner}__${repo}`);
  if (exists(path.join(target, '.git'))) {
    return { root: target, source: `https://github.com/${input}`, cloned: false };
  }
  fs.mkdirSync(cache, { recursive: true });
  const result = run('git', ['clone', '--depth', '1', `https://github.com/${input}.git`, target], { encoding: 'utf8' });
  if (result.error || result.status !== 0) {
    throw new Error(`git clone failed for ${input}: ${(result.stderr || result.error?.message || '').trim()}`);
  }
  return { root: target, source: `https://github.com/${input}`, cloned: true };
}
