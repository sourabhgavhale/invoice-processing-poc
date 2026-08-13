Run the POC locally — concise step-by-step commands
==================================================

Run these commands from project root: /Users/I574377/Desktop/invoice-processing-poc

Prerequisites
-------------
- Node (use nvm): Node 22+ recommended
- Python 3.11+ (or 3.9+ available)
- npm, npx, python, pip available

Quick start — CAP (CDS) + SQLite
--------------------------------
1. Ensure Node 22 in this shell:
   export NVM_DIR="$HOME/.nvm"
   [ -s "$NVM_DIR/nvm.sh" ] && . "$NVM_DIR/nvm.sh"
   nvm install 22
   nvm use 22
   node -v && npm -v

2. Install (if you haven't):
   npm install

3. Deploy CDS to local SQLite (build DB and seed CSV data):
   npx cds deploy --to sqlite

4. Start CAP in watch mode (serves OData and any built web apps):
   nohup npx cds watch > cds-watch.log 2>&1 &

5. Verify CAP root and OData:
   curl http://localhost:4004/         # CAP welcome page
   curl -I http://localhost:4004/app/invoices/   # UI HEAD (if published)
   curl http://localhost:4004/odata/v4/invoice-processing/$metadata  # OData metadata

Python backend (FastAPI)
------------------------
1. Create & activate venv (one-time):
   cd backend
   python3 -m venv venv
   source venv/bin/activate

2. Install Python deps:
   pip install --upgrade pip
   pip install -r requirements.txt

3. Start backend (foreground for logs):
   # From project root (recommended)
   export PYTHONPATH=$(pwd)
   source backend/venv/bin/activate
   python -m backend.main

   Or run in background:
   backend/venv/bin/python -m backend.main > backend.log 2>&1 &

4. Verify API:
   curl http://localhost:8000/health
   open http://localhost:8000/api/docs  # Swagger UI

Fiori UI (preview placeholder)
------------------------------
- If UI sources exist and were built by cds, CAP serves them under /app or under /<appFolder>/.
- In this workspace a placeholder was created and is reachable at:
  http://localhost:4004/invoices/webapp/index.html

Stopping servers & cleanup
--------------------------
- Stop CAP/watch:
  pids=$(lsof -tiTCP:4004 -sTCP:LISTEN) && [ -n "$pids" ] && kill -9 $pids
  pkill -f "cds watch" || true

- Stop backend:
  pids=$(lsof -tiTCP:8000 -sTCP:LISTEN) && [ -n "$pids" ] && kill -9 $pids
  pkill -f "backend.main" || true

Useful logs & debug
-------------------
- CAP watch log: tail -n 200 cds-watch.log
- Backend log (if started background): tail -n 200 backend.log
- Show built artifacts: ls -la gen/app || ls -la gen/srv/app
- Show app manifest: cat app/invoices/webapp/manifest.json

Troubleshooting pointers
------------------------
- If CDS deploy fails due to CSV/field mismatch: ensure db/data CSV headers match CDS fields.
- If Node/CDS errors about node:sqlite or @cap-js, ensure you're using Node 22 and run npm install again.
- If Python ModuleNotFoundError: ensure venv activated and PYTHONPATH includes project root or run python -m backend.main from project root.

Quick checklist (current status)
- [x] CDS model and sample data created
- [x] CAP deployed to SQLite (db.sqlite)
- [x] Python dependencies installed and backend ready
- [x] Minimal placeholder UI added and served at /invoices/webapp/index.html
- [ ] Run a full smoke test (user to run or request automation)

If you want I can:
- Run a smoke test now (start CAP/watch + backend and curl endpoints), or
- Create a redirect so /app/invoices -> /invoices/webapp/index.html, or
- Package the project for deployment (mta.yaml validation).

Tell me which follow-up action you want next.