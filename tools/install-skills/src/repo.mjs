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

// The cache is a clone, and a clone left alone answers with the commit it was
// made from forever. A skill added to the repository after the first install
// would then never be seen: the run lists the old skills, says "already there,
// left alone" for each of them, and never learns the new folder exists. So an
// existing cache is fetched and reset to the remote head before it is read.
// When that fails (no network, a repository that moved) the clone that is
// there is still used, and the run says it could not refresh instead of
// pretending it is current.
export function refreshClone(target, { run = spawnSync } = {}) {
  const fetch = run('git', ['-C', target, 'fetch', '--depth', '1', 'origin', 'HEAD'], { encoding: 'utf8' });
  if (fetch.error || fetch.status !== 0) {
    return { refreshed: false, reason: (fetch.stderr || fetch.error?.message || '').trim() || 'git fetch failed' };
  }
  const reset = run('git', ['-C', target, 'reset', '--hard', 'FETCH_HEAD'], { encoding: 'utf8' });
  if (reset.error || reset.status !== 0) {
    return { refreshed: false, reason: (reset.stderr || reset.error?.message || '').trim() || 'git reset failed' };
  }
  return { refreshed: true, reason: null };
}

export function resolveRepo(input, { exists = fs.existsSync, cache = cacheRoot(), run = spawnSync } = {}) {
  if (!input) throw new Error('give a repository (owner/repo) or a local path');
  if (exists(input)) {
    return { root: path.resolve(input), source: 'local', cloned: false, refreshed: false, warning: null };
  }
  if (!isRepoSpec(input)) {
    throw new Error(`not a local path and not owner/repo: ${input}`);
  }
  const [owner, repo] = input.split('/');
  const target = path.join(cache, `${owner}__${repo}`);
  if (exists(path.join(target, '.git'))) {
    const { refreshed, reason } = refreshClone(target, { run });
    return {
      root: target,
      source: `https://github.com/${input}`,
      cloned: false,
      refreshed,
      warning: refreshed ? null : `the cached clone at ${target} could not be refreshed (${reason}); using what is already there`,
    };
  }
  fs.mkdirSync(cache, { recursive: true });
  const result = run('git', ['clone', '--depth', '1', `https://github.com/${input}.git`, target], { encoding: 'utf8' });
  if (result.error || result.status !== 0) {
    throw new Error(`git clone failed for ${input}: ${(result.stderr || result.error?.message || '').trim()}`);
  }
  return { root: target, source: `https://github.com/${input}`, cloned: true, refreshed: true, warning: null };
}
