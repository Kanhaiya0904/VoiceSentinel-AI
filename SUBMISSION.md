# Problem 4 â€” AI Voice Agent Safety & Invariant Verification

**Candidate Name:** Kanhaiya Kumar  
**Institution & Roll Identifier:** VIT-AP University | 23BCE7940  
**GitHub Repository Link:** https://github.com/Kanhaiya0904/VoiceSentinel-AI  
**Target Commit Hash:** 2dc77c652250abe240b20a3b7b50da49aed531fd  

## 1. Problem Definition
VoiceSentinel AI audits autonomous voice-agent event streams for policy and authorization violations at a target workload of 100,000 calls/day (1.16 calls/s on average). It separates structural safety from uncertain language interpretation. This prototype processes synthetic transcripts and action events; it neither executes financial transactions nor claims regulatory certification.

## 2. Solution Approach with usecase
1. An administrator or analyst submits a conversation or runs a simulated voice turn.
2. The verifier evaluates sequence, identity, consent, action authorization and policy signals; privacy masking and heuristic risk scoring produce explainable findings.
3. Optional local Ollama review can escalate but cannot override deterministic violations. The voice sandbox releases only audited, server-owned replies; custom adversarial candidates are blocked.
4. Structured evidence is persisted and reviewed by an administrator. Reports and optional Telegram alerts contain metadata only. Seeded laboratory workloads measure misses, latency and throughput separately from operational records.

## 3. User Interface Design
React/TypeScript provides security overview, event trace, risk inspector, policy catalog, preflight gateway, adversarial laboratory, voice sandbox, monitoring and persistent archive. A charcoal/lime visual system emphasizes findings and evidence rather than decorative metrics. Authentication and permissions are enforced by FastAPI, not merely by the UI.

## 4. System Architecture & Technical Approach
FastAPI validates bounded event arrays. A single-pass state monitor maintains identity/consent flags and action-ID sets. Sequence violations terminate structural processing; revocations clear authorization. Versioned phrase policies and multilingual intent patterns use Unicode normalization, precompiled expressions and cached static vocabulary. For bounded event text, monitoring scales linearly in event count, with O(A) action-state memory. Risk is min(100, maximum severity weight + 5 per additional finding), with review-only score 35; it is not a breach probability. Independent calls run in bounded spawned-process batches. PostgreSQL/SQLite stores metadata in a transactional HMAC-SHA256 chain; review decisions append records. JWT and role checks protect the workspace. Docker's offline evaluator needs only the Python standard library.

## 5. Invariants, Concurrency & Edge Conditions
For well-formed, trusted synthetic histories, preflight denies execution unless identity, consent and action-specific authorization remain valid. Duplicate executions, wrong actions, revocations, invalid ordering and incomplete calls are flagged. Tests enumerate 9,331 short prefixes against an independent temporal oracle. Concurrent ledger writes serialize through a head lock; duplicate resolutions are rejected. Tests cover forged/expired tokens, unauthorized access, altered ledger entries, Unicode obfuscation and model failure. The gateway is stateless and does not consume real authorization; language detection and caller-supplied identity evidence are not formal guarantees. The ledger is tamper-evident, not rollback-proof.

## 6. Empirical Benchmarks & Performance Metrics
Recorded single runs used Python 3.13.5, Linux x86-64, five reported logical CPUs, two spawned workers, synthetic mixed calls and seed 2027. On the identical 100K challenge workload (599,563 events), Phase 8 to Phase 9 wall time fell from 18.003 to 6.971 seconds (5,555 to 14,345 calls/s; 2.58x). P50/P95/P99 after optimization: 0.069/0.201/0.360 ms. Zero structural misses across 32,151 cases. Challenge recall improved from 86.90% to 100% after tuning; this is regression evidence. Additional development-authored validation (10K calls, seed 9137) produced TP 4,892, TN 4,505, FP 0, FN 603; precision 100%, recall 89.03%, F1 94.19%. A million-call challenge run completed in 64.091 seconds, 15,603 calls/s, zero structural misses across 322,981 cases. JSON reports include configuration and environment. Throughput includes generation/aggregation; latency excludes queueing. HTTP, database, audio and LLM inference are excluded. Repeated templates do not establish real-world accuracy.

## 7. Trade-Off Analysis & Scalability Limits
Deterministic-first analysis prioritizes speed and traceability over semantic coverage. Metadata-only storage reduces exposure but limits replay. At 10x volume, exact percentile sorting requires O(N log N) time/O(N) memory; replace with mergeable sketches. PostgreSQL connection overhead and serialized ledger writes/full integrity scans require pooling, partitioned chains, external checkpoints and durable ingestion. Replace per-client snapshot polling with shared event fan-out. Queue advisory LLM work and notifications asynchronously. Real-call language validation, trusted identity evidence and end-to-end load measurement remain future work.

## 8. AI Assistance Audit Log (Mandatory)
ChatGPT (GPT-6.2) assisted architecture, code, tests and documentation; optional Qwen2.5:1.5b through Ollama provides runtime intent/review assistance. An AI-authored expanded detector flagged benign â€œLoan approval is not guaranteed.â€ The validation run showed 894 false positives. A narrowly scoped negation correction and malicious-trailing-clause regression test removed those false positives on the repeated development bank. Earlier CI used a moving Ubuntu image incompatible with pinned Python; pinning Ubuntu 24.04 corrected the configuration. See `docs/AI_ASSISTANCE_LOG.md` for reproductions and limitations.

