// The help screen: every flag, every agent id, and one example per mode.
// Printed by --help before anything is resolved, read or written.
import { AGENTS } from './agents.mjs';

export function helpText() {
  const agents = AGENTS.map((agent) => `  ${agent.id.padEnd(16)} ${agent.name}`).join('\n');
  return `install-skills - install a repository's skills into the agents on this machine

usage
  node install-skills.mjs <owner/repo | local path> [flags]

flags
  --list             list the skills in the repository and stop
  --agents a,b       install for these agent ids, no prompt
  --all              install for every agent that is installed on this machine
  --copy             copy the skill instead of linking it
  --update           refresh what is installed, keeping lessons.local.md
  --prune            remove the skills that are no longer in the repository
  --yes              do not ask about the link or copy mode
  --force            install for an agent that is not installed on this machine
  -h, --help         print this and exit 0
  -y                 the same as --yes

every skill in the repository is installed for the agents you pick; there is
no flag for choosing skills.

agents
${agents}

examples
  interactive, links by default
    node install-skills.mjs ahmedshaban-blip/flutter-skills
  scripted, two named agents
    node install-skills.mjs ahmedshaban-blip/web-skills --agents claude-code,codex --yes
  every installed agent, as copies
    node install-skills.mjs ./path/to/checkout --all --copy --yes
  just look
    node install-skills.mjs ahmedshaban-blip/flutter-skills --list
`;
}
