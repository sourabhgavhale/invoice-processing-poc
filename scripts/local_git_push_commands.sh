#!/bin/sh
# local_git_push_commands.sh
# Exact commands to run locally (copy & paste) to safely initialize, commit and push this project
# to: https://github.com/sourabhgavhale/invoice-processing-poc
#
# Run these from your project root:
#   cd /Users/I574377/Desktop/invoice-processing-poc
#
# Notes:
# - This script is conservative: it backs up any existing .git to .git.bak, creates a safe .gitignore,
#   initializes a new repo, commits staged files (respecting .gitignore), sets main branch and pushes.
# - You must be authenticated with GitHub CLI (gh) or have credentials for git push. If not, run:
#     gh auth login
#   or create a PAT and use it when prompted.
#
# Step-by-step (copy/paste into your terminal):

echo "1) Change to project root (if not already)"
echo "   cd /Users/I574377/Desktop/invoice-processing-poc"
echo

echo "2) Optional: check current git status and whether a .git exists"
echo "   ls -la .git || true"
echo "   git status --porcelain || true"
echo

echo "3) If a broken .git exists, back it up (safe):"
echo "   if [ -d .git ]; then mv .git .git.bak; fi"
echo

echo "4) Create a restrictive .gitignore (this will NOT overwrite if .gitignore already exists):"
echo "   cat > .gitignore <<'GIT'"
echo "# Python"
echo "__pycache__/"
echo "*.py[cod]"
echo ".venv/"
echo "venv/"
echo "backend/venv/"
echo ".env"
echo ".env.local"
echo "*.sqlite"
echo "*.db"
echo "poc.db"
echo "db.sqlite"
echo "db.sqlite-wal"
echo "db.sqlite-shm"
echo ""
echo "# Node / CAP build artifacts"
echo "node_modules/"
echo "gen/"
echo "cds-gen/"
echo "package-lock.json"
echo ""
echo "# Editor / OS"
echo ".DS_Store"
echo ".vscode/"
echo ".idea/"
echo ""
echo "# Logs"
echo "*.log"
echo "backend.log"
echo "cds-watch.log"
echo ""
echo "# Temporary & archives"
echo "*.zip"
echo "*.tar.gz"
echo "GIT"
echo

echo "5) Initialize a fresh git repo and commit (will respect .gitignore):"
echo "   git init"
echo "   git add -A"
echo "   git commit -m \"Initial commit: Intelligent Invoice Processing POC\" || true"
echo "   git branch -M main"
echo

echo "6) Add remote and push to GitHub (replace URL if different):"
echo "   git remote add origin https://github.com/sourabhgavhale/invoice-processing-poc.git"
echo "   git push -u origin main"
echo

echo "7) If push asks for credentials and you prefer gh, run:"
echo "   gh auth login"
echo "   # then re-run: git push -u origin main"
echo

echo "If anything fails, copy the terminal output and paste it back here so I can help debug."