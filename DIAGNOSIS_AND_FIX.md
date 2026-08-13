Diagnosis: agents not running & UI blank (what I found)
=====================================================

Summary of findings
- The CAP service created namespaced tables (e.g. procurement_Receipt) in SQLite.
  - SQLite tables: procurement_Receipt, procurement_OCRExtractedData, procurement_MatchSuggestion, etc.
- The Python backend is attempting to query a table named receipts (lowercase plural).
  - Error in backend logs: sqlite3.OperationalError: no such table: receipts
  - This causes endpoints used by the UI (GET /api/v1/receipts/) to return 500. The UI code calls that endpoint on "Get Suggestions" and to list receipts — when the API fails the frontend can appear broken or blank.
- I searched backend.log and did not find evidence that agents (ocr, orchestrator, enrichment, matching) are running. Agents are invoked by backend endpoints; because the receipts endpoints are failing due to the missing table, the orchestration path hasn't been hit.
- The UI served (http://localhost:4004/invoices/webapp/index.html) but attempts to fetch backend data immediately; a failing API call or JS error can make the UI appear blank or not behave as expected. Check browser console for JS errors (likely caused by failing fetch to /api/v1/receipts/).

Why this happened
- CAP (CDS) uses the namespace and generates HANA/SQL artifacts with names like procurement_Receipt.
- The backend's repositories expect different table naming (receipts) — probably because backend was scaffolded with different ORM model names or intended to use its own SQLAlchemy models.
- Without table name alignment (or ORM model mapping), backend queries fail, preventing agents from being executed.

Two practical fixes (pick one)
1) Create simple SQL view aliases so backend queries continue working without modifying backend code.
   - Quick, non-invasive for POC.
   - Example: create a SQL view named receipts that selects all columns from procurement_Receipt.
   - Command to run (project root):
     sqlite3 db.sqlite "CREATE VIEW IF NOT EXISTS receipts AS SELECT * FROM procurement_Receipt;"
   - If other backend queries expect other table names (e.g., ocr_extracted_data), create similar views:
     sqlite3 db.sqlite "CREATE VIEW IF NOT EXISTS ocrextracteddatas AS SELECT * FROM procurement_OCRExtractedData;"
     (but confirm names first)
   - After creating views restart backend (or it will pick up the view immediately) and retry UI.

2) Align backend repositories to use the namespaced tables (preferred long-term)
   - Update SQLAlchemy models / repository queries to reference procurement_Receipt and other generated tables, or
   - Add SQLAlchemy models (declarative) matching the CDS model and run init_db() so the backend owns & creates tables instead of relying on cds deploy.
   - This approach is cleaner for production but requires code changes in backend/database/models.py and repository code.

Steps I recommend now (safe & fast)
- 1) Create view alias for receipts and any other missing tables used by backend:
    sqlite3 db.sqlite "CREATE VIEW IF NOT EXISTS receipts AS SELECT * FROM procurement_Receipt;"
- 2) Restart backend so endpoints reflect change:
    pkill -f "backend.main" || true
    backend/venv/bin/python -m backend.main > backend.log 2>&1 &
    sleep 2
- 3) Verify backend endpoint:
    curl http://localhost:8000/api/v1/receipts/
- 4) Open the UI in a browser and check browser console (Cmd+Opt+J on macOS) for frontend errors.
- 5) If receipts endpoint works, trigger upload and Get Suggestions from UI; check backend.log for orchestrator/agent logs.

Would you like me to:
- A) Create the receipts view now (I will run the sqlite3 command and restart backend), or
- B) Modify backend repositories to use procurement_* table names (I will update repository code), or
- C) Just give you the exact commands to run locally (I will not change anything).

Pick "A", "B", or "C" and I will proceed.