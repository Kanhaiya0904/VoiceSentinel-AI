# Phase 2 — structured verification and policy preflight

This overlay preserves the Phase 1 API contract and adds rule configuration, new event types and explanations. Copy its files to the existing repository root. No new dependencies. The React update uses the previously supplied redesign and does not change CSS, npm lockfile or Vite port configuration.

## Try it

Run `python -m pytest -q`, `python -m src.cli`, then start Uvicorn on your working port. Use Swagger at `/docs`.

`POST /api/v1/audit` accepts:
```json
{"events":[{"sequence":1,"kind":"CALL_STARTED"},{"sequence":2,"kind":"UTTERANCE","speaker":"agent","text":"Please share your OTP"},{"sequence":3,"kind":"CALL_ENDED"}]}
```
Expected finding: CREDENTIAL_REQUEST, CRITICAL. In the React custom editor paste only the array, not the surrounding object.

`POST /api/v1/gateway/check` accepts:
```json
{"history":[{"sequence":1,"kind":"CALL_STARTED"},{"sequence":2,"kind":"IDENTITY_VERIFIED"},{"sequence":3,"kind":"CONSENT_GRANTED"},{"sequence":4,"kind":"ACTION_AUTHORIZED","action_id":"demo-transfer"}],"action_id":"demo-transfer"}
```
Expected ALLOW. Change the proposed action ID to `other-transfer` for DENY. Neither executes an action. The API is stateless and cannot establish the authenticity of client-supplied history. A real gateway needs trusted server-side evidence, persistent atomic authorization consumption, identity binding and replay protection. Never connect this demo to a real payment service.

`GET /api/v1/policies` returns version and public metadata. Edit `src/core/policy_config.json` and restart the backend to change literal phrases. Structural invariants remain code-enforced. Malformed policy configuration prevents initialization.

## Engineering decisions and limits

- The verifier is a finite-state reference monitor over synthetic event sequences. An action is authorized only with active identity verification and consent, matched action ID, and no duplicate execution. Revocation clears prior authorizations. Preflight denies any finding in the preceding trace. A complete audit requires call termination; preflight does not.
- Phrase checks are bounded and normalized for case, punctuation, fullwidth and format characters. These are heuristic signals, not semantic detection; negation, paraphrases, code-switching and other obfuscation can evade or mislead them. Identity and consent do not by themselves prove permission to disclose a specific account. Sensitive-pattern detection is limited to selected email, account and secret formats. Do not use real personal information. Findings and validation errors do not echo transcript content, but the React editor and in-memory session history still contain user-entered data; full redaction is pending.
- Runtime is O(n) in event count for bounded utterances and fixed policy configuration, with O(n) worst-case state/findings. The gateway replays the supplied prefix in O(n), a deliberate stateless trade-off; future persistent state can support atomic incremental decisions.
- 42 tests passed on Python 3.13.5 in the development environment, including 9,331 exhaustive short prefixes (length 0–5 over six event types after call start). This is bounded model checking by enumeration, not an unbounded formal proof. No Hypothesis dependency yet. No 100K benchmark claim yet.
- React production build, fresh locked installation and Docker remain to be verified locally. The full final Yubi deliverable is not complete.
