How to check the Fiori UI (HEAD /app/invoices) — quick commands & interpretation
=================================================================================

Purpose
-------
Run a HEAD request (or a lightweight GET) against the UI path to determine whether the Fiori app is being served and to inspect status headers.

Commands (run from any shell)
-----------------------------
1) Simple HEAD check (HTTP headers only)
   curl -I http://localhost:4004/app/invoices/

2) If HEAD returns 404 or you want the response body:
   curl -sS http://localhost:4004/app/invoices/ | sed -n '1,120p'

3) Check the CAP root (shows published web apps and services)
   curl -sS http://localhost:4004/ | sed -n '1,200p'

4) Confirm OData metadata the UI would use
   curl -sS http://localhost:4004/odata/v4/invoice-processing/$metadata | sed -n '1,80p'

How to interpret results
------------------------
- HTTP/1.1 200 OK (HEAD): The app path exists. A subsequent GET should return the UI index or a redirect.
- HTTP/1.1 404 Not Found: CAP is not serving a web app at that path — the app wasn't published with cds build or the app folder/name mismatches the expected path.
- Response body "Cannot GET /app/invoices/": server is reachable but no resource at that path.
- CAP root shows "Web Applications: — none —": cds did not publish any UI apps; run cds build then cds watch.
- If OData $metadata returns XML, the backend exists — the UI may just be missing.

Common next steps if 404
-----------------------
1) Ensure app exists in repo: app/invoices/webapp
   ls -la app/invoices/webapp

2) Build and redeploy UI:
   export NVM_DIR="$HOME/.nvm"
   [ -s "$NVM_DIR/nvm.sh" ] && . "$NVM_DIR/nvm.sh"
   nvm use 22
   npx cds build
   pkill -f "cds watch" || true
   nohup npx cds watch > cds-watch.log 2>&1 &

3) Re-check HEAD:
   curl -I http://localhost:4004/app/invoices/

Extra troubleshooting
---------------------
- Check cds-watch log for lines that list published web apps:
  tail -n 200 cds-watch.log

- If CAP shows "Web Applications: — none —" after build, ensure cds build picked up the app (cds build writes into gen/). Check:
  ls -la gen/app || ls -la gen/srv/app

- Temporary quick-test: serve the webapp statically (no OData integration)
  cd app/invoices/webapp
  npx http-server -p 8080 --silent
  open http://localhost:8080/index.html
  (The app may try to call the backend; you can adjust manifest dataSource uri to point to full URL for testing)

If you want, I can run the HEAD check now and paste the raw response. Reply with "run head" to have me run:
   curl -I http://localhost:4004/app/invoices/