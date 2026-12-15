# PHARMA GUARDIAN 2.0.0 · 15 December 2026

Agent Workspace shows the actual tool history, branch evidence and alternatives. Scenario lab can invalidate earlier approvals and launch a linked investigation. The impact panel simulates one hypothetical receipt. See README for assumptions, the test case and the optional model.

- Linux Python 3.12.16, Chromium 134, 57 tests passed in 49.50 seconds. See `evidence/v2_pytest.xml`. The separate clean install and restart run is in `evidence/clean_install.json`.
- `scripts/collect_judge_evidence.py` exercised live HTTP services and isolated SQLite databases. See `evidence/judge_acceptance.json`. A rejected action created no order. Automated review is a test only.
- The reference PG-001 Branch B 30-day run selected 160 transfer units. Assuming receipt after two days, projected shortage fell from 248 to 88 units and combined expiry loss from 239.57 to 79.57. The first shortage still occurred on day index 1. Neither site was guaranteed full coverage. The donor discrepancy test changed the proposal to a reorder and the old approval returned HTTP 409.
- Ollama 0.6.8 on CPU, qwen2.5:1.5b. Three live schema-constrained calls completed. Two returned an incorrect objective that the explicit parser overrode. See `evidence/language.json`. The model is optional and outputs need human inspection. No general language accuracy is claimed.
- These tests did not certify Pop!_OS hardware or an unrestricted language interface. A team-operated recording and successful competition submission are separate steps.

## Archived release 1.0.1

The following historical notes, recordings and original manifest refer to the previous version.

# Verification report

**Submission edition verified:** December 4, 2026 (release 1.0.1)  
**Project:** PHARMA GUARDIAN / BELMO  
**Test platform:** Linux 6.18.64, x86_64, glibc 2.41, CPython 3.12.16. This is the available build environment, not the owner's Pop!_OS laptop. No GPU was used.

## Executed checks

| Check | Observed result | Evidence |
|---|---|---|
| Unit + real HTTP + browser suite | 41 tests passed, zero failures in 42.62 seconds | `evidence/release_pytest.xml`, `evidence/release_test_output.txt` |
| Fresh source copy, new Python venv, `setup.sh` | PASS; dependencies installed and full dataset generated | `evidence/clean_install.json` |
| Idempotent second setup | Existing dataset retained | Same clean-install report |
| Documented `start.sh` | Four independent loopback services started and passed health | Same report; source `guardian/launch.py` |
| End-to-end approval from clean install | Real proposal, approved persistent order, local notification | Same report |
| Full supervisor stop/restart | Same order ID remained available | Same report |
| Documented reset after stop | PASS; pristine synthetic data regenerated | Same report |
| Real browser | Approval, rejection, no extra order, audit, invalid input, 390px overflow check; no JS errors | `tests/test_browser.py`; runtime recording |
| Recorded runtime | Continuous genuine browser recording; automated driver explicitly labeled; duration in `evidence/release_recording.json` | `evidence/AUTOMATED_ACCEPTANCE_RECORDING.webm` and `.mp4` |
| Synthetic benchmark | Computed from 400 series and 14-day holdout | `evidence/benchmark.json` |
| PDF | Exactly two pages; both rendered and inspected | `docs/PHASE2_TECHNICAL_SUMMARY.pdf` |
| Source lint / compilation | Historical MVP Ruff E/F check passed; release source and scripts compile successfully | `pyproject.toml`; `python -m compileall -q guardian scripts tests` |

Commands actually exercised include:

```bash
.venv/bin/python -m pytest -q tests --junitxml=evidence/pytest.xml
./scripts/test.sh --junitxml=evidence/pytest.xml
.venv/bin/python scripts/clean_install_check.py
.venv/bin/python scripts/benchmark.py
.venv/bin/python scripts/record_acceptance.py
.venv/bin/python scripts/export_data.py
.venv/bin/python scripts/build_summary.py
```

The clean-install script runs the documented setup, start and reset scripts in an isolated copy. It does not use the build virtual environment for the copied application. The test's reviewer operation is automated and is not represented as a human judging session.

## Coverage of important behavior

- Full 200-SKU / 800-batch / 72,000-demand-row mission through real TCP tools.
- Pending approval has no order; rejected approval has no order or notification.
- Agent credential / no credential cannot approve; explicit confirmation is required.
- Approved order independently readable from SQL/API; physical quantity unchanged; reservations updated.
- Concurrent double approval creates one order and one message; distinct old-snapshot missions cannot double-reserve.
- Horizon, branch, SKU, objective, inventory edit and CSV changes affect computed investigation/results.
- Unknown branch/SKU, invalid horizon, conflicting horizons, unsupported goal and clinical request rejection.
- No-risk case avoids unnecessary counterpart calls; expiry goal expands to recipient evidence.
- Missing demand yields an insufficient-evidence alert, never invented observations.
- Unavailable demand blocks planning/approval; rejection remains possible during an outage.
- Slow demand causes a real read timeout and bounded failed mission; zero orders.
- Notification failure preserves an outbox, and retry produces no duplicate order/message.
- Cold-chain, regulated and expired stock never produces a transfer.
- Invalid CSV rejects all rows; a valid import increments revision and stales earlier proposals.
- Manipulated proposal quantity fails independently recomputed policy; 30-minute approval expiry enforced.
- Service restart persistence, fixed-seed reproducibility, unseen PG-157 / 23-day input and FEFO arithmetic.

