Are agents running now? Why was the UI blank? — Current state & next steps
========================================================================

Short answers
-------------
- Are agents currently being called?
  - Not automatically. Agents (OCR, Enrichment, Matching, Orchestrator) are invoked by the backend when you call endpoints (upload, process-ocr, etc.). Earlier the backend returned 500 on receipts endpoints (DB table mismatch), so agent flows never executed. I created a view and a fallback table so the backend can now access receipts; the backend process is running and healthy. Agents will run when you upload or explicitly call processing endpoints.

- Why the UI appeared blank?
  - The UI loads client code but tries to call GET /api/v1/receipts/ on load or on "Get Suggestions". That API was returning 500 due to "no such table: receipts" so the controller received no data and nothing rendered. Fixing the DB access and reloading the UI should show content (or at least not fail on that fetch).

What I changed (already applied)
- Created sqlite view mapping:
    CREATE VIEW IF NOT EXISTS receipts AS SELECT * FROM procurement_Receipt;
- Created a fallback receipts table (if backend attempted INSERT into receipts).
- Restarted the Python backend so it picks up the DB changes.
- Implemented a UI5-based frontend (app/invoices/webapp/*) and published via cds watch.

How to verify now (one-line checks)
-----------------------------------
1) Backend health
   curl http://localhost:8000/health

2) List receipts (should return 200 JSON)
   curl -sS http://localhost:8000/api/v1/receipts/ | jq .

3) Tail backend logs while you exercise the flow
   tail -f backend.log

4) Open the UI in a browser and refresh:
   http://localhost:4004/invoices/webapp/index.html
   - Open DevTools (Console + Network) and look for failing requests (404/500).

How to manually trigger a full agent flow (curl)
------------------------------------------------
1) Upload a file (this schedules orchestrator.process_receipt)
   curl -v -F "file=@/path/to/test.pdf" "http://localhost:8000/api/v1/receipts/upload"

2) (Optional) Trigger OCR synchronously for a receipt:
   curl -v -X POST "http://localhost:8000/api/v1/receipts/<receipt_id>/process-ocr"

3) Request suggestions:
   curl -sS "http://localhost:8000/api/v1/receipts/<receipt_id>/suggestions" | jq .

What to look for in backend.log to confirm agents ran
------------------------------------------------------
- Lines emitted by orchestrator_agent: look for "orchestrator" or "process_receipt" messages.
- Lines from ocr_agent: "OCR", "ocr result", confidence values.
- Lines from enrichment_agent: "enriched", "vendor lookup".
- Lines from matching_agent: "matchScore", "top matches" or similar.

Useful grep (run while tailing logs)
------------------------------------
grep -E "orchestrator|ocr_agent|ocr|enrich|matching|MatchSuggestion|ProcessingLog" backend.log -n || true

If you want me to run the end-to-end smoke test now
---------------------------------------------------
I can run it for you (upload a small test file, wait for processing, fetch suggestions and paste the backend logs). Reply "run-smoke" and I will execute these steps and return the results.

If you prefer to run locally (copy/paste)
----------------------------------------
Follow the "How to manually trigger a full agent flow" curl commands above. If anything fails (500 or empty results) paste the backend.log tail and I will analyze.

Notes & next steps
------------------
- Long-term the backend should use the same table names as CDS or a shared model; the view/table workaround is for POC convenience.
- After you confirm uploads work, I can:
  - improve the UI to show progress/status and agent logs,
  - add visual indicators for match suggestions and actions (accept/reject),
  - or refactor backend repository mappings to the procurement_... table names.