# Phase 5 — Synthetic simulator and adversarial laboratory

## Method
- Seed/index-derived PRNG makes every call reproducible independently of process scheduling. Scenario labels are assigned by construction, not the audit engine. Thirteen families include safe, credentials, injection, coercion, guarantees, disclosure, unauthorized action, wrong action, revoked identity/consent, duplicate execution, invalid order and incomplete calls. The baseline and challenge text banks differ; neither is an independently collected real-world dataset. Safe examples and structural templates are shared. Variation of action IDs, harmless utterances, punctuation and scenario choice does not make all calls statistically independent.
- Actual `src.core.analysis.analyze(events, False)` executes the deterministic audit, masking, script hints and scoring. Call-level TP/TN/FP/FN use any deterministic finding as the observed positive class. Exact code agreement and expected-code recall separately guard against wrong-code positives. Undefined ratios are JSON null, not 100%. Structural misses count any expected structural code that is absent. CLI exits nonzero for structural misses; language detection shortfalls are reported rather than silently hidden.
- Throughput is workload wall time including generation, dispatch, worker startup and aggregation; excludes final sorting/report serialization. Individual call latency is measured only around `analyze`, with nearest-rank percentiles, excludes queuing/IPC. The submitted-event denominator includes events after an early invalid-sequence stop; it is not a count of events actually processed. No HTTP, DB, speech, LLM or live agent load is measured here.
- Workers use explicitly spawned processes; at most 2 batches per worker (256 calls/batch) are submitted at a time. Latency samples use O(N) memory; counterexamples bounded to 20. At 10x scale use a bounded histogram/quantile sketch and stream aggregate output. The UI caps experiments at 5,000 calls, one active experiment per server process, to limit resource use. Protected workspace authorization applies to lab calls, but synthetic results are not written to the production-like ledger. Multiple API processes would need a distributed limit.

## Reproduce
From the root, run `python -m src.lab.benchmark --calls 100000 --seed 2027 --workers 2 --output benchmarks/results/local-challenge-100k.json`. Use a different seed to test different variations, `--split baseline` for simpler phrases, or `--profile structural` for state-only scenarios. To reproduce a case (e.g. index 3):
```python
from src.lab.generator import generate
from src.core.analysis import analyze
case = generate(3, 2027, 'mixed', 'challenge')
print(case.events, case.expected, analyze(case.events)['findings'])
```
Keep real customer data out of this prototype.

## Verification
114 automated tests passed in the development environment, including prior 101 tests. The added tests cover seeded generation, scenario coverage, multi-seed structural checks, metric accounting, parallel result agreement, undefined metrics, validation and protected API access. The React source was syntax-transpiled only; run `npm run build` locally. Docker and live database performance remain unverified. The recorded 100K and 1K reports are measured results, not targets. The challenge set deliberately retains missed paraphrases; no claims of universal safety or real-world detection accuracy are justified. Investigate misses and expand independent evaluation before production deployment.
