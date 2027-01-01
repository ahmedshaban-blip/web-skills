// The command line: arguments in, table out, install, verify, report.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { detectAgents } from './agents.mjs';
import { helpText } from './help.mjs';
import { listSkills } from './skills.mjs';
import { resolveRepo } from './repo.mjs';
import { installSkill, verifySkill, findElsewhere, findStale, removeStale } from './install.mjs';

export function parseArgs(argv) {
  const options = { target: null, agents: null, all: false, copy: false, update: false, prune: false, list: false, yes: false, force: false, help: false };
  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    const value = () => {
      const next = argv[i + 1];
      if (next === undefined || next.startsWith('-')) throw new Error(`${arg} needs a value`);
      i += 1;
      return next;
    };
    if (arg === '--help' || arg === '-h') options.help = true;
    else if (arg === '--force') options.force = true;
    else if (arg === '--all') options.all = true;
    else if (arg === '--copy') options.copy = true;
    else if (arg === '--update') options.update = true;
    else if (arg === '--prune') options.prune = true;
    else if (arg === '--list') options.list = true;
    else if (arg === '--yes' || arg === '-y') options.yes = true;
    else if (arg === '--agents') options.agents = value().split(',').map((s) => s.trim()).filter(Boolean);
    else if (arg.startsWith('--agents=')) options.agents = arg.slice('--agents='.length).split(',').map((s) => s.trim()).filter(Boolean);
    else if (arg.startsWith('-')) throw new Error(`unknown flag: ${arg}`);
    else if (!options.target) options.target = arg;
    else throw new Error(`unexpected argument: ${arg}`);
  }
  if (options.all && options.agents) {
    throw new Error('--agents names the agents to install for; --all means every installed agent. '
      + 'Pick one. Every skill in the repository is installed for whichever agents you pick, so there is no skill flag.');
  }
  return options;
}

// `npx github:owner/repo` with no argument should install the repository it came
// from, not print a usage error. The package's own `repository` field is the
// answer, and when it is missing the usage error stays, with the reason.
export function packageRepository(pkgPath) {
  try {
    const pkg = JSON.parse(fs.readFileSync(pkgPath, 'utf8'));
    const raw = typeof pkg.repository === 'string' ? pkg.repository : pkg.repository && pkg.repository.url;
    if (!raw) return null;
    const cleaned = String(raw).trim().replace(/^git\+/, '').replace(/\.git$/, '');
    const match = /github\.com[/:]([\w.-]+)\/([\w.-]+)$/.exec(cleaned);
    return match ? `${match[1]}/${match[2]}` : null;
  } catch {
    return null;
  }
}

// "1,3" picks the first and third row; "a" or "all" picks everything; an
// empty answer picks nothing. Unknown numbers are an error, not a guess.
export function parseSelection(answer, count) {
  const text = String(answer || '').trim().toLowerCase();
  if (!text) return [];
  if (text === 'a' || text === 'all' || text === '*') return Array.from({ length: count }, (_, i) => i);
  const picked = new Set();
  for (const part of text.split(/[,\s]+/).filter(Boolean)) {
    const n = Number(part);
    if (!Number.isInteger(n) || n < 1 || n > count) {
      throw new Error(`no agent number ${part} in 1..${count}`);
    }
    picked.add(n - 1);
  }
  return [...picked].sort((a, b) => a - b);
}

function printTable(rows) {
  const head = ['#', 'agent', 'installed', 'skills path', 'path exists'];
  const table = [head, ...rows.map((r, i) => [String(i + 1), r.name, r.installed ? 'yes' : 'not installed', r.skillsPath, r.pathExists ? 'yes' : 'no'])];
  const widths = head.map((_, c) => Math.max(...table.map((row) => row[c].length)));
  for (const row of table) {
    console.log(row.map((cell, c) => cell.padEnd(widths[c])).join('  ').trimEnd());
  }
}

