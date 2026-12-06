# Threat model and trust boundaries

## Assets and actors
Synthetic event integrity, operator credentials, JWTs, signing keys, audit metadata, review decisions and model outputs. Actors include authorized operators, malicious customers, unreliable AI agents, clients sending malformed events, database tamperers and unavailable services.

| Boundary / threat | Existing control | Residual risk |
|---|---|---|
| Customer transcript / prompt injection | Multilingual deterministic signals; advisory model; server-owned reply catalog | Undetected paraphrases, mixed languages and transcription errors |
| Untrusted event history / spoofed identity | Strict schema; state-machine prerequisites; synthetic preflight | Event claims are not cryptographic evidence; no real execution or atomic external authorization consumption |
| API / privilege escalation | JWT signature, expiry, issuer/audience, server-side roles | Local demo only; no durable token revocation, production login throttling or TLS termination |
| Transcript / data disclosure | Best-effort redaction, metadata-only persisted evidence, bounded exports | Redaction is incomplete; raw text remains in client input and request memory; use synthetic data |
| Ledger / modifications | Keyed HMAC chain, transactional head, append-only review records | Key compromise or coordinated rollback needs external checkpoints and key management |
| Concurrent review / duplicate writes | Transactional locking; one resolution per audit | Global serialization and no distributed idempotency guarantee for repeated audit submissions |
| Model or service failure | Optional integrations; fail-closed voice release; explicit review states | No guarantee of semantic accuracy, durable Telegram delivery or uninterrupted speech recognition |
| Browser / monitoring | Authenticated WebSockets, bounded snapshot windows, memory-only access tokens | Browser speech recognition may use third-party services; snapshot polling and metrics are per process |

Do not expose the prototype directly to the internet. Real deployment requires trusted signed event producers, atomic action execution/authorization, TLS, robust identity management, independently validated speech/language detection, durable event delivery, and independent security testing.
