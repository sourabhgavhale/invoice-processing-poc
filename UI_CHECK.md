How to check the Fiori UI for this project (quick checklist)
===========================================================

Run these checks from the project root: /Users/I574377/Desktop/invoice-processing-poc

1) Confirm manifest exists
   - File: app/invoices/webapp/manifest.json
   - Quick check:
     cat app/invoices/webapp/manifest.json | sed -n '1,120p'

2) Check CAP currently served paths
   - CAP welcome page lists served web apps and services:
     curl -sS http://localhost:4004/ | sed -n '1,200p'
   - Look under "Web Applications:" and "Service Endpoints:" sections.

3) Check whether the app is deployed under /app/<app-id>
   - From manifest: app id is "invoice.processing.poc"
   - CAP typically exposes apps at /app/<folderName>/ or /<appId> depending on build.
   - Try:
     curl -sS -I http://localhost:4004/app/invoices/
     curl -sS -I http://localhost:4004/app/invoices/index.html
   - If 200 OK, UI is served. If 404 or "Cannot GET", UI is not served.

4) Inspect generated build (cds compiled output)
   - Build artifacts are created under gen/ after cds build.
     ls -la gen
     ls -la gen/app || true
   - If your app was built, look for gen/app/invoices or gen/srv/app content.

5) Run a cds build (if you want to generate/refresh UI artifacts)
   - Ensure Node 22 is active (recommended):
     export NVM_DIR="$HOME/.nvm"
     [ -s "$NVM_DIR/nvm.sh" ] && . "$NVM_DIR/nvm.sh"
     nvm use 22
   - Build:
     npx cds build
   - After successful build restart watch:
     pkill -f "cds watch" || true
     nohup npx cds watch > cds-watch.log 2>&1 &

6) Check cds-watch output/log for published apps
   - Tail the log:
     tail -n 200 cds-watch.log
   - The log shows "Web Applications:" and lists published apps and their paths.
   - If it shows "— none —", the UI was not published.

7) If UI is not published — common reasons & checks
   - Missing app folder under app/ — confirm app/invoices/webapp exists.
   - Manifest missing or malformed — confirm manifest.json is valid JSON and contains sap.ui5.rootView.
   - cds build did not include app sources — ensure cds build includes app (cdsrc.json build/tasks includes app).
   - Wrong app folder name or missing index.html in built output.

8) Quick local preview (static)
   - If you only want to preview the UI without CAP:
     cd app/invoices/webapp
     npx http-server -p 8080  # simple static server (install http-server if needed)
     open http://localhost:8080/index.html
   - Note: Many Fiori Elements apps require an OData backend (the app will try to call the OData URI configured in manifest).

9) Verify OData connectivity used by the UI
   - From manifest: dataSources.invoiceProcessing.uri = "/invoice-processing/"
   - Confirm the OData service exists:
     curl -sS http://localhost:4004/odata/v4/invoice-processing/$metadata | sed -n '1,80p'

10) If you're stuck — useful logs to paste back here
    - Output from:
      - curl -sS http://localhost:4004/ | sed -n '1,200p'
      - tail -n 200 cds-watch.log
      - ls -la gen/app || ls -la gen/srv/app || ls -la app/invoices/webapp
    - Any 404 or ENOENT errors you see in the browser or curl results

11) Summary: Quick smoke sequence you can run now
    export NVM_DIR="$HOME/.nvm"
    [ -s "$NVM_DIR/nvm.sh" ] && . "$NVM_DIR/nvm.sh"
    nvm use 22
    curl -sS http://localhost:4004/ | sed -n '1,200p'
    curl -sS http://localhost:4004/app/invoices/ -I
    curl -sS http://localhost:4004/odata/v4/invoice-processing/$metadata -I
    tail -n 200 cds-watch.log

If you want, I can run any of the above checks for you now — tell me which check to run (for example: "check root", "check app", "build & serve", or "preview static").