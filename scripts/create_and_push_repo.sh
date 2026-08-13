#!/bin/sh
# create_and_push_repo.sh
# Interactive helper to initialize git, authenticate with GitHub CLI (gh),
# create a remote repo and push the current project.
#
# Run this from the project root:
#   cd /Users/I574377/Desktop/invoice-processing-poc
#   sh scripts/create_and_push_repo.sh
#
# Notes:
# - This script assumes `git` and `gh` (GitHub CLI) are installed.
# - `gh auth login` is interactive and will open a browser for auth OR let you paste a token.
# - No credentials are stored in this script; you authenticate interactively when prompted.

set -euo pipefail

echo "Running create_and_push_repo.sh from: $(pwd)"
echo

# Check required tools
if ! command -v git >/dev/null 2>&1; then
  echo "Error: git is not installed. Please install git and re-run." >&2
  exit 1
fi
if ! command -v gh >/dev/null 2>&1; then
  echo "Error: GitHub CLI (gh) is not installed. Install from https://cli.github.com/ and re-run." >&2
  exit 1
fi

# Ask for target repo details
read -p "GitHub owner (username or org) [your-username]: " GH_OWNER
GH_OWNER=${GH_OWNER:-your-username}

read -p "Repository name [invoice-processing-poc]: " GH_REPO
GH_REPO=${GH_REPO:-invoice-processing-poc}

read -p "Private repository? (y/N): " PRIV_ANS
if [ "$PRIV_ANS" = "y" ] || [ "$PRIV_ANS" = "Y" ]; then
  PRIV_FLAG="--private"
else
  PRIV_FLAG="--public"
fi

# Create sensible .gitignore if it doesn't exist
if [ ! -f .gitignore ]; then
  cat > .gitignore <<'GIT'
# Python
__pycache__/
*.py[cod]
*.sqlite
backend/venv/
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
  echo "Created .gitignore"
else
  echo ".gitignore already exists - leaving it"
fi

# Initialize git if necessary
if [ ! -d .git ]; then
  git init
  echo "Initialized empty git repository"
else
  echo "Git repository already initialized"
fi

# Add and commit
git add .
# Try to commit; if there is nothing to commit, continue
if git commit -m "Initial commit: Intelligent Invoice Processing POC" >/dev/null 2>&1; then
  echo "Committed changes"
else
  echo "No new changes to commit or commit failed (this is OK if you've already committed)"
fi

# Ensure branch main exists / set as default
git branch -M main || true

echo
echo "Authenticate with GitHub CLI now. You will be guided interactively."
echo "If you already authenticated, gh auth status will show it."
gh auth status || true

read -p "Press Enter to run 'gh auth login' (interactive) or Ctrl+C to cancel..." || true
gh auth login

echo
echo "Creating repository $GH_OWNER/$GH_REPO on GitHub and pushing current branch..."
# This will create the repo and push the current directory contents
gh repo create "${GH_OWNER}/${GH_REPO}" $PRIV_FLAG --source=. --remote=origin --push

echo
echo "Remote origin set to: $(git remote get-url origin)"
echo "You can now open the repo in the browser with: gh repo view --web"
echo
echo "If you want me (Cline) to continue work on the remote repo, share the repo URL and branch name."