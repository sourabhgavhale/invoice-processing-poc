Build & Verify Fiori UI — exact commands and checks
==================================================

Purpose
-------
Run a cds build and restart the CAP watch, then verify whether the Fiori UI is published and reachable at the expected path (/app/invoices/).

Run these commands from the project root: /Users/I574377/Desktop/invoice-processing-poc

1) Ensure Node 22 is active
   export NVM_DIR="$HOME/.nvm"
   [ -s "$NVM_DIR/nvm.sh" ] && . "$NVM_DIR/nvm.sh"
   nvm install 22
   nvm use 22
   node -v
   npm -v

2) Run cds build (generates gen/ artifacts)
   npx cds build

   - Expected: build completes and writes files under gen/
   - If build fails, paste the build output here.

3) Restart cds watch (publish services + web apps)
   # stop any existing watch
   pkill -f "cds watch" || true
   # start in background and capture log
   nohup npx cds watch > cds-watch.log 2>&1 &
   sleep 3  # give it a moment to start

4) Verify CAP root and published web apps
   curl -sS http://localhost:4004/ | sed -n '1,240p'
   - Look under "Web Applications:" for a list. If you see "/app/invoices" (or the appId), the app is published.

5) Check the specific app path
   # HEAD to check headers
   curl -I http://localhost:4004/app/invoices/
   # If 200 -> app published
   # If 404 -> app not published, continue below

6) Inspect generated app artifacts
   ls -la gen/app || ls -la gen/srv/app || true
   - If a built app exists, there should be a directory for the app (e.g., gen/srv/app or gen/app) containing the webapp content.
   - If missing, cds build did not include the app sources; revisit step 2.

7) Inspect cds-watch.log for publish messages
   tail -n 200 cds-watch.log
   - Look for lines indicating "Web Applications:" and which paths were published.
   - Any ENOENT or other errors here are clues (for example missing files).

8) Check OData metadata (the UI uses this)
   curl -sS http://localhost:4004/odata/v4/invoice-processing/$metadata | sed -n '1,80p'
   - If this returns XML, the OData backend is available even if UI is not.

9) Quick troubleshooting if app still not served
   - Confirm app sources exist: app/invoices/webapp should contain UI sources (views, index.html, resources). Right now only manifest.json exists — you need the app UI files for a full app.
   - For a quick preview you can create a minimal index.html in app/invoices/webapp (see UI_STATUS.md) and rebuild.
   - If CAP logs show an incorrect absolute path, fix or create a symlink as a temporary workaround (see FIX_CAP_UI_PATH.md).

10) If you prefer I run these commands for you now:
    Reply "run build" and I will run:
      - nvm use 22
      - npx cds build
      - pkill -f "cds watch" || true
      - nohup npx cds watch > cds-watch.log 2>&1 &
      - curl -I http://localhost:4004/app/invoices/
      - tail -n 200 cds-watch.log

Useful outputs to paste here if something fails:
- npx cds build output (full)
- tail -n 200 cds-watch.log
- ls -la gen/app and ls -la app/invoices/webapp
- curl -sS http://localhost:4004/ | sed -n '1,200p'

This file is a focused checklist for the build & verify flow. Run it step-by-step or reply "run build" and I will execute the commands and report back.