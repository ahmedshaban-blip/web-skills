// Installing one skill for one agent, and then checking it really landed.
// The check is the point: a CLI that reports success from its own bookkeeping
// is how a skill ends up in a directory the agent never reads.
import fs from 'node:fs';
import path from 'node:path';

export function installSkill({ sourceDir, targetPath, mode = 'link', update = false, exists = fs.existsSync }) {
  if (exists(targetPath)) {
    if (mode === 'copy' && update) return updateCopy({ sourceDir, targetPath });
    return { installed: false, reason: 'already there, left alone' };
  }
  fs.mkdirSync(path.dirname(targetPath), { recursive: true });
  if (mode === 'copy') {
    fs.cpSync(sourceDir, targetPath, { recursive: true });
  } else {
    // A junction on Windows is a directory link that needs no administrator.
    fs.symlinkSync(sourceDir, targetPath, process.platform === 'win32' ? 'junction' : 'dir');
  }
  return { installed: true, reason: null };
}

// Refreshes a copy in place. The user's own lessons.local.md belongs to them:
// it is read out first, the copy is replaced, and it is written back, so an
// update never eats the lessons the user wrote.
export function updateCopy({ sourceDir, targetPath }) {
  const local = path.join(targetPath, 'lessons.local.md');
  const kept = fs.existsSync(local) ? fs.readFileSync(local) : null;
  fs.rmSync(targetPath, { recursive: true, force: true });
  fs.cpSync(sourceDir, targetPath, { recursive: true });
  if (kept) fs.writeFileSync(local, kept);
  return { installed: true, updated: true, preserved: kept !== null, reason: null };
}

// Reads SKILL.md through the target path, so a broken link or a copy that
// missed the file both fail here rather than at the agent.
export function verifySkill(targetPath, { exists = fs.existsSync, read = fs.readFileSync } = {}) {
  if (!exists(targetPath)) {
    return { ok: false, reason: 'nothing at that path' };
  }
  const skillFile = path.join(targetPath, 'SKILL.md');
  if (!exists(skillFile)) {
    return { ok: false, reason: 'no SKILL.md through that path' };
  }
  try {
    const body = read(skillFile, 'utf8');
    if (!body.trim()) return { ok: false, reason: 'SKILL.md is empty' };
  } catch (error) {
    return { ok: false, reason: `SKILL.md unreadable: ${error.message}` };
  }
  return { ok: true, reason: null };
}

// Where else this skill is on the machine. The common trap is a tool that
// writes to ~/.agents/skills while the agent reads ~/.claude/skills, so a
// mismatch is worth naming rather than leaving as "not found".
export function findElsewhere(name, skillsPaths, { exists = fs.existsSync } = {}) {
  return skillsPaths.filter((dir) => exists(path.join(dir, name)));
}
