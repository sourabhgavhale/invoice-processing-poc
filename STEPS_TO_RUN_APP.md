How to run the Intelligent Invoice Processing POC (concise)
===========================================================

Run these commands from project root: /Users/I574377/Desktop/invoice-processing-poc

Prerequisites
-------------
- nvm (recommended) with Node 22+
- Python 3.9+ (3.11+ recommended)
- npm, npx, python, pip installed

1) Prepare Node environment (one shell)
---------------------------------------
export NVM_DIR="$HOME/.nvm"
[ -s "$NVM_DIR/nvm.sh" ] && . "$NVM_DIR/nvm.sh"
nvm install 22
nvm use 22
node -v && npm -v

2) Install Node deps (project root)
-----------------------------------
npm install

3) Deploy CDS model to local SQLite (seed CSV)
----------------------------------------------
npx cds deploy --to sqlite
# This creates db.sqlite and seeds sample data.

4) Start CAP (OData + UI serving)
--------------------------------
# Start in background and log to cds-watch.log
nohup npx cds watch > cds-watch.log 2>&1 &

# Verify CAP is listening
curl http://localhost:4004/ | sed -n '1,120p'
# OData metadata
curl http://localhost:4004/odata/v4/invoice-processing/$metadata | sed -n '1,40p'

5) Prepare Python backend
-------------------------
cd backend
python3 -m venv venv
source venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cd ..

6) Start Python backend
-----------------------
# From project root (ensures backend package imports work)
export PYTHONPATH=$(pwd)
source backend/venv/bin/activate
python -m backend.main
# Or background:
# backend/venv/bin/python -m backend.main > backend.log 2>&1 &

# Verify backend
curl http://localhost:8000/health
# Swagger: open http://localhost:8000/api/docs

7) Fiori UI (preview)
---------------------
- A minimal placeholder exists at:
  http://localhost:4004/invoices/webapp/index.html

- If you built a real Fiori UI, run:
  npx cds build
  pkill -f "cds watch" || true
  nohup npx cds watch > cds-watch.log 2>&1 &
  # Then check CAP root for published web apps:
  curl http://localhost:4004/ | sed -n '1,200p'

8) Stop servers / cleanup
-------------------------
# Stop CAP
pids=$(lsof -tiTCP:4004 -sTCP:LISTEN) && [ -n "$pids" ] && kill -9 $pids
pkill -f "cds watch" || true

# Stop backend
pids=$(lsof -tiTCP:8000 -sTCP:LISTEN) && [ -n "$pids" ] && kill -9 $pids
pkill -f "backend.main" || true

Useful logs
-----------
- CAP watch log: tail -n 200 cds-watch.log
- Backend log (background): tail -n 200 backend.log

Troubleshooting (quick)
-----------------------
- ModuleNotFoundError in Python: activate backend venv and run with PYTHONPATH=$(pwd) python -m backend.main
- cds deploy CSV/insert error: ensure db/data CSV headers match db/schema.cds field names
- CAP complains about node:sqlite or @cap-js: ensure Node 22 and use npm install

If you want I can:
- Run a smoke test now (start both servers and test endpoints), or
- Add a redirect so /app/invoices/ maps to /invoices/webapp/index.html.