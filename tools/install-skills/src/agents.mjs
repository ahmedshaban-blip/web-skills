// The agents this installer knows about, and where each one reads personal
// skills from. Every path below comes from that vendor's own documentation;
// the README carries the same table with the links. Nothing here is guessed
// from a directory name: a path that is not in a doc does not go in.
import path from 'node:path';
import fs from 'node:fs';

export const AGENTS = [
  {
    id: 'claude-code',
    name: 'Claude Code',
    doc: 'https://code.claude.com/docs/en/skills',
    dirs: ['.claude'],
    bins: ['claude'],
    skills: (home) => path.join(home, '.claude', 'skills'),
  },
  {
    id: 'codex',
    name: 'Codex',
    doc: 'https://learn.chatgpt.com/docs/build-skills',
    dirs: ['.codex'],
    bins: ['codex'],
    skills: (home) => path.join(home, '.agents', 'skills'),
  },
  {
    id: 'opencode',
    name: 'OpenCode',
    doc: 'https://opencode.ai/docs/skills/',
    dirs: [path.join('.config', 'opencode')],
    bins: ['opencode'],
    skills: (home) => path.join(home, '.config', 'opencode', 'skills'),
  },
  {
    id: 'cursor',
    name: 'Cursor',
    doc: 'https://cursor.com/docs/skills',
    dirs: ['.cursor'],
    bins: ['cursor'],
    skills: (home) => path.join(home, '.cursor', 'skills'),
  },
  {
    id: 'windsurf',
    name: 'Windsurf',
    doc: 'https://docs.windsurf.com/windsurf/cascade/skills',
    dirs: [path.join('.codeium', 'windsurf'), '.devin'],
    bins: ['windsurf'],
    skills: (home) => path.join(home, '.config', 'devin', 'skills'),
  },
  {
    id: 'antigravity',
    name: 'Antigravity',
    doc: 'https://antigravity.google/docs/skills/',
    dirs: [path.join('.gemini', 'config')],
    bins: ['antigravity', 'agy'],
    skills: (home) => path.join(home, '.gemini', 'config', 'skills'),
  },
  {
    id: 'gemini-cli',
    name: 'Gemini CLI',
    doc: 'https://github.com/google-gemini/gemini-cli/blob/main/docs/cli/using-agent-skills.md',
    dirs: ['.gemini'],
    bins: ['gemini'],
    skills: (home) => path.join(home, '.gemini', 'skills'),
  },
  {
    id: 'amp',
    name: 'Amp',
    doc: 'https://ampcode.com/docs/customize/skills',
    dirs: [path.join('.config', 'amp'), path.join('.config', 'agents')],
    bins: ['amp'],
    skills: (home) => path.join(home, '.config', 'agents', 'skills'),
  },
  {
    id: 'cline',
    name: 'Cline',
    doc: 'https://docs.cline.bot/customization/skills',
    dirs: ['.cline'],
    bins: [],
    skills: (home) => path.join(home, '.cline', 'skills'),
  },
  {
    id: 'kiro',
    name: 'Kiro',
    doc: 'https://kiro.dev/docs/skills/',
    dirs: ['.kiro'],
    bins: ['kiro'],
    skills: (home) => path.join(home, '.kiro', 'skills'),
  },
  {
    id: 'copilot-cli',
    name: 'GitHub Copilot CLI',
    doc: 'https://docs.github.com/en/copilot/how-tos/copilot-cli/customize-copilot/add-skills',
    dirs: ['.copilot'],
    bins: ['copilot'],
    skills: (home) => path.join(home, '.copilot', 'skills'),
  },
];

export function hasBin(bin, { env = process.env, exists = fs.existsSync } = {}) {
  const pathVar = env.PATH || env.Path || '';
  const exts = process.platform === 'win32' ? (env.PATHEXT || '.EXE;.CMD;.BAT').split(';') : [''];
  for (const dir of pathVar.split(path.delimiter)) {
    if (!dir) continue;
    for (const ext of exts) {
      if (exists(path.join(dir, bin + ext.toLowerCase())) || exists(path.join(dir, bin + ext.toUpperCase()))) {
        return true;
      }
    }
  }
  return false;
}

// One row per known agent. `installed` is what the machine says: its config
// directory is there or its binary is on PATH. An agent that is not installed
// still gets a row, so the table never hides one.
export function detectAgents(home, { exists = fs.existsSync, bin = hasBin } = {}) {
  return AGENTS.map((agent) => {
    const skillsPath = agent.skills(home);
    const installed = agent.dirs.some((dir) => exists(path.join(home, dir))) || agent.bins.some((b) => bin(b));
    return {
      id: agent.id,
      name: agent.name,
      doc: agent.doc,
      skillsPath,
      installed,
      pathExists: exists(skillsPath),
    };
  });
}

export function agentById(id) {
  return AGENTS.find((agent) => agent.id === id);
}
