# VoiceSentinel AI
**Yubi Problem 4 — AI Voice Agent Safety & Invariant Verification. Final engineering challenge release (Phase 10 packaging).**

VoiceSentinel audits synthetic structured voice-agent events using deterministic state invariants, configurable multilingual intent rules, best-effort masking and optional local-model triage. The protected workspace adds authentication, persistent evidence, review decisions and an HMAC-SHA-256 ledger. No actual banking actions are executed.

## One-command sample evaluation (recommended for reviewers)
From the repository root, with Docker Desktop/Engine and Compose v2 running:

```sh
docker compose run --rm --build evaluator
```

The default container target uses Python 3.13.5 and the standard library only. It runs two reference calls and three dynamically seeded 1,000-call workloads (challenge, structural, validation), with networking disabled at runtime. JSON includes verdicts, confusion matrices, latency, throughput and counterexamples. Exit 0 means expected reference verdicts/codes and zero tested structural misses; language misses remain visible. Exit 1 signals failure of that acceptance criterion. No DB, API key, React build, audio, Ollama, or real customer data is needed. Base-image download time depends on network/cache; verify the clean build plus execution against the three-minute cutoff on the submission machine. The Python release tag is pinned, not the registry digest.

Equivalent offline command with Python 3.13.5 installed (no third-party packages):

```sh
python -m src.evaluate
```

`python -m src.cli` remains a minimal two-call smoke test. Change the evaluator seed and call count with `python -m src.evaluate --seed 42 --calls 1000`. Custom event arrays can be submitted to `POST /api/v1/audit`; see Swagger and `docs/PHASE2.md` for schema. Use synthetic data only.

## Local setup (Windows PowerShell)
From the repository root, use Python 3.13.5 (tested core; compatible local 3.13 patch releases may work) and Node 22.16.0 or compatible Node 22.12+. Create a virtual environment if absent with `py -3.13 -m venv .venv`:
```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.lock -r requirements-monitoring.lock -r requirements-postgres.lock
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
The committed `frontend/package-lock.json` is required for reproducible frontend builds. If absent, generate it once with `npm install`, verify `npm ci` and commit it. Verify that `frontend/vite.config.ts` proxies `/api` to `http://127.0.0.1:8001` before starting Vite. Open http://127.0.0.1:5173. Swagger: http://127.0.0.1:8001/docs.

To run the previous stateless synthetic API without a database or login, leave `VOICESENTINEL_WORKSPACE` unset (or set it to `0`) and run `python -m uvicorn src.main:app --host 127.0.0.1 --port 8001`. This mode does not save audits. Never expose the demo to a public network.

## Architecture
React / Vite same-origin proxy → FastAPI → deterministic audit + optional advisory Ollama → metadata-only evidence → transactional SQLite/PostgreSQL ledger → administrator review and integrity verification. Stateless CLI shares the same core verifier. Review decisions are separate ledger entries; the original verdict is retained. See [Phase 4](docs/PHASE4.md) for RBAC, schema, tests and limitations. Earlier phases: [1](docs/PHASE1.md), [2](docs/PHASE2.md), [3](docs/PHASE3.md).

```mermaid
flowchart TD
    UI[React security workspace] --> API[FastAPI + JWT / RBAC]
    API --> Core[State verifier + policy engine]
    CLI[Offline evaluator / seeded benchmark] --> Core
    Core --> Triage[Risk scoring + masking]
    Triage -. optional .-> LLM[Local Ollama advisory review]
    Triage --> Ledger[Transactional metadata ledger]
    Ledger --> Review[Investigation / reports / live snapshots]
    Ledger -. optional .-> Alerts[Telegram alerts]
    API --> Voice[Voice sandbox: audited approved replies]
```

The software is an engineering challenge prototype, not a production financial authorization service or a compliance certification. Use synthetic data only. Synthetic benchmark reports are included. End-to-end HTTP/database load testing, broader independent evaluation and local clean Docker verification remain separate acceptance checks.

