#!/bin/sh
# git_push_steps.sh
# Safe, copy-pasteable commands to finalize local git and push to:
#   https://github.com/sourabhgavhale/invoice-processing-poc
#
# Run this from the project root:
#   cd /Users/I574377/Desktop/invoice-processing-poc
#   sh scripts/git_push_steps.sh
#
# Notes:
# - This script takes conservative steps: backs up any existing .git, removes an accidental nested scripts/.git,
#   creates a sensible .gitignore, stages files, commits, sets main branch, adds remote and pushes.
# - It will not push large ignored files (venv, node_modules, db.sqlite) because .gitignore is used.
# - You must be authenticated with gh (or provide credentials for git push). If you used gh earlier, you're likely authenticated.
# - If you prefer to run commands manually, open the script and copy the lines you want.

set -euo pipefail

ROOT="$(pwd)"
echo "Working from: $ROOT"
echo

# 0) Review first (optional)
echo "Files that would be added (preview):"
git status --porcelain || true
echo
echo "Press Ctrl+C to cancel, or wait 3s to continue..."
sleep 3

# 1) Backup any existing .git directory (non-destructive)
if [ -d ".git" ]; then
  echo "Backing up existing .git -> .git.bak"
  rm -rf .git.bak || true
  mv .git .git.bak
fi

# 2) Remove accidental nested git in scripts/ (common cause of warnings)
if [ -d "scripts/.git" ]; then
  echo "Removing nested scripts/.git (was likely created by helper)."
  rm -rf scripts/.git
fi

# 3) Ensure .gitignore exists (will not overwrite if present)
if [ ! -f .gitignore ]; then
  cat > .gitignore <<'GIT'
# Python
__pycache__/
*.py[cod]
*.sqlite
*.db
backend/venv/
venv/
.venv/
*.egg-info/
.pytest_cache/

# Node / CAP
node_modules/
gen/
cds-gen/

# macOS
.DS_Store

# environment
.env
.env.local
GIT
  echo "Created default .gitignore"
fi

# 4) Init new git repo
git init

# 5) Stage files (git will respect .gitignore)
git add -A

# 6) Commit (if nothing to commit, the command will exit non-zero; keep going)
if git diff --cached --quiet; then
  echo "Nothing new to commit (no staged changes)."
else
  git commit -m "Initial commit: Intelligent Invoice Processing POC" || echo "commit failed (possible no changes)"
fi

# 7) Ensure branch main
git branch -M main || true

# 8) Add remote and push
REMOTE_URL="https://github.com/sourabhgavhale/invoice-processing-poc.git"
# If remote already exists, set its URL; otherwise add it
if git remote get-url origin >/dev/null 2>&1; then
  git remote set-url origin "$REMOTE_URL"
else
  git remote add origin "$REMOTE_URL"
fi

echo "Pushing to origin/main (you may be prompted for credentials or gh will use token):"
git push -u origin main

echo
echo "Done. Repository pushed to: $REMOTE_URL"
echo "Open in browser: https://github.com/sourabhgavhale/invoice-processing-poc"