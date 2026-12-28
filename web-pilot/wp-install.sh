#!/usr/bin/env sh
# Put `wp` on your PATH and, optionally, install the skill for an agent.
#
#   ./wp-install.sh                     symlink wp into ~/.local/bin
#   ./wp-install.sh --antigravity       copy the skill to ~/.gemini/config/skills
#   ./wp-install.sh --claude            copy the skill to ~/.claude/skills
#   ./wp-install.sh --project DIR       copy the skill to DIR/.agents/skills
#   ./wp-install.sh --check             report what is missing
#
# Nothing needs root.
set -eu

DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
NAME=web-pilot
PY=${WP_PYTHON:-python3}
BIN=${WP_BIN:-$HOME/.local/bin}

say() { printf '%s\n' "$*"; }

check() {
  ok=0
  if command -v "$PY" >/dev/null 2>&1; then
    say "python: $($PY -V 2>&1)"
  else
    say "python: MISSING (install python3, or set WP_PYTHON)"; ok=1
  fi
  if command -v node >/dev/null 2>&1; then
    say "node: $(node -v 2>&1)"
  else
    say "node: MISSING (Node 18+ is required)"; ok=1
  fi
  if [ -f "$DIR/scripts/wp_bridge.mjs" ]; then
    say "bridge: $DIR/scripts/wp_bridge.mjs"
  else
    say "bridge: MISSING (scripts/wp_bridge.mjs)"; ok=1
  fi
  if command -v wp >/dev/null 2>&1; then
    say "wp: $(command -v wp)"
  else
    say "wp: not on PATH yet (run ./wp-install.sh)"
  fi
  say "playwright: per project (npm install -D playwright && npx playwright install chromium)"
  return $ok
}

copy_skill() {
  target=$1
  mkdir -p "$target"
  dest="$target/$NAME"
  if [ -e "$dest" ]; then
    say "replacing $dest"
    rm -rf "$dest"
  fi
  mkdir -p "$dest"
  cp -R "$DIR/SKILL.md" "$DIR/README.md" "$DIR/references" "$DIR/assets" \
        "$DIR/scripts" "$DIR/test" "$DIR/wp" "$DIR/wp.cmd" "$DIR/wp-install.sh" \
        "$DIR/README.ar.md" "$DIR/START-HERE.ar.md" \
        "$DIR/INSTALL-ANTIGRAVITY.ar.md" "$dest/"
  say "installed skill: $dest"
}

link_wp() {
  from=${1:-$DIR}
  mkdir -p "$BIN"
  ln -sf "$from/wp" "$BIN/wp"
  say "linked: $BIN/wp -> $from/wp"
  case ":$PATH:" in
    *":$BIN:"*) ;;
    *) say "add it to your PATH:  export PATH=\"$BIN:\$PATH\"" ;;
  esac
}

[ $# -eq 0 ] && { link_wp; check || true; exit 0; }

while [ $# -gt 0 ]; do
  case $1 in
    --antigravity) copy_skill "$HOME/.gemini/config/skills"
                   link_wp "$HOME/.gemini/config/skills/$NAME" ;;
    --claude)      copy_skill "$HOME/.claude/skills"
                   link_wp "$HOME/.claude/skills/$NAME" ;;
    --project)     [ $# -ge 2 ] || { say "--project needs a directory"; exit 2; }
                   copy_skill "$2/.agents/skills"
                   link_wp "$2/.agents/skills/$NAME"
                   shift ;;
    --check)       check ;;
    -h|--help)     sed -n '2,12p' "$0" ;;
    *)             say "unknown option: $1"; exit 2 ;;
  esac
  shift
done
