UI Status — summary and next steps
=================================

Summary (current state)
- A Fiori manifest exists: app/invoices/webapp/manifest.json
- There is no webapp content (no index.html or UI5 app files) in app/invoices/webapp — listing shows only manifest.json
- cds build did not produce web app artifacts under gen/app or gen/srv/app (gen/app is missing)
- CAP server is running and exposes the OData service at:
  - http://localhost:4004/odata/v4/invoice-processing
- CAP root confirms "Web Applications: — none —" and GET /app/invoices returns 404 or "Cannot GET /app/invoices/"

Conclusion
- There is not a runnable Fiori UI deployed by CAP right now. The manifest is present, but the UI sources (views/controllers or generated Fiori Elements app files) are missing, so cds will not publish the app.

Immediate options you can take
1) Quick local preview (static)
   - If you want to see a static placeholder, create a minimal index.html in app/invoices/webapp and then run:
     npx cds build
     pkill -f "cds watch" || true
     nohup npx cds watch > cds-watch.log 2>&1 &
   - Then check:
     curl -I http://localhost:4004/app/invoices/

2) Build & publish a real Fiori Elements app (recommended)
   - If you want the full Fiori Elements app, you must provide the app UI sources (XML views / annotations) or generate the app from CDS using tools (e.g., sap templates).
   - Typical flow:
     - Add UI files under app/invoices/webapp (index.html is optional for FE; manifest + annotations and generated templates are required)
     - Run: nvm use 22 && npx cds build && pkill -f "cds watch" || true && nohup npx cds watch > cds-watch.log 2>&1 &
     - Confirm web apps published in cds-watch.log and open /app/invoices/

3) Temporary symlink / workaround (not ideal)
   - If some CAP code expects an app but the actual files are elsewhere, create a symlink so CAP finds files. This was used earlier for static css, but a proper UI requires app files.

Detailed checks (commands)
- Confirm manifest:
  cat app/invoices/webapp/manifest.json
- Check UI folder:
  ls -la app/invoices/webapp
- Check generated folders:
  ls -la gen/app || ls -la gen/srv/app
- Check CAP published apps:
  curl -sS http://localhost:4004/ | sed -n '1,200p'
- Check cds watch log:
  tail -n 200 cds-watch.log

If you want me to:
- "create-minimal-ui": I will add a minimal index.html under app/invoices/webapp, run cds build, restart cds watch and verify /app/invoices responds (quick preview).
- "build-ui": I will run npx cds build and restart cds watch again (already attempted previously, but I can re-run and show logs).
- "do-nothing": I stop and you continue locally.

Tell me which of the above actions to run ("create-minimal-ui", "build-ui", or "do-nothing").