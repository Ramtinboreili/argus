#!/usr/bin/env bash
# Argus upgrader: updates an installed Argus skill when the upstream repository has changes.
#
#   ./upgrade.sh                 upgrade the user install (~/.claude/skills/argus)
#   ./upgrade.sh --project [DIR] upgrade a project install (DIR/.claude/skills/argus, default: current dir)
#   ./upgrade.sh --check         only report whether an update is available (changes nothing)
#   ./upgrade.sh --force         reinstall even if already up to date
#   ./upgrade.sh --help
#
# One-liner:
#   curl -fsSL https://raw.githubusercontent.com/Ramtinboreili/argus/main/upgrade.sh | bash
#
# Replaces only a previous Argus install. Symlinked (development) installs are updated with
# `git pull --ff-only` in the linked checkout. Never touches other skills or settings.
set -euo pipefail

REPO_URL="${ARGUS_REPO_URL:-https://github.com/Ramtinboreili/argus.git}"
SCOPE="user"; PROJECT_DIR="$PWD"; CHECK=0; FORCE=0

while [ $# -gt 0 ]; do
  case "$1" in
    --project) SCOPE="project"; if [ $# -gt 1 ] && [ "${2#-}" = "$2" ]; then PROJECT_DIR="$2"; shift; fi ;;
    --check) CHECK=1 ;;
    --force) FORCE=1 ;;
    -h|--help) sed -n '2,13p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "Unknown option: $1" >&2; exit 2 ;;
  esac
  shift
done

command -v git >/dev/null || { echo "git is required." >&2; exit 1; }

if [ "$SCOPE" = "user" ]; then BASE="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills"
else [ -d "$PROJECT_DIR" ] || { echo "Project directory not found: $PROJECT_DIR" >&2; exit 1; }
     BASE="$(cd "$PROJECT_DIR" && pwd)/.claude/skills"; fi
DEST="$BASE/argus"

[ -e "$DEST" ] || [ -L "$DEST" ] || { echo "Argus is not installed at $DEST. Run install.sh first." >&2; exit 1; }
if [ ! -L "$DEST" ]; then
  grep -q '^name: argus' "$DEST/SKILL.md" 2>/dev/null || { echo "$DEST is not the Argus skill; refusing to touch it." >&2; exit 1; }
fi

# --- symlinked (dev) install: update the linked checkout ---
if [ -L "$DEST" ]; then
  TARGET="$(readlink -f "$DEST")"
  git -C "$TARGET" rev-parse --git-dir >/dev/null 2>&1 || { echo "Linked folder $TARGET is not a git checkout; update it manually." >&2; exit 1; }
  if [ -n "$(git -C "$TARGET" status --porcelain)" ]; then echo "Linked checkout has uncommitted changes; not updating: $TARGET" >&2; exit 1; fi
  git -C "$TARGET" fetch --quiet
  LOCAL="$(git -C "$TARGET" rev-parse HEAD)"; REMOTE="$(git -C "$TARGET" rev-parse '@{u}' 2>/dev/null || echo "$LOCAL")"
  if [ "$LOCAL" = "$REMOTE" ] && [ "$FORCE" -eq 0 ]; then echo "Already up to date ($(cat "$TARGET/VERSION" 2>/dev/null || echo "$LOCAL"))."; exit 0; fi
  [ "$CHECK" -eq 1 ] && { echo "Update available for linked checkout $TARGET"; exit 10; }
  git -C "$TARGET" pull --ff-only --quiet && echo "Updated linked checkout to $(cat "$TARGET/VERSION" 2>/dev/null || git -C "$TARGET" rev-parse --short HEAD)"
  exit 0
fi

# --- copied install: compare with upstream ---
INST_COMMIT=""; INST_VERSION="unknown"
if [ -f "$DEST/.argus-install" ]; then
  INST_COMMIT="$(sed -n 's/^commit=//p' "$DEST/.argus-install")"; INST_VERSION="$(sed -n 's/^version=//p' "$DEST/.argus-install")"
fi
REMOTE_COMMIT="$(git ls-remote "$REPO_URL" HEAD 2>/dev/null | cut -f1)"
[ -n "$REMOTE_COMMIT" ] || { echo "Could not reach $REPO_URL (network or access problem)." >&2; exit 1; }

if [ "$REMOTE_COMMIT" = "$INST_COMMIT" ] && [ "$FORCE" -eq 0 ]; then
  echo "Already up to date (version $INST_VERSION, ${REMOTE_COMMIT:0:7})."; exit 0
fi
if [ "$CHECK" -eq 1 ]; then
  echo "Update available: installed ${INST_COMMIT:0:7} (v$INST_VERSION) -> upstream ${REMOTE_COMMIT:0:7}"; exit 10
fi

TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
echo "Downloading latest Argus ..."
git clone --depth 1 --quiet "$REPO_URL" "$TMP/argus"
NEW_VERSION="$(cat "$TMP/argus/VERSION" 2>/dev/null || echo unknown)"
if [ "$SCOPE" = "project" ]; then bash "$TMP/argus/install.sh" --project "$PROJECT_DIR"; else bash "$TMP/argus/install.sh"; fi
echo "Upgraded Argus: v$INST_VERSION -> v$NEW_VERSION"
echo "Restart Claude Code (or start a new session) to load the new version."
