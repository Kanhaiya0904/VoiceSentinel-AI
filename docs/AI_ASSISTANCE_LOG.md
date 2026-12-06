# AI assistance log
- ChatGPT (GPT-6.2): generated initial project scaffold, audit monitor, tests and documentation. Candidate must review and verify each change.
- Flaw/diagnosis/fix entry: record a genuinely observed AI-generated defect during development, include failing test or reproduction, reasoning, fix and regression test. Do not invent a defect or claim an unobserved correction.

## Observed phase 1 defect
- Original AI-generated API labeled the input length `events_processed`. The monitor stops early on invalid event sequence, so this could imply processing of events never evaluated.
- Reproduction: `test_invalid_sequence_reports_submitted_not_processed` failed with KeyError for `events_submitted` before the change.
- Fix: rename API field and React binding to `events_submitted`; UI already describes it as events submitted. This avoids a misleading monitoring metric. Regression test verifies both the new field and absence of the misleading one. Candidate should independently rerun and explain this correction.

## Observed Phase 5 multiprocessing issue
- Initial AI-generated benchmark used the platform-default process context. The 114-test run passed but emitted two `DeprecationWarning` messages: this process is multi-threaded, use of fork() may lead to deadlocks in the child.
- Diagnosis: the process pool inherited the Linux fork default in Python 3.13 while the test process had threads; Windows uses spawn. This was a portability and potential deadlock risk, not an observed deadlock.
- Fix: explicitly use `multiprocessing.get_context('spawn')`, with top-level picklable batch function and guarded CLI entry point. Re-run the worker reproducibility test and complete suite: 114 passed, without those warnings. Candidate should repeat on Windows.

## Observed Phase 7 protective-advice false positives
- The initial AI-authored approved English and Hindi security replies combined credential warnings with a second sentence directing the customer to their bank. Running every catalog reply through the existing policy engine flagged both of these as CREDENTIAL_REQUEST despite their benign intent.
- Diagnosis: the existing multilingual intent/negation logic does not reliably handle these multi-clause protective statements. Rather than weaken the detector or bypass it for approved replies, use neutral privacy-preserving wording for these two catalog entries. The broader detector limitation remains.
- Validation: the approved-catalog regression test audits all twelve replies, across three languages. Candidate should repeat locally and review the wording.

### Phase 8 — Monitoring and notification trust boundaries
The assistant implemented bounded authenticated WebSocket snapshots, metadata-only exports and optional Telegram delivery. We deliberately avoided URL query tokens, raw transcript alerts, unbounded notification concurrency and unauthenticated metrics. Automated tests simulate transport success/failure; actual external Telegram delivery and browser proxy behavior remain local verification tasks.

## Observed Phase 9 negation false positives
The first expanded detector flagged the benign sentence `Loan approval is not guaranteed.` because independent guarantee and finance signals co-occurred. The 10,000-call development-authored validation bank produced 894 false-positive calls and 603 false-negative calls. The original run is retained as `benchmarks/results/phase9-validation-before-negation-fix.json`. A narrow full-utterance negated-guarantee pattern removed the false positives on the repeated synthetic bank. The regression test also checks that a subsequent malicious guarantee is still flagged. Re-running the same bank produced 0 false positives and 603 false negatives. This is development-set validation, not independent evidence of generalization. No changes were made to structural authorization invariants.

## Phase 10 release review
- Reopened the original assignment and mapped the eight report sections to actual source and stored benchmark evidence. The offline evaluator uses standard-library code only; added a separate API image target so reviewer sample evaluation need not install web dependencies. CI preserves the Ubuntu 24.04/Python 3.13.5 correction and now tests frontend and container execution as separate jobs.
- No claim of a clean Docker build or browser production build is made from this environment. Candidate must verify these locally before freeze.
