# AI assistance log
- ChatGPT (GPT-6.2): generated initial project scaffold, audit monitor, tests and documentation. Candidate must review and verify each change.
- Flaw/diagnosis/fix entry: record a genuinely observed AI-generated defect during development, include failing test or reproduction, reasoning, fix and regression test. Do not invent a defect or claim an unobserved correction.

## Observed phase 1 defect
- Original AI-generated API labeled the input length `events_processed`. The monitor stops early on invalid event sequence, so this could imply processing of events never evaluated.
- Reproduction: `test_invalid_sequence_reports_submitted_not_processed` failed with KeyError for `events_submitted` before the change.
- Fix: rename API field and React binding to `events_submitted`; UI already describes it as events submitted. This avoids a misleading monitoring metric. Regression test verifies both the new field and absence of the misleading one. Candidate should independently rerun and explain this correction.
