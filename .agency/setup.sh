#!/usr/bin/env bash
# Prepares a project folder for the AI agency. Safe to run more than once.
# Usage, from the project folder: bash .agency/setup.sh
set -euo pipefail
cd "$(dirname "$0")/.."

works() { "$@" -c 'import sys; sys.exit(sys.version_info < (3, 9))' >/dev/null 2>&1; }

# Windows often has "py" or "python" but no working "python3".
if ! works python3; then
  if works py -3; then target='py -3'
  elif works python; then target='python'
  else
    echo "Python 3.9 or later was not found." >&2
    echo "On Windows run: winget install Python.Python.3.13" >&2
    echo "Then close this window, open a new one and run this again." >&2
    exit 1
  fi
  mkdir -p "$HOME/bin"
  if [ -e "$HOME/bin/python3" ]; then
    echo "$HOME/bin/python3 exists but does not work. Fix or remove it, then run this again." >&2
    exit 1
  fi
  printf '#!/bin/sh\nexec %s "$@"\n' "$target" > "$HOME/bin/python3"
  chmod +x "$HOME/bin/python3"
  hash -r
  if ! works python3; then
    echo "Added python3 in $HOME/bin. Close this window, open a new one and run this again." >&2
    exit 1
  fi
  echo "Added a python3 command in $HOME/bin"
fi

git rev-parse --git-dir >/dev/null 2>&1 || git init

if [ -f gitignore-additions.txt ]; then
  if ! grep -qs '^\.agency/state\.json' .gitignore; then
    printf '\n' >> .gitignore
    cat gitignore-additions.txt >> .gitignore
  fi
  rm gitignore-additions.txt
fi
# Shell scripts must keep Unix line endings on Windows.
grep -qs '^\*\.sh text eol=lf' .gitattributes || printf '\n*.sh text eol=lf\n' >> .gitattributes

# The guard must allow a harmless command and block a human-only one.
guard() { printf '{"tool_name":"Bash","tool_input":{"command":"%s"}}' "$1" | python3 .claude/hooks/guard.py; }
if guard "echo hi" && ! guard "agency.py approve release" 2>/dev/null; then
  echo "Setup complete. Python and the guard both work."
else
  echo "The guard check failed. Copy everything above and ask for help." >&2
  exit 1
fi
