Fix: "ModuleNotFoundError: No module named 'loguru'" — exact commands to run locally
===========================================================================

Run these commands from the project root: /Users/I574377/Desktop/invoice-processing-poc

1) Activate the project's Python venv (preferred)
   - Mac / Linux:
     cd backend
     # if venv exists:
     source venv/bin/activate
     # verify
     python -V
     pip -V

2) Install the missing package(s)
   - While the venv is active (or prefix with backend/venv/bin/pip):
     pip install loguru==0.7.2

   - If you do not have the venv, create it and install dependencies:
     python3 -m venv venv
     source venv/bin/activate
     python -m pip install --upgrade pip
     pip install -r requirements.txt
     # then explicitly ensure loguru exists:
     pip install loguru==0.7.2

3) Start the backend in the foreground (so you can see startup logs)
   - From project root (recommended):
     # make sure the package import path is correct
     export PYTHONPATH=$(pwd)
     source backend/venv/bin/activate
     python -m backend.main

   - Or, run directly via venv:
     backend/venv/bin/python -m backend.main

4) Quick health check (in another terminal)
   curl -sS http://localhost:8000/health

   Expected: {"status":"ok","service":"Invoice Processing POC","version":"0.1.0"}

5) If you still see ModuleNotFoundError for loguru (or other lib):
   - Confirm pip list:
     pip show loguru
   - Confirm which python pip installed to:
     python -c "import sys; print(sys.executable); import loguru; print(loguru.__version__)"
   - Confirm PYTHONPATH is correct:
     python -c "import sys; print(sys.path)"

6) If you prefer to run backend in background (nohup):
   source backend/venv/bin/activate
   nohup python -m backend.main > ../backend.log 2>&1 &

   Then tail logs:
   tail -n 200 ../backend.log

7) If the backend runs but /health returns Not Found:
   - Ensure you started the app from project root or with PYTHONPATH pointing to project root.
   - Use: PYTHONPATH=$(pwd) python -m backend.main
   - Confirm backend/main.py includes the /health route (it does in this POC).

8) If problems persist, paste these outputs:
   - python -V
   - which python
   - pip -V
   - pip show loguru
   - PYTHONPATH=$(pwd) python -c "import loguru; print('ok', loguru.__version__)"  (run from project root)
   - tail -n 200 backend.log

Notes
-----
- I created backend/__init__.py earlier so "from backend..." imports should work when the project root is on PYTHONPATH or you run with -m from project root.
- Prefer starting backend using "python -m backend.main" from project root (or set PYTHONPATH) to avoid ModuleNotFoundError.
- If you want, I can run these commands for you automatically — reply "run" and I will execute them. Otherwise run the commands above and paste outputs if you hit errors.