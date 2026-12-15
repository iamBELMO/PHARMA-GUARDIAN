# PHARMA GUARDIAN 2.0.0 · 15 December 2026

Agent Workspace shows the actual tool history, branch evidence and alternatives. Scenario lab can invalidate earlier approvals and launch a linked investigation. The impact panel simulates one hypothetical receipt. See README for assumptions, the test case and the optional model.

- Linux Python 3.12.16, Chromium 134, 57 tests passed in 49.50 seconds. See `evidence/v2_pytest.xml`. The separate clean install and restart run is in `evidence/clean_install.json`.
- `scripts/collect_judge_evidence.py` exercised live HTTP services and isolated SQLite databases. See `evidence/judge_acceptance.json`. A rejected action created no order. Automated review is a test only.
- The reference PG-001 Branch B 30-day run selected 160 transfer units. Assuming receipt after two days, projected shortage fell from 248 to 88 units and combined expiry loss from 239.57 to 79.57. The first shortage still occurred on day index 1. Neither site was guaranteed full coverage. The donor discrepancy test changed the proposal to a reorder and the old approval returned HTTP 409.
- Ollama 0.6.8 on CPU, qwen2.5:1.5b. Three live schema-constrained calls completed. Two returned an incorrect objective that the explicit parser overrode. See `evidence/language.json`. The model is optional and outputs need human inspection. No general language accuracy is claimed.
- These tests did not certify Pop!_OS hardware or an unrestricted language interface. A team-operated recording and successful competition submission are separate steps.

## Archived release 1.0.1

The following historical notes, recordings and original manifest refer to the previous version.

# PHARMA GUARDIAN 1.0.1 — submission edition

Prepared December 4, 2026. Team BELMO. Pharmacy & Medicine.

This edition combines the working MVP with the reviewer-verification fix. It is a source and local-run release, not a claim of completed competition submission.

- Reviewer unlock verifies the supplied credential against the running inventory service before reporting success. Wrong credentials remain locked with a visible error.
- `python -m guardian.auth_check` provides read-only diagnostics without printing credentials or modifying records.
- The source, README, exported API schemas, two-page summary and submission materials are aligned with this edition.
- `scripts/collect_judge_evidence.py` exercises changed horizons, a non-fixture SKU, no-risk planning, authorization, approval, idempotency, rejection and persistence through real services. Its decisions are automated test inputs.
- Includes exact synthetic benchmark results, source-level evidence mapping and a timed human-recording guide.
- Uses Arial/Liberation Sans as the interface font stack to avoid the observed headless Chromium/system-font rendering crash in the release environment. The final full suite passed 41 tests in 42.62 seconds.

No existing local database is included or migrated. Extract to a new directory for a clean judging installation; keep the earlier installation if it contains demonstration records you want to retain.

## Version provenance

The core API schemas retain service version 1.0.0; the reviewer verification response identifies auth fix 1.0.1. The release identifier refers to the assembled submission edition. No model training, real pharmacy integration or production identity system has been added.

## Submission boundaries

A human must record the final demonstration and grant the committee repository access. No repository has been published and no competition form has been submitted by this preparation process. Do not upload the historical automated test footage as if its approval clicks were human decisions.
