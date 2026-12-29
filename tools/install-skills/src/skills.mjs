// What a skills repository actually contains: one directory per skill, each
// with a SKILL.md. Two layouts are supported, because both are common: skills
// at the repository root, and skills under a skills/ directory.
import fs from 'node:fs';
import path from 'node:path';

function skillDirsIn(dir, readdir, exists) {
  if (!exists(dir)) return [];
  return readdir(dir, { withFileTypes: true })
    .filter((entry) => entry.isDirectory())
    .filter((entry) => exists(path.join(dir, entry.name, 'SKILL.md')))
    .map((entry) => entry.name)
    .sort();
}

export function listSkills(root, { readdir = fs.readdirSync, exists = fs.existsSync } = {}) {
  const seen = new Set();
  const skills = [];
  for (const dir of [root, path.join(root, 'skills')]) {
    for (const name of skillDirsIn(dir, readdir, exists)) {
      if (seen.has(name)) continue;
      seen.add(name);
      skills.push({ name, dir: path.join(dir, name) });
    }
  }
  return skills;
}
