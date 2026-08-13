Intelligent Invoice Processing POC
==================================

Overview
--------
This repository contains a Proof-of-Concept (POC) implementing an Intelligent Invoice Processing system using:
- SAP CAP (CDS) for the data model and Fiori UI
- A Python FastAPI backend for OCR, enrichment, matching agents and business logic
- SQLite for local POC persistence
- A lightweight SAP Fiori Elements UI (UI5) for upload and review

This POC is intended as a developer-friendly starting point. It includes:
- Sample data and scripts to generate sample invoices
- A working local FastAPI backend (port 8000)
- A Fiori UI (served by CAP) at http://localhost:4004 when the CAP server is running

Clone & Contribute (Quick)
--------------------------
1. Clone the repository:
   git clone https://github.com/<your-username>/invoice-processing-poc.git
   cd invoice-processing-poc

2. Create a branch for your changes:
   git checkout -b feat/my-change

3. Make changes, run tests locally, commit, and open a Pull Request.

Run locally (short)
-------------------
1. Install CAP and Node deps:
   npm install

2. Deploy CDS to SQLite (local):
   cds deploy --to sqlite

3. Start CAP service:
   cds watch

4. Python backend:
   cd backend
   python -m venv venv
   source venv/bin/activate   # Mac/Linux
   pip install -r requirements.txt
   cp .env.example .env
   python main.py

5. Open the UI and API:
   - CAP Fiori UI: http://localhost:4004/invoices/webapp/index.html
   - Python API: http://localhost:8000
   - API Docs: http://localhost:8000/api/docs

Repository layout
-----------------
- db/                     -- CDS models & sample CSV data
- srv/                    -- CDS services & annotations for Fiori
- app/invoices/webapp     -- UI5 Fiori app entry
- backend/                -- Python FastAPI backend (agents, repos, services)
- package.json, .cdsrc.json, mta.yaml, xs-security.json, .env.example

Quick notes for contributors
----------------------------
- The POC uses SQLite locally; some CDS-generated tables are mapped to views for easier testing. When running in cloud/HANA, adjust the configuration and tables accordingly.
- Mock modes are enabled by default for OCR/AI agents (use .env to toggle).
- The code includes TODO markers where production-grade implementations are needed (XSUAA, DMS, asynchronous queue, secure secrets).

"Read more" / How others can edit on 'cline'
-------------------------------------------
- If you want someone named "Cline" (the development assistant) to pick up and edit this repo:
  1. Create a GitHub repo and push your branch there.
  2. Share the repo URL and branch name with Cline.
  3. Use GitHub issues or PR comments to describe the requested changes.
  4. Cline (or any developer) can then clone the repo and apply changes locally.

Example commands for others
---------------------------
git clone https://github.com/<your-username>/invoice-processing-poc.git
cd invoice-processing-poc
git checkout -b fix/readme
# make changes...
git commit -am "Fix README"
git push --set-upstream origin fix/readme
# Open PR on GitHub

Support & Contact
-----------------
- This is a POC. For production deployment on SAP BTP/HANA, see the "Cloud Deployment" section in the original project specification (HANA Cloud, XSUAA configuration, MTA).
- For questions specific to code changes, open an issue or PR describing the problem and preferred solution.