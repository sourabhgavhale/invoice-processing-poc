Commands and step-by-step checklist to finish local setup and verification
=========================================================================

Context
-------
You asked for the exact commands to finish setup locally. Below are concise, ordered commands you can run in your terminal. They cover both CAP (cds) and the Python backend. Pick the "v10" (modern) or "v9" (legacy) CAP path depending on your preference. I include helpful troubleshooting commands for the ModuleNotFoundError you saw.

IMPORTANT: Run these commands from the project root: /Users/I574377/Desktop/invoice-processing-poc

Task progress
-------------
- [x] Fixed CSV headers (db/data/*.csv)
- [x] Cleaned environment and prepared to reinstall node modules
- [x] Reinstalled node modules and attempted fresh cds deploy
- [ ] Start CAP server (cds watch) and verify
- [ ] Verify Python backend health

A. Prepare environment (nvm + Node)
----------------------------------
# Load nvm into this shell (run every new terminal session or add to your shell rc)
export NVM_DIR="$HOME/.nvm"
[ -s "$NVM_DIR/nvm.sh" ] && . "$NVM_DIR/nvm.sh"

# Install and use Node 22 (recommended for @sap/cds v10)
nvm install 22
nvm use 22
node -v
npm -v

B. Choose CAP path
------------------

Option v10 (recommended: Node >=22 + @sap/cds v10 + @cap-js/sqlite)
- Use this if you want latest CAP / sqlite adapter support.

1) Ensure package.json contains:
   "@sap/cds": "^10.0.0",
   "@sap/cds-dk": "^10.0.0"

2) Clean and install:
   rm -rf node_modules package-lock.json
   npm cache clean --force
   npm install

3) Install the sqlite adapter that matches CAP v10:
   npm install @cap-js/sqlite --save

4) Deploy & run:
   npx cds deploy --to sqlite
   npx cds watch

Option v9 (alternate: keep @sap/cds v9 and avoid @cap-js/sqlite)
- Use this if you prefer older CAP and avoid upgrading Node beyond v20.

1) Ensure package.json contains:
   "@sap/cds": "^9.0.0",
   "@sap/cds-dk": "^9.0.0"

2) Remove any @cap-js packages if present:
   npm uninstall @cap-js/sqlite @cap-js/db-service --save || true

3) Clean and install:
   rm -rf node_modules package-lock.json
   npm cache clean --force
   npm install

4) Deploy & run:
   npx cds deploy --to sqlite
   npx cds watch

C. Fix CSV / CDS mismatch (already updated)
-------------------------------------------
- Confirm CSV headers match the CDS entity fields:
  - db/data/procurement-Vendor.csv header should include 'currency' (not currency_code)
  - db/data/procurement-PurchaseOrder.csv header should include 'currency'

D. Troubleshooting cds deploy errors
-----------------------------------
If you get "INSERT ... has no column named <x>" error:
- Run:
  npx cds compile --to sql | sed -n '1,200p'
  # Inspect the generated SQL to confirm table/column names
- Adjust CDS or CSV accordingly and re-run deploy.

If you get "No such built-in module: node:sqlite" or other runtime errors:
- Ensure you're using Node >=22 for CAP v10. Use `nvm use 22`.
- Remove and reinstall node_modules after switching Node.

E. Start Python backend (recommended approach)
----------------------------------------------
cd backend
# create venv using the Python you intend to use (python3 or python3.11)
python3 -m venv venv
# activate venv (Mac/Linux)
source venv/bin/activate
# upgrade pip and install
python -m pip install --upgrade pip
pip install -r requirements.txt

# Start the backend (runs on port 8000)
python -m backend.main

F. Verify services (after both servers running)
-----------------------------------------------
# CAP OData (Fiori) - default port 4004 when cds watch runs
curl -sS http://localhost:4004/ --fail || echo "CAP not responding or OData root not exposed"

# FastAPI health
curl -sS http://localhost:8000/health || echo "Backend health not responding"

# Swagger / OpenAPI
open http://localhost:8000/api/docs

G. Check logs if something fails
--------------------------------
# CAP watch logs
tail -n 200 cds-watch.log

# Python backend logs (if started in background redirected to backend.log)
tail -n 200 backend.log

H. Fixing "ModuleNotFoundError: No module named 'backend'"
----------------------------------------------------------
This error usually happens when:
- You run `python backend/main.py` from within the backend folder rather than `python -m backend.main` from project root with the backend package on PYTHONPATH, or
- backend package is missing __init__.py (I created backend/__init__.py), or
- venv not activated.

Correct commands:
cd /Users/I574377/Desktop/invoice-processing-poc
source backend/venv/bin/activate
python -m backend.main
# or, if you prefer:
python backend/main.py
# but ensure current working directory and PYTHONPATH are correct:
PYTHONPATH=$(pwd) python backend/main.py

I. If you want me to run these steps automatically
---------------------------------------------------
Reply with one of:
- "auto v10"  -> I will switch to Node 22, set package.json to v10, install adapter and deploy.
- "auto v9"   -> I will revert to v9, remove @cap-js packages, reinstall and deploy.
- "manual"    -> I will stop and wait for you to run the commands above and paste outputs you want me to analyze.

End of commands.