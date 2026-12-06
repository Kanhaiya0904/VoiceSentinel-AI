# Phase 9 — Performance and quantitative evaluation

## Implementation
- ASCII fast path uses a precompiled separator regex; non-ASCII still uses NFKC, casefold, category filtering and whitespace normalization. Randomized equivalence testing checks ASCII normalization, canonical masking preparation and script hints. Static phrase needles are normalized once in a bounded cache, not keyed by customer content.
- Expanded indirect credential, coercion, financial guarantee and policy override signals. A full-utterance negated-guarantee exception does not suppress a malicious trailing clause. Policy version 3.1; state machine and gateway remain unchanged.
- New `validation` phrase bank includes distinct synthetic paraphrases and benign controls. It is authored during development, not a blind or real-world holdout. The original baseline/challenge workload definitions are unchanged.

## Reproduce (repository root)
```powershell
python -m pip check
python -m pytest -v
python -m src.cli
python -m src.lab.benchmark --calls 100000 --seed 2027 --workers 2 --output benchmarks/results/local-phase9-100k.json
python -m src.lab.benchmark --calls 10000 --seed 9137 --split validation --workers 2 --output benchmarks/results/local-phase9-validation.json
python -m src.lab.benchmark --calls 1000000 --seed 2027 --workers 2 --output benchmarks/results/local-phase9-1m.json
```
The React lab supports the additional validation bank with a 5,000-call cap. Use seed 9137 and 1,000 calls for an interactive run. Reports are JSON and do not persist synthetic data in PostgreSQL. All timings include synthetic generation, scheduling and aggregation for wall throughput; per-call latency covers deterministic analysis only. HTTP, database, audio, Ollama and Telegram are excluded.

## Actual measurements
Reports in `benchmarks/results/phase9-*.json` include Python, OS, CPU architecture and logical CPU count. Comparison: same synthetic challenge bank, 100,000 calls, seed 2027, two spawned workers, Linux x86-64, Python 3.13.5, five logical CPUs reported by OS. Single runs, not statistical estimates. Baseline from reconstructed Phase 8 source before changes; after from Phase 9. Baseline 18.003 s (5,554.6 calls/s); after 6.971 s (~14,345 calls/s). P95 0.628 → 0.201 ms. Zero structural misses in 32,151 structural cases in both runs. Challenge recall 86.90% → 100%, but challenge misses informed rule changes. Validation: 4,892 TP, 4,505 TN, 603 FN, 0 FP after correction. Before the negation correction: 894 FP. Repeated templates amplify specific phrase errors; call-level metrics are not independent samples or production generalization estimates.

The 1,000,000-call challenge run (seed 2027, two workers) completed in 64.091 s at 15,602.7 calls/s with 5,990,685 submitted events, P50/P95/P99 of 0.073/0.218/0.387 ms and zero structural misses across 322,981 structural cases. This repeats the challenge template bank; increasing repetitions does not increase linguistic diversity. Full report: `benchmarks/results/phase9-stress-1m.json`.

## Limits and scale-out design
- 100,000 calls/day averages ~1.16 calls/s; 1,000,000 averages ~11.57 calls/s. At a 10× burst multiplier and 20 events/call, the latter requires ~2,315 events/s. The deterministic benchmark is faster than these averages, but this alone does not certify the complete deployment.
- Independent calls are CPU-parallel; bounded batches cap queued work, but exact latency collection/sort uses O(N) memory and O(N log N) sort time. At larger scales use a fixed histogram or mergeable quantile sketch (approximate percentiles), stream input/output, and partition by call ID. Keep ordering within each call.
- The persistent ledger uses a serialized head-row lock, per-operation PostgreSQL connection, and full integrity verification under a write lock. These are concrete architectural bottlenecks, not measured PostgreSQL limits. At 10× traffic use connection pooling, partitioned ledgers with independently anchored heads, checkpointed verification, durable ingestion and idempotency keys. Cross-partition integrity and ordering need explicit design and tests. No changes to current transactional semantics are made here.
- Each WebSocket checks a bounded snapshot every two seconds, up to 16 connections per process. Replace repeated queries with a durable event/outbox stream and shared fan-out cache before horizontal scaling. Metrics are per-process and reset on restart. Telegram is best effort.
- Ollama inference uses one advisory slot, so full semantic review of all calls is not demonstrated; triage deterministic first and queue uncertain cases, with explicit review on failure. Speech recognition uses browser services; benchmark excludes transcription errors and real call audio.
- Text rules miss indirect paraphrases, context, code-switching and long-range negation; use independently labeled consented/deidentified data, per-policy precision/recall, stratified sampling and a held-out evaluation. Maintain the separate deterministic authority boundary. A PASS means no detected violation, not verified safety in every possible scenario.
- The 100K and 1M workloads are synthetic, not real calls. Deployment validation must measure end-to-end sustained traffic and persistent ledger performance. The clean Docker build and final submission remain Phase 10 gates.
