# VoiceSentinel AI
**Yubi Problem 4 — AI Voice Agent Safety & Invariant Verification. Phase 4 development build.**

VoiceSentinel audits synthetic structured voice-agent events using deterministic state invariants, configurable multilingual intent rules, best-effort masking and optional local-model triage. The protected workspace adds authentication, persistent evidence, review decisions and an HMAC-SHA-256 ledger. No actual banking actions are executed.

## One-command sample evaluation
```sh
python -m src.cli
```
Expected: authorized sample PASS, unauthorized sample FLAGGED. This is a narrow smoke evaluation; the 100,000-call simulator and measured stress benchmarks are still pending. Docker candidate: `docker compose run --rm --build evaluator` (clean Docker build not yet verified).

## Local setup (Windows PowerShell)
From the repository root, use Python 3.13 and Node 22.12+:
```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.lock
python -m pip check
python -m pytest -q
```
For protected mode with a local SQLite database:
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\start-workspace.ps1
```
The script prompts for two distinct passwords (12–256 characters), generates a persistent secret in an ignored local file, and starts FastAPI on port 8001. Add `-Ollama` if the existing Qwen model is installed and running. For PostgreSQL, see [Phase 4 setup](docs/PHASE4.md).

In a second terminal:
```powershell
cd frontend
npm ci
npm run build
npm run dev
```
Use `npm install` once if `package-lock.json` has not yet been generated. Verify that `frontend/vite.config.ts` proxies `/api` to `http://127.0.0.1:8001` before starting Vite. Open http://127.0.0.1:5173. Swagger: http://127.0.0.1:8001/docs.

To run the previous stateless synthetic API without a database or login, leave `VOICESENTINEL_WORKSPACE` unset (or set it to `0`) and run `python -m uvicorn src.main:app --host 127.0.0.1 --port 8001`. This mode does not save audits. Never expose the demo to a public network.

## Architecture
React / Vite same-origin proxy → FastAPI → deterministic audit + optional advisory Ollama → metadata-only evidence → transactional SQLite/PostgreSQL ledger → administrator review and integrity verification. Stateless CLI shares the same core verifier. Review decisions are separate ledger entries; the original verdict is retained. See [Phase 4](docs/PHASE4.md) for RBAC, schema, tests and limitations. Earlier phases: [1](docs/PHASE1.md), [2](docs/PHASE2.md), [3](docs/PHASE3.md).

The software is an engineering challenge prototype, not a production financial authorization service or a compliance certification. Use synthetic data only. Mandatory final benchmarks, full submission report, Docker reproduction, and broader out-of-sample evaluation remain pending.