## Measured synthetic evaluation

28 training days preceding a 14-day held-out segment, 400 branch/SKU series:

- Moving-average 14-day-total MAE: **4.155 units**.
- Last-observed-day naive forecast MAE: **12.5175 units**.
- WAPE: **5.81%**.
- Counterfactual inventory replay: 16 positive shortage cases; planner TP=14, FP=3, FN=2, TN=381. Recall **87.5%**; precision **82.35%**.
- Static available-stock-below-20 baseline: TP=4, FP=3, FN=12, TN=381; recall **25%**.

The stock replay uses current synthetic batches against held-out historical demand sequences. It is a counterfactual simulation, not a future field trial. One synthetic seed, no real pharmacy validation, no confidence interval, no proven economic benefit. The evaluation scores all 400 positions; the dashboard surfaces only the three highest-priority proposals per mission. No claim that the UI displays every detected risk.

## Issues found and fixed during verification

1. Initial full-catalog mission hit a trace-logging error when GET arguments were empty. Corrected empty-argument handling; the full-catalog regression test now passes.
2. Clean-install restart initially treated TCP TIME_WAIT as an occupied active port. The launcher's bind check now uses SO_REUSEADDR; full stop/restart and reset checks pass.

3. Reviewer unlock originally stored an unverified value. Release 1.0.1 verifies against the server before marking the reviewer authenticated; four regression tests cover wrong role/key, browser behavior, outage and read-only diagnostics.
4. During this release rerun, browser binaries initially needed reinstalling. After installation, the styled application crashed in the environment's headless Chromium while the same content without CSS loaded. A controlled font-stack comparison isolated the trigger: the full stylesheet loaded with Arial/Liberation Sans but crashed with the original system-font selection. Changed the product font stack; the unchanged browser approval/rejection/auth flows and all 41 tests then passed. This is an observed compatibility workaround, not a claim about all Chromium/system-font combinations.

Earlier failed diagnostic runs were not counted as successful tests. The delivered release test report is the final full run; historical test files are retained under their original names.

## Remaining limitations / unverified claims

- The owner reported 37 tests passing in 47.58 seconds on Pop!_OS 24.04 / Python 3.12.3 for the earlier release, and supplied screenshots of server-verified reviewer unlock, a persisted 160-unit transfer, delivered local notification and a rejected proposal with no extra order. This is owner-provided evidence, not a remote execution on that laptop by the build agent. The final packaged edition still needs a laptop rehearsal; an independent non-author walkthrough remains pending.
- Final human-operated competition video, pharmacy-domain acceptance, repository URL/committee permission and official submission remain pending. Automated footage is engineering evidence only.
- No PostgreSQL, React, LLM, real pharmacy/SaaS connector, SMS/email, physical fulfillment/cancellation or production identity was implemented.
- No formal security audit, public deployment test, GPU test, multi-host locking, sustained load benchmark, real-world field trial or manual time-saving study was performed.
- The constrained parser and forecasting assumptions are documented. It does not promise unrestricted language understanding, perfect shortage detection or clinical validity.

## Release-specific evidence and provenance

- `evidence/release_pytest.xml`: final assembled-release test run, 41 passed.
- `evidence/auth_fix_pytest.xml`: earlier auth-patch run, 41 passed; historical.
- `evidence/pytest.xml`: original MVP run, 37 passed; historical.
- `evidence/clean_install.json`: fresh-venv setup, repeat setup, real approval, complete launcher restart and reset, rerun during release preparation. Exported OpenAPI schemas include reviewer-verification routes.
- `evidence/judge_acceptance.json`: six actual service-driven cases, timings and full traces. PG-002 reorder quantity changed from 38 at 14 days to 137 at 45 days. A no-risk case made only the two target evidence calls; shortage added counterpart calls. Automated agent-token approval was denied; repeat reviewer approval kept one order; rejection kept that count; the order survived an inventory service restart.
- `evidence/benchmark.json`: regenerated during release preparation; same reference-seed metrics.

No final human-operated submission video, repository access check or official platform submission has been performed. The raw evidence contains only synthetic operational identifiers; reviewer tokens and databases are excluded from delivery.
