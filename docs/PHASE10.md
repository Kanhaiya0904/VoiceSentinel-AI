# Phase 10 — Release checklist

The final packaging adds a standard-library evaluator (`python -m src.evaluate`), Docker targets, backend/frontend/container CI jobs, and the required technical report. The Phase 9 UI and API version are deliberately retained to avoid unnecessary regressions.

## Before the cutoff
1. Verify identity fields in SUBMISSION.md. Do not commit real data or secrets. Review `git diff --stat` and staged paths.
2. Install all three lockfiles, run `python -m pip check`, `python -m pytest -v`, `python -m src.evaluate`. In frontend, run `npm ci` and `npm run build` using the committed lockfile.
3. With Docker running, run `docker compose config` and time `docker compose run --rm --build evaluator`. Verify exit code 0, `passed: true`, and total time under 180 seconds. Base image pulls are network-dependent; report actual time rather than claiming a clean-build result if only cached execution was measured.
4. Verify the protected workspace and voice/monitoring features locally. Keep optional integration failures explicitly documented. Ensure GitHub Actions passes on the release commit.
5. Freeze code and report before Sunday 5 PM IST. A Git commit cannot contain its own SHA literally because changing the report changes the commit hash. Ask the coordinator to accept a source-code commit SHA inside SUBMISSION.md and the final documentation commit SHA externally. The final docs-only commit must not change implementation. If coordinator specifies another convention, follow it.

## Two-commit convention (if accepted)
- Commit all tested release files with the report draft. `git rev-parse HEAD` provides the code snapshot SHA.
- Replace `REPLACE_WITH_CODE_SHA` in SUBMISSION.md with that exact SHA; add a docs-only commit. Its full SHA is the final submission target, provided separately to the coordinator. Verify only SUBMISSION.md differs between commits.
- Push before cutoff, verify public/reviewer access and CI. Submit full name, roll number, exact Problem 4 title, repository URL and final full SHA. Do not push again after cutoff.

## Verification status
The offline evaluator was run under Python 3.13.5 with `python -S` (no site packages). Docker Engine is unavailable in the development environment, and the local user's frontend lockfile is not included in the incremental archives. Docker clean-build timing, CI and full npm production compilation must be verified locally. Dependency versions are pinned; Docker tags and GitHub Action major tags are not immutable digests.

Reconstructed Phase 1–9 source plus release changes: **168 tests passed in 24.01 seconds** under Python 3.13.5. Standard-library-only evaluation completed in 0.265 seconds (excludes Docker build/pull), with 3,000 generated calls, two reference calls, zero structural misses and 59 missed language violations in the 1,000-call validation bank (seed 2027). See `benchmarks/results/phase10-offline-sample.json`. The development environment has an unrelated MoviePy/Pillow conflict; run `pip check` in the isolated project venv.
