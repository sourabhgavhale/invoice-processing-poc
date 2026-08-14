Problem summary (from your terminal)
- Command you ran without the remote name:
  git remote set-url https://github.com/i574377/invoice-process-poc.git
  -> Error: usage: git remote set-url [--push] <name> <newurl> [...]
  Reason: git remote set-url requires the remote name (usually "origin") as the first argument.

- Then you ran:
  git remote set-url origin https://github.com/i574377/invoice-process-poc.git
  -> No error, but when pushing:
  git push -u origin main
  -> Error: remote: Repository not found. fatal: repository 'https://github.com/i574377/invoice-process-poc.git/' not found
  Reason: The remote URL points to a repository that doesn't exist (owner or repo name mismatch) or your authenticated account does not have permission.

Why this happens
1. Syntax error on the first command (missing remote name).
2. The URL you set points to a GitHub repo that doesn't exist or you're not authorized for:
   - Owner "i574377" may not be your GitHub account (you are authenticated as sourabhgavhale earlier).
   - Repo name may be different (invoice-process-poc vs invoice-processing-poc).
3. `git push` will fail with "Repository not found" when either the repo doesn't exist under the specified owner, or your credentials lack repo access.

Exact safe steps to resolve (run locally in project root)
1) Confirm the GitHub account you're authenticated as:
   gh auth status
   # or
   gh auth status -h github.com

2) Inspect the remote that is currently set (if any):
   git remote -v

3) If you previously added a wrong remote, remove it (safe):
   git remote remove origin

4) Choose the correct remote URL:
   - If you own the repo and the correct URL is:
     https://github.com/sourabhgavhale/invoice-processing-poc.git
     use that.
   - If the correct owner is i574377 and the repo exists there, ensure the URL matches exactly.

5) Set the correct remote (example using the created repo under your gh login):
   git remote add origin https://github.com/sourabhgavhale/invoice-processing-poc.git

6) Ensure your branch exists and there is at least one commit:
   git branch -M main
   # If you haven't committed:
   git add -A
   git commit -m "Initial commit: Intelligent Invoice Processing POC"

7) Push to remote:
   git push -u origin main

8) If push fails with authentication, ensure gh login or PAT:
   gh auth login
   # or create a Personal Access Token on GitHub and use it when prompted by git
   # (username = your GitHub username, password = PAT)

Quick checks / diagnostics (run these if something still fails)
- Does the repo exist on GitHub? (open in browser or run:)
  gh repo view sourabhgavhale/invoice-processing-poc --web
- If the repo does not exist, create it (recommended - use gh):
  gh repo create sourabhgavhale/invoice-processing-poc --public --source=. --remote=origin --push
  # This creates the repo under the account you're authenticated with and pushes the current branch.
- If you want to push under a different owner/org, make sure you are a member with repo-create rights in that org.

Common fixes for your exact error lines
- Fix usage error:
  git remote set-url origin https://github.com/i574377/invoice-process-poc.git
  (note "origin" must come first)
- Fix "Repository not found":
  * Confirm the URL is correct and the repo exists
  * Confirm your authenticated user has access
  * If not, create the repo under your account or ask the owner to add you as collaborator

If you want, I can provide a single copy-paste block that:
- Removes any wrong origin,
- Adds the correct origin (you choose the URL),
- Commits changes if needed,
- Pushes to GitHub.

Tell me which remote URL you want to use (example options):
- https://github.com/sourabhgavhale/invoice-processing-poc.git
- https://github.com/i574377/invoice-process-poc.git
or paste your preferred owner/repo and I will give the exact copy-paste commands.