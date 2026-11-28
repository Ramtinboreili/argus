#!/usr/bin/env bash
# Argus installer for Claude Code.
#
#   ./install.sh                 install for your user  (~/.claude/skills/argus)
#   ./install.sh --project [DIR] install into a project (DIR/.claude/skills/argus, default: current dir)
#   ./install.sh --link          symlink instead of copy (for development; updates apply instantly)
#   ./install.sh --uninstall     remove the installed skill (add --project [DIR] for a project install)
#   ./install.sh --help
#
# One-liner (no clone needed):
#   curl -fsSL https://raw.githubusercontent.com/Ramtinboreili/argus/main/install.sh | bash
#
# Installs only files; never runs repository code, never touches other skills or settings.
set -euo pipefail

REPO_URL="${ARGUS_REPO_URL:-https://github.com/Ramtinboreili/argus.git}"
NAME="argus"
MODE="copy"; SCOPE="user"; ACTION="install"; PROJECT_DIR="$PWD"

usage() { sed -n '2,12p' "$0" 2>/dev/null | sed 's/^# \{0,1\}//' || true; }

while [ $# -gt 0 ]; do
  case "$1" in
    --project) SCOPE="project"; if [ $# -gt 1 ] && [ "${2#-}" = "$2" ]; then PROJECT_DIR="$2"; shift; fi ;;
    --link) MODE="link" ;;
    --uninstall) ACTION="uninstall" ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown option: $1" >&2; usage; exit 2 ;;
  esac
  shift
done

if [ "$SCOPE" = "user" ]; then
  BASE="${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills"
else
  [ -d "$PROJECT_DIR" ] || { echo "Project directory not found: $PROJECT_DIR" >&2; exit 1; }
  BASE="$(cd "$PROJECT_DIR" && pwd)/.claude/skills"
fi
DEST="$BASE/$NAME"

if [ "$ACTION" = "uninstall" ]; then
  if [ -L "$DEST" ]; then rm "$DEST"; echo "Removed symlink $DEST"
  elif [ -d "$DEST" ] && [ -f "$DEST/SKILL.md" ] && grep -q '^name: argus' "$DEST/SKILL.md"; then rm -rf "$DEST"; echo "Removed $DEST"
  elif [ -e "$DEST" ]; then echo "Refusing to remove $DEST: it does not look like the Argus skill." >&2; exit 1
  else echo "Nothing to remove at $DEST"; fi
  exit 0
fi

# Locate the source: the directory this script lives in, else clone.
SRC=""; TMP=""
SELF="${BASH_SOURCE[0]:-}"
if [ -n "$SELF" ] && [ -f "$SELF" ]; then
  CAND="$(cd "$(dirname "$SELF")" && pwd)"
  [ -f "$CAND/SKILL.md" ] && SRC="$CAND"
fi
if [ -z "$SRC" ]; then
  command -v git >/dev/null || { echo "git is required to download Argus." >&2; exit 1; }
  TMP="$(mktemp -d)"; trap '[ -n "$TMP" ] && rm -rf "$TMP"' EXIT
  echo "Downloading Argus from $REPO_URL ..."
  git clone --depth 1 --quiet "$REPO_URL" "$TMP/argus"
  SRC="$TMP/argus"
  [ "$MODE" = "link" ] && { echo "--link needs a local checkout; use ./install.sh from a cloned repo." >&2; exit 1; }
fi

mkdir -p "$BASE"
if [ -e "$DEST" ] || [ -L "$DEST" ]; then
  if [ -L "$DEST" ] || { [ -f "$DEST/SKILL.md" ] && grep -q '^name: argus' "$DEST/SKILL.md"; }; then
    echo "Replacing existing Argus install at $DEST"; rm -rf "$DEST"
  else
    echo "Refusing to overwrite $DEST: it exists and is not the Argus skill." >&2; exit 1
  fi
fi

if [ "$MODE" = "link" ]; then
  ln -s "$SRC" "$DEST"; echo "Linked $DEST -> $SRC"
else
  mkdir -p "$DEST"
  for item in SKILL.md README.md LICENSE VERSION references templates scripts; do
    [ -e "$SRC/$item" ] && cp -R "$SRC/$item" "$DEST/"
  done
  # install record used by upgrade.sh
  { echo "version=$(cat "$SRC/VERSION" 2>/dev/null || echo unknown)"
    echo "commit=$(git -C "$SRC" rev-parse HEAD 2>/dev/null || echo unknown)"
    echo "repo=$REPO_URL"; } > "$DEST/.argus-install"
  find "$DEST" -name '__pycache__' -type d -prune -exec rm -rf {} + 2>/dev/null || true
  chmod +x "$DEST"/scripts/*.py 2>/dev/null || true
  echo "Installed to $DEST"
fi

# Sanity check
if command -v python3 >/dev/null; then
  python3 -I "$DEST/scripts/validate-skill.py" "$DEST" || { echo "Warning: skill validation reported problems." >&2; }
else
  echo "Note: python3 not found. The skill itself works, but its helper scripts need Python 3.8+."
fi

echo
echo "Done. Restart Claude Code (or start a new session), then run:  /argus"
