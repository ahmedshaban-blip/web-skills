# install-skills

Installs the skills of a repository into the agents on this machine, tells you
where each one will land before it writes anything, and checks afterwards that
the agent can actually read the skill.

Node only, no dependencies. Windows, macOS and Linux.

```bash
node tools/install-skills/install-skills.mjs ahmedshaban-blip/web-skills
node tools/install-skills/install-skills.mjs ./path/to/checkout --list
node tools/install-skills/install-skills.mjs ahmedshaban-blip/web-skills --agents claude-code,codex --yes
node tools/install-skills/install-skills.mjs ahmedshaban-blip/web-skills --all --copy --yes
```

## What it does

1. Resolves the repository: a local path if you give one, otherwise a shallow
   clone in the cache (`~/.cache/install-skills/<owner>__<repo>`, or
   `%LOCALAPPDATA%` on Windows). A cache that is already there is fetched and
   reset to the remote head first, so a skill added to the repository after the
   first install is seen on the next run. `--list` stops after listing the
   skills.
2. Detects the agents on this machine: each agent's config directory or its
   binary on `PATH`. An agent that is not installed is still printed, as
   "not installed", so nothing is hidden.
3. Prints the table: agent, whether it is installed, the exact skills path it
   would write to, and whether that path exists yet.
4. Asks which agents to install for (or takes `--agents` / `--all`).
5. Installs as a link by default, or a copy with `--copy`, and says which one.
6. Verifies each target by reading `SKILL.md` through the target path. A
   target that does not verify is reported as FAIL, with the reason, and the
   run exits non-zero.

## Agents and where their personal skills live

Each path below is the one that vendor documents for personal (all projects)
skills. The link is the page it comes from.

| Agent | Personal skills directory | Documentation |
| --- | --- | --- |
| Claude Code | `~/.claude/skills` | https://code.claude.com/docs/en/skills |
| Codex | `~/.agents/skills` | https://learn.chatgpt.com/docs/build-skills |
| OpenCode | `~/.config/opencode/skills` | https://opencode.ai/docs/skills/ |
| Cursor | `~/.cursor/skills` | https://cursor.com/docs/skills |
| Windsurf | `~/.config/devin/skills` | https://docs.windsurf.com/windsurf/cascade/skills |
| Antigravity | `~/.gemini/config/skills` | https://antigravity.google/docs/skills/ |
| Gemini CLI | `~/.gemini/skills` | https://github.com/google-gemini/gemini-cli/blob/main/docs/cli/using-agent-skills.md |
| Amp | `~/.config/agents/skills` | https://ampcode.com/docs/customize/skills |
| Cline | `~/.cline/skills` | https://docs.cline.bot/customization/skills |
| Kiro | `~/.kiro/skills` | https://kiro.dev/docs/skills/ |
| GitHub Copilot CLI | `~/.copilot/skills` | https://docs.github.com/en/copilot/how-tos/copilot-cli/customize/copilot/add-skills |

Several agents also read the shared `~/.agents/skills` directory: Codex
documents it as its user location, and Cursor, Gemini CLI, Amp, Kiro and
Copilot CLI read it as an alias. This installer writes to the directory the
agent's own documentation names first, because that is the one it is sure to
read.

## The trap this checks for

A tool that writes to `~/.agents/skills` while the agent reads
`~/.claude/skills` reports success and changes nothing. That is why every
install is verified by reading `SKILL.md` through the target path, and why a
failed check looks in the other known skills directories: if the skill is
there and not at the agent's path, the output says so.

## Flags

| Flag | Meaning |
| --- | --- |
| `--list` | list the skills in the repository and stop |
| `--agents a,b` | install for these agent ids, no prompt |
| `--all` | install for every agent that is installed |
| `--copy` | copy instead of linking |
| `--prune` | remove the skills installed for that agent that the repository no longer has: a link is unlinked and the cache behind it is left alone, a copy is deleted. Never a skill still in the repository, never anything outside the agent's skills folder |
| `--update` | refresh the skills that are already installed: a copy is replaced in place and keeps its `lessons.local.md`, a link that aims somewhere else is repointed, and a skill that is missing is installed |
| `--yes` | do not ask about the mode; take the flags as given |
| `--force` | install for an agent that is not installed on this machine |
| `-h`, `--help` | print the flags, the agent ids and an example per mode, then exit 0 |

Without `--agents` or `--all` the selection is interactive: agent numbers,
`a` for all, empty for none. Nothing is installed without a selection.

`--agents` names agents; `--all` means every agent that is installed. Every
skill in the repository is installed for whichever agents you pick, so there is
no flag for choosing skills.

An agent that is not installed on this machine is refused rather than written
to: the run stops with the agent id and the path it would have used, and
`--force` is the only way past it. A skills folder in a home that no agent
reads is a folder nobody reads.

## Updating an install

Run the same command with `--update`. The cached clone is refreshed from the
repository first, so skills added since the last install are installed, and
skills that are already there are refreshed in the shape they have on disk: a
copy is replaced (its `lessons.local.md` is kept) and a link that already
points at the source is left as it is. `--copy` does not have to be repeated:
`--update` reads what is on disk instead of asking.

Two things it does not do, so nobody expects them. It never deletes: a skill
removed from the repository stays installed, and the run names it and points at
`--prune`, which removes exactly those and nothing else. And the `lessons.md` that ships inside a skill folder is the repository's
file, replaced on every update of a copy; `lessons.local.md` is the one that is
kept.

## Symlinks on Windows

Directory links on Windows are created as junctions, which need no
administrator rights. `--copy` is there for when a link is not wanted, or the
file system does not support one.

## Tests

```bash
node --test tools/install-skills/test/*.test.mjs
```

The tests cover detection against a fake home directory, selection parsing,
link versus copy, the verify step failing on a wrong path, repository
resolution, the cached clone being refreshed on every run, and `--update`
refreshing a copy without `--copy` being repeated.
