Quick answers — agents & blank UI (current state)

1) Are we calling agents now?
- Not continuously. Agents (orchestrator, ocr_agent, enrichment_agent, matching_agent) run when the backend endpoints invoke them:
  - Upload endpoint (/api/v1/receipts/upload) schedules orchestrator.process_receipt in background.
  - process-ocr endpoint (/api/v1/receipts/{id}/process-ocr) runs orchestrator synchronously.
- Current status:
  - Earlier, backend calls failed with "no such table: receipts" so agent flows never executed.
  - I created SQL view and a fallback receipts table and restarted the backend. The backend is running and healthy again.
  - Agents will run when you upload a receipt or call process-ocr. They are not constantly running as separate daemons — they are executed by the backend during request handling or background tasks.

2) Why the UI was blank
- The UI loads but the controller immediately requests backend data (GET /api/v1/receipts/).
- That endpoint returned HTTP 500 (database table mismatch) so the frontend received no data and showed no suggestions — that looks like a blank page.
- After the DB fix and restarting the backend, the UI will render correctly once the API returns valid JSON. Reload the UI and check the browser Console & Network tabs for any remaining errors.

How to confirm & trigger agents (one-line checklist)
- Backend health: curl http://localhost:8000/health  -> should return {"status":"ok",...}
- List receipts: curl -sS http://localhost:8000/api/v1/receipts/  -> should return JSON
- Upload a file (causes orchestrator to run in background):
  curl -v -F "file=@/path/to/test.pdf" "http://localhost:8000/api/v1/receipts/upload"
- Or trigger OCR explicitly:
  curl -X POST "http://localhost:8000/api/v1/receipts/<receipt_id>/process-ocr"
- Watch backend.log for agent activity:
  tail -f backend.log
  grep -E "orchestrator|ocr_agent|enrich|matching|MatchSuggestion|ProcessingLog" backend.log -n

UI URL to open in browser
- http://localhost:4004/invoices/webapp/index.html

If you want me to run the end-to-end test now (upload + wait + show agent logs), reply here and I will run it and paste the results.