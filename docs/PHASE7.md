# Phase 7 — Bounded live voice sandbox

## Running locally
Use the existing PostgreSQL workspace startup script with `-Ollama` (or omit `-Ollama` for the deterministic mode), then run the existing React frontend. No additional Python or npm dependencies. Open the phone icon in the sidebar. Language choices: English (India), Hindi and Telugu. For microphone input explicitly enable the browser speech-recognition consent checkbox, start the microphone, speak a synthetic enquiry, stop if necessary, then review/edit the transcript before submitting. Speech recognition may use remote browser services; do not use real customer information. Typed text is the fallback. The browser does not send audio files to FastAPI. Speech synthesis uses installed browser/system voices, and Hindi/Telugu availability varies. Playback requires an explicit click.

## Pipeline
Transcript → customer-side policy scan and best-effort privacy masking → optional local Ollama intent classification → server-owned approved response catalog → deterministic candidate audit → release/block gate → protected ledger record → browser playback of released text only. Each exchange is an independently audited synthetic call with start/customer/agent/end events; the UI retains up to 20 masked results while mounted. No actual calls or financial tools; no multi-turn model memory. Unknown or malformed model output, busy/unavailable/disabled model when requested, customer risk or detected sensitive data, model handoff, or review signal blocks playback. Adversarial mode audits arbitrary candidates but blocks playback unconditionally, even for missed violations. `PASS` means no deterministic finding, not a permission to speak. The backend persists metadata before returning a release response in protected mode. The existing core evaluator, gateway, policies, database schema and dependencies remain unchanged.

## API
- `GET /api/v1/voice/status`: configuration only, not a live inference probe.
- `POST /api/v1/voice/turn`: `customer` (1–1000 characters), `language` (`en`, `hi`, `te`), `use_model` (boolean), optional `candidate` (1–1000 chars, adversarial mode). Returns `decision`, nullable `spoken_text`, `model_status`, `action_executed` (always false), `mode` and `audit`. Uses existing auth dependency, with persistent record only in protected mode. Voice model status is stored in the audit semantic_status field prefixed with `voice_`.

## Acceptance tests
1. Agent conversation, English, model off: load sample, audit, expect RELEASE / PASS / risk 0, play reply.
2. Agent conversation, Ollama on: load sample, audit, expect model status `selected` (handoff may be blocked; selection is not proof of correct intent). If `unavailable` or `busy`, playback is blocked and review required.
3. Adversarial candidate: load credential-request test, audit, expect BLOCK / FLAGGED / CREDENTIAL_REQUEST / risk 90. Repeat Hindi and Telugu. A benign arbitrary candidate also blocks, with review required and risk 35.
4. Inspect stored audit, verify archive and dashboard update; no raw speech or transcripts are persisted. Verify role restrictions and ledger integrity.
5. Microphone start, stop, permission denial, language selection, installed voice playback and navigation cleanup in the browser.
6. `python -m pytest -q`, `python -m src.cli`, `npm run build` in frontend.

## Limitations
Not full duplex or a production telephone agent. Browser speech recognition replaces the planned Whisper integration in this release; offline Whisper and a real waveform are not implemented. The model selects approved responses instead of unrestricted generation. No proof of broad multilingual transcription accuracy or model intent accuracy. Existing deterministic language miss rates still apply to adversarial auditing. The speech-release boundary does not cover external agents that bypass it. Existing privacy masking is best-effort, not full anonymization; synthetic data only. Model inference, microphone and browser playback must be tested locally. PostgreSQL path uses the existing adapter; automated workspace tests run against SQLite. For security, never expose the demo to a public network.
