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
