#!/bin/sh
# use_remote_i574377.sh
# Commands to set remote to https://github.com/i574377/invoice-process-poc.git and push.
# Run from project root:
#   cd /Users/I574377/Desktop/invoice-processing-poc
#   sh scripts/use_remote_i574377.sh
#
# IMPORTANT:
# - This will attempt to push to the remote you selected. If the remote repo does not exist
#   under that owner, the push will fail with "repository not found".
# - If the remote exists but you are not authorized for that owner, the push will fail with auth error.
# - If push fails, create the remote repo on GitHub (or use a repo owner you control) then re-run.

set -euo pipefail

echo "Project root: $(pwd)"
echo

echo "1) Show current remotes (if any):"
git remote -v || true
echo

echo "2) Remove existing origin (if set) - safe operation:"
git remote remove origin || true
echo "Removed any existing 'origin' remote (or none existed)."
echo

REMOTE_URL="https://github.com/i574377/invoice-process-poc.git"
echo "3) Add remote origin -> $REMOTE_URL"
git remote add origin "$REMOTE_URL"
echo "Remote 'origin' set to $REMOTE_URL"
echo

echo "4) Ensure branch 'main' exists and is current:"
git branch -M main || true
echo "Branch set to 'main'"
echo

echo "5) Ensure .gitignore includes common ignores (this will create one if missing):"
if [ ! -f .gitignore ]; then
  cat > .gitignore <<'GIT'
# Python envs and caches
__pycache__/
*.py[cod]
.venv/
venv/
backend/venv/
.env
.env.local
*.sqlite
*.db
poc.db
db.sqlite
db.sqlite-wal
db.sqlite-shm

# Node / CAP build artifacts
node_modules/
gen/
cds-gen/
package-lock.json

# Editor / OS
.DS_Store
.vscode/
.idea/

# Logs
*.log
backend.log
cds-watch.log

# Temporary & archives
*.zip
*.tar.gz
GIT
  echo "Wrote .gitignore"
else
  echo ".gitignore already exists"
fi
echo

echo "6) Stage files (will respect .gitignore) and commit if there are changes:"
git add -A
if git diff --cached --quiet; then
  echo "No new staged changes to commit"
else
  git commit -m "Initial commit: Intelligent Invoice Processing POC" || echo "Commit failed or nothing to commit"
fi
echo

echo "7) Push to remote (this may prompt for credentials if not authenticated):"
git push -u origin main

echo
echo "Done. If the push failed with 'repository not found' then:"
echo "- Either the repo https://github.com/i574377/invoice-process-poc.git does not exist, or"
echo "- Your authenticated GitHub user does not have permission to push to that owner."
echo "In that case either create the repo on GitHub under i574377 or use a remote under your account."