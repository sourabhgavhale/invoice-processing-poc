Fix CAP UI ENOENT (missing index.css) — manual steps and commands
================================================================

Problem
-------
CAP root (http://localhost:4004/) returns an error:
  ENOENT: no such file or directory, open '/Users/I574377/Desktop/invoice-poc/invoice-poc/node_modules/@sap/cds/app/index.css'

This indicates the CAP runtime is attempting to read a file via an incorrect path (project named /invoice-poc/invoice-poc) while your repository path is invoice-processing-poc. The runtime either has a stale hard-coded path or a symlink/asset location mismatch.

Below are safe manual steps you can run locally (one-by-one) to diagnose and fix the issue.

Important notes
- Run commands from your project root: /Users/I574377/Desktop/invoice-processing-poc
- Make backups before mass replacing.
- If you prefer automatic fixes, I can run them for you — but you selected manual instructions.

1) Find all incorrect references (search for "invoice-poc" or duplicated path)
---------------------------------------------------------------------------
# Show occurrences in the repo:
grep -R --line-number "invoice-poc" .

# Also search inside node_modules (may be recorded in installed packages):
grep -R --line-number "invoice-poc" node_modules || true

If any files in your repo (not node_modules) reference invoice-poc/invoice-poc, open and fix them.

2) If references are in your project files, replace them (careful / backup)
----------------------------------------------------------------------------
# Create backup
cp package.json package.json.bak

# Example replace (Mac/BSD sed):
grep -l "invoice-poc" -R . | xargs -I{} sed -i '' 's|invoice-poc|invoice-processing-poc|g' {}

# Verify
grep -R "invoice-poc" -n .

3) Check the installed @sap/cds app static files
------------------------------------------------
# Does the app folder exist under node_modules/@sap/cds/app ?
ls -la node_modules/@sap/cds/app || true

# Does index.css exist?
test -f node_modules/@sap/cds/app/index.css && echo "index.css present" || echo "index.css missing"

If index.css exists at node_modules/@sap/cds/app/index.css then the missing ENOENT is because cds is looking at a wrong path (duplicated project name). If index.css is missing, reinstall @sap/cds or the CAP UI package:

npm install @sap/cds --save
# then verify index.css again

4) If cds is looking for a wrong absolute path (quick workaround: create a symlink)
---------------------------------------------------------------------------------
The error path was:
/Users/I574377/Desktop/invoice-poc/invoice-poc/node_modules/@sap/cds/app/index.css

But your actual project is under:
/Users/I574377/Desktop/invoice-processing-poc/node_modules/@sap/cds/app/index.css

You can create the missing folders and a symlink (quick, non-invasive):
# from /Users/I574377/Desktop
mkdir -p invoice-poc/invoice-poc/node_modules/@sap/cds/app || true
ln -s /Users/I574377/Desktop/invoice-processing-poc/node_modules/@sap/cds/app/index.css /Users/I574377/Desktop/invoice-poc/invoice-poc/node_modules/@sap/cds/app/index.css

# Verify symlink:
ls -l /Users/I574377/Desktop/invoice-poc/invoice-poc/node_modules/@sap/cds/app/index.css

This creates a pointer so the runtime finds the file where it expects it. Use only as temporary workaround; better to fix the root cause.

5) Rebuild / reinstall node_modules (if you changed package.json)
----------------------------------------------------------------
# Clean and reinstall
rm -rf node_modules package-lock.json
npm cache clean --force
npm install

6) Restart CAP watch and validate
---------------------------------
# Stop any existing cds watch or process on port 4004 (if any)
pids=$(lsof -tiTCP:4004 -sTCP:LISTEN) && [ -n "$pids" ] && kill $pids

# Start CAP watch
npx cds watch

# In another terminal confirm CAP root:
curl -sS http://localhost:4004/ | sed -n '1,80p'

7) If error persists — view stacktrace and file that triggered it
-----------------------------------------------------------------
# Re-run deploy to see full stack
npx cds deploy --to sqlite

# Check the server error (cds watch console / cds-watch.log)
tail -n 200 cds-watch.log

Look at the first stack frames — they show which module attempted to read the file (example earlier: node_modules/@sap/cds/app/index.js:10:16).

8) Long-term fixes (recommended)
--------------------------------
- Identify why the runtime resolves to /invoice-poc/invoice-poc:
  - Check environment vars (CDS project name), or a built/generated file under gen/ referencing absolute path.
  - Ensure package.json "name" is correct and does not confuse the CAP app resolver.
- Remove any accidental nested copies of the project under /Users/I574377/Desktop (e.g., invoice-poc directory) that may confuse module resolution.
- Prefer performing a clean npm install after switching Node versions (nvm).

9) If you want me to run the exact symlink workaround or perform the find/replace automatically, reply "run link" or "run replace" and I will execute it.

If you run into errors, paste the output of:
- ls -la node_modules/@sap/cds/app
- grep -R --line-number "invoice-poc" .
- tail -n 200 cds-watch.log

I will analyze and provide the next change.