## Phase 5: adversarial laboratory and benchmarking
```powershell
python -m src.lab.benchmark --calls 100000 --seed 2027 --workers 2 --output benchmarks/results/local-challenge-100k.json
python -m src.lab.benchmark --calls 1000 --seed 2027 --split baseline
python -m src.lab.benchmark --calls 10000 --seed 42 --profile structural
```
The React sidebar code icon opens the laboratory (up to 5,000 calls per experiment). Runs use the deterministic analysis pipeline with no Ollama, database writes, actual calls or financial execution. They do not change the existing audit ledger. The CLI supports up to 1 million calls and 8 workers. Reports include observed classification metrics, exact code match, structural misses, latency and environment. See [Phase 5](docs/PHASE5.md) for methodology and limitations.

## Phase 6: operational dashboard
Sign into the protected workspace to see the security overview, with a selectable latest-50/250/1,000-audit window, activity and severity charts, pending review queue, and direct investigation links. Overview numbers come from persisted audits, not synthetic lab results. Optional 15-second polling refreshes the snapshot. The Policy and gateway page reads the current policy version and performs a synthetic preflight check without executing actions. See [Phase 6](docs/PHASE6.md).

## Phase 7: live voice sandbox
Open the phone icon in React. Choose English, Hindi or Telugu; type a synthetic customer request or explicitly opt into browser speech recognition. Confirm the transcript, select Agent conversation, and click Audit voice turn. If the server returns RELEASE, click Play approved reply. Optional Ollama intent selection uses the existing local model; only server-owned response text can be released. Adversarial candidate mode accepts custom agent text but never releases it for speech, regardless of detection result. Protected mode saves structured audit metadata (not audio or transcripts). Browser recognition may use a remote service, and playback depends on installed voices. See [Phase 7](docs/PHASE7.md).

## Phase 8: live monitoring and report exports
Install the optional pinned monitoring dependencies with `python -m pip install -r requirements-monitoring.lock`, then restart the protected backend and React frontend. The signal icon opens authenticated WebSocket snapshots, CSV/PDF exports and optional administrator Telegram testing and Prometheus metrics. The Vite proxy supports WebSocket upgrades and defaults to port 8001; set `VOICESENTINEL_API_TARGET` to override. To enable optional automatic alerts, use the protected startup script with `-Telegram -AutoAlerts`; never commit credentials. See [Phase 8](docs/PHASE8.md) for setup, scrape example, limits and acceptance checks. The standalone evaluator remains independent of monitoring extras.

## Phase 9: performance and detection evaluation
The core engine uses a fast ASCII normalization path, bounded caching of static vocabulary only, and broader lexical intent signals. Policy version 3.1 preserves all structural authorization rules. Compare `benchmarks/results/phase9-before-100k.json` and `phase9-after-100k.json` for matched two-worker workloads, and `phase9-validation-10k.json` for additional synthetic cases. The lab has an additional validation bank (not independent real-world data).
```powershell
python -m src.lab.benchmark --calls 100000 --seed 2027 --workers 2 --output benchmarks/results/local-phase9-100k.json
python -m src.lab.benchmark --calls 10000 --seed 9137 --split validation --workers 2 --output benchmarks/results/local-phase9-validation.json
python -m src.lab.benchmark --calls 1000000 --seed 2027 --workers 2 --output benchmarks/results/local-phase9-1m.json
```
See [Phase 9](docs/PHASE9.md) for comparison, limits and scaling plan. Language misses are not structural invariant failures; a PASS verdict is not a guarantee of safe speech. All benchmark data are synthetic and excluded from the persistent archive.

## Release documentation and evaluation evidence

- [Submission report](SUBMISSION.md) (maximum 800 words).
- [Threat model and limitations](docs/THREAT_MODEL.md).
- [Performance methodology, evidence and scalability](docs/PHASE9.md).
- [AI assistance audit log](docs/AI_ASSISTANCE_LOG.md).
- [Final release and freeze procedure](docs/PHASE10.md).
- Benchmark JSON: `benchmarks/results/`.

CI runs the pinned backend dependency install, full Python test suite, offline evaluator, locked React production build and Docker sample evaluation on Ubuntu 24.04. The optional API container starts in stateless synthetic mode on port 8001: `docker compose --profile api up --build api`. The protected local workspace remains the recommended UI demonstration path. No secrets belong in Git.