export async function main(argv, { home = os.homedir(), ask = null, packageFile = new URL('../../../package.json', import.meta.url) } = {}) {
  const options = parseArgs(argv);
  if (options.help) {
    console.log(helpText());
    return 0;
  }
  if (!options.target) {
    const fallback = packageRepository(packageFile);
    if (!fallback) {
      throw new Error('usage: node install-skills.mjs <owner/repo | local path> [--list] [--agents a,b] [--all] [--copy] [--yes]'
        + ' (no target given, and this package has no repository field to fall back to)');
    }
    options.target = fallback;
    console.log(`no target given: using the repository this package came from, ${fallback}`);
  }

  const repo = resolveRepo(options.target);
  const skills = listSkills(repo.root);
  if (!skills.length) throw new Error(`no skills found in ${repo.root}`);
  console.log(`repository: ${repo.source}${repo.cloned ? ' (cloned)' : repo.refreshed ? ' (refreshed)' : ''}`);
  if (repo.warning) console.log(`warning: ${repo.warning}`);
  console.log(`skills: ${skills.map((s) => s.name).join(', ')}`);
  if (options.list) return 0;

  const agents = detectAgents(home);
  printTable(agents);

  let chosen;
  if (options.all) chosen = agents.map((_, i) => i);
  else if (options.agents) {
    chosen = options.agents.map((id) => {
      const index = agents.findIndex((a) => a.id === id);
      if (index < 0) throw new Error(`unknown agent: ${id}`);
      return index;
    });
  } else if (ask) {
    chosen = parseSelection(await ask(`install for which agents? (1-${agents.length}, a for all) `), agents.length);
  } else {
    throw new Error('no selection: pass --agents a,b, --all, or run interactively');
  }
  if (!chosen.length) throw new Error('nothing selected, nothing installed');

  // An agent that is not on this machine has no reason to get a skills folder:
  // the folder would sit where nothing reads it. Refuse, and name the flag that
  // overrides it, rather than writing quietly.
  const absent = chosen.map((index) => agents[index]).filter((agent) => !agent.installed);
  if (absent.length && !options.force) {
    const names = absent.map((agent) => `${agent.id} (${agent.skillsPath})`).join(', ');
    throw new Error(`refusing: not installed on this machine: ${names}. `
      + 'Pass --force to install for them anyway, or pick an agent that is installed.');
  }

  let mode = options.copy ? 'copy' : 'link';
  if (!options.copy && ask && !options.yes) {
    const answer = (await ask('mode: link or copy? [link] ')).trim().toLowerCase();
    if (answer.startsWith('c')) mode = 'copy';
  }

  const allPaths = agents.map((a) => a.skillsPath);
  let failures = 0;
  // What each target actually is on disk, so the summary cannot claim a link
  // for a run that refreshed copies because that is what it found.
  const shapesUsed = new Set();
  for (const index of chosen) {
    const agent = agents[index];
    for (const skill of skills) {
      const target = path.join(agent.skillsPath, skill.name);
      const result = installSkill({ sourceDir: skill.dir, targetPath: target, mode, update: options.update });
      const check = verifySkill(target);
      // The shape on disk, not the mode that was asked for: --update refreshes a
      // copy it finds without being told again, and the line should say so.
      const shape = result.shape || mode;
      shapesUsed.add(shape);
      const state = result.updated
        ? `updated (${shape}${result.preserved ? ', lessons.local.md kept' : ''})`
        : (result.installed ? `installed (${shape})` : result.reason);
      if (check.ok) {
        console.log(`ok    ${agent.name}: ${skill.name} -> ${target} [${state}]`);
        continue;
      }
      failures += 1;
      console.log(`FAIL  ${agent.name}: ${skill.name} -> ${target} [${state}] ${check.reason}`);
      const elsewhere = findElsewhere(skill.name, allPaths.filter((p) => p !== agent.skillsPath));
      if (elsewhere.length) {
        console.log(`      it is at ${elsewhere.join(', ')} - that is not where ${agent.name} reads`);
      }
    }
  }
  // Skills installed here that the repository no longer has. Named either way,
  // removed only when --prune says so, and a link is unlinked rather than
  // followed so the cached clone behind it is never touched.
  const repoSkills = skills.map((skill) => skill.name);
  for (const index of chosen) {
    const agent = agents[index];
    for (const target of findStale({ skillsPath: agent.skillsPath, names: repoSkills })) {
      const name = path.basename(target);
      if (!options.prune) {
        console.log(`stale ${agent.name}: ${name} -> ${target} [not in the repository any more, left alone; --prune removes it]`);
        continue;
      }
      const shape = removeStale({ skillsPath: agent.skillsPath, targetPath: target });
      console.log(`pruned ${agent.name}: ${name} -> ${target} [removed (${shape})]`);
    }
  }

  console.log(failures ? `${failures} target(s) did not verify` : `all targets verified (${[...shapesUsed].join(', ') || mode})`);
  return failures ? 1 : 0;
}
