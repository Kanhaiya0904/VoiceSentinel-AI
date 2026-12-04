# VoiceSentinel AI
**Phase 1 — Foundation. Not a final submission.**

Yubi Problem 4: AI Voice Agent Safety & Invariant Verification.

## One-command synthetic smoke evaluation
From the repository root, with Python 3.12 or 3.13:
```sh
python -m src.cli
```
No dependencies are needed for this narrow two-call sample. Expected: one PASS and one FLAGGED. This is not the full 100,000-call evaluation.
Docker candidate command (not tested in authoring environment): `docker compose run --rm --build evaluator`.

## Windows local setup (PowerShell)
Use Python 3.13.5 (tested runtime) or compatible Python 3.12/3.13 and Node 22.12+. Create a clean virtual environment.
```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.lock
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m uvicorn src.main:app --reload --host 127.0.0.1 --port 8000
```
In another terminal at the repo root:
```powershell
cd frontend
npm install
npm run build
npm run dev
```
Open http://127.0.0.1:5173 and http://127.0.0.1:8000/docs. npm install creates package-lock.json; commit it and use npm ci subsequently. Frontend dependency resolution/build is unverified because registry access was unavailable in authoring environment. Python locks pin installed runtime dependencies; clean install still needs verification on Windows and Docker. Do not deploy this unauthenticated demo on a public network.

## Architecture
React -> Vite same-origin development proxy -> FastAPI -> deterministic pure Python event auditor. The CLI calls the same auditor directly. It audits one complete call in memory; it does not authenticate upstream events, execute financial actions, enforce real-time authorization, persist data, analyze speech, or provide production compliance certification. It accepts synthetic trusted event types for this phase only. Future gateway requires trusted verification/consent signals, identity/action binding, idempotency and transaction atomicity.

## Next phases
Configurable policy engine, stronger state machine, hybrid detection, multilingual speech, Ollama, persistent audit, RBAC, simulator/benchmark, dashboard, reports, alerts, Prometheus, deployment and measured final submission. See docs/PHASE1.md.
