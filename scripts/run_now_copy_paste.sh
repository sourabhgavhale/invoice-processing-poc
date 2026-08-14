#!/bin/sh
# Copy-paste this block into your terminal (run from project root)
#
# 1) Quick auth check (optional)
# gh auth status -h github.com || gh auth login
#
# 2) Set remote to your GitHub repo and push
cd /Users/I574377/Desktop/invoice-processing-poc

# remove any wrong origin (safe)
git remote remove origin || true

# add the correct remote (your account)
git remote add origin https://github.com/sourabhgavhale/invoice-processing-poc.git

# fetch remote refs (safe if remote empty)
git fetch origin || true

# ensure main branch
git branch -M main || true

# stage all (respects .gitignore)
git add -A

# commit if needed
git commit -m "Initial commit: Intelligent Invoice Processing POC" || true

# push to GitHub (may prompt for auth if not logged in)
git push -u origin main

# If push fails due to auth, run:
# gh auth login
# then re-run:
# git push -u origin main