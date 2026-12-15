# PHARMA GUARDIAN

**BELMO · RoboCraft 2.0.0 Phase 2 · Pharmacy & Medicine**

**Release 2.0.0 — submission edition, December 15, 2026.** See `SUBMIT_AR.md` for the owner handoff and `docs/JUDGE_EVIDENCE.md` for the requirement-to-evidence map.

A working, local, goal-driven pharmacy inventory prototype. It investigates synthetic stock and demand through independent HTTP services, compares administrative transfers/reorders/alerts, pauses for an explicit pharmacist decision, and persists approved orders and test notifications.

**Submission deadline: December 15, 2026, 23:59 Asia/Amman.** A repository URL does not constitute official competition submission.

## Run from this repository

```bash
git clone --branch agent-v2 https://github.com/iamBELMO/PHARMA-GUARDIAN.git
cd PHARMA-GUARDIAN
chmod +x scripts/*.sh
./scripts/setup.sh
./scripts/start.sh
```

Open http://127.0.0.1:8000. In a second terminal inside the cloned directory, use `./.venv/bin/python -m guardian.reviewer_key` to retrieve the local key privately. Python 3.12 and venv are required; see the prerequisites below.

For the original portable package, use the instructions below. The repository and ZIP have different enclosing folder names; commands after setup must run inside the source directory you actually use.

## Quick start on Pop!_OS 24.04

Python 3.12, `venv`, `pip`, and four free loopback ports (8000–8003) are required. No Node, GPU, CUDA, Docker, cloud account, or paid API key is required. Initial package installation needs internet; operation after installation is local/offline.

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip unzip
cd ~/Downloads
mkdir -p ~/Projects/guardian-v2
unzip -n PHARMA_GUARDIAN_BELMO_PHASE2_2.0.0.zip -d ~/Projects/guardian-v2
cd ~/Projects/guardian-v2/pharma-guardian
chmod +x scripts/*.sh
./scripts/setup.sh
code .
./scripts/start.sh
```

Open **http://127.0.0.1:8000**. Keep the terminal running; Ctrl+C stops all four services. `setup.sh` is safe to rerun: an existing dataset is preserved. `seed_demo.sh` is also idempotent. The launcher refuses to reuse occupied ports or a running data directory.

In a second terminal, retrieve the generated local reviewer credential:

```bash
cd ~/Projects/guardian-v2/pharma-guardian
./.venv/bin/python -m guardian.reviewer_key
```

Click **Unlock reviewer** in the application, paste this key into the password field, and click Unlock. Unlock verifies the key against the running server before reporting success. For a mismatch, run `./.venv/bin/python -m guardian.auth_check`. The credential stays in browser page memory; reload to lock. The fictional identity is `demo-pharmacist`. No credential is shipped in the package. **Do not show the key in a recording or commit `runtime/`.** The orchestrator subprocess receives only an agent credential, not the reviewer credential.

## Show the agent in 90 seconds

On fresh data, enter **Prevent stockouts in Branch B PG-001 over 30 days.** Click **Investigate & prepare review**. Inspect Agent Workspace. The planner adds Branch A calls after observing a shortage. Expand HTTP requests for the exact requests. Compare branches, alternatives and projected impact under the transfer card.

Unlock privately. Before approval, use **Stress test → Inventory discrepancy → Branch A → PG-001 → Apply & replan**. The stock service now reports zero free donor units. Compare the earlier transfer with the new reorder. The old approval is invalid. Use **Scenario lab → Restore baseline**. Inspect the fresh proposal, then approve explicitly. Check Orders & inbox and Audit trail. Only the current mission in this browser is automatically replanned after a lab change. External edits are checked at approval. Replan manually after an external change.

**Stress modes** include a 1–500% rise in forecast demand for one SKU and branch, supplier unavailability, a three-day expiry cap, no free inventory and a deliberate HTTP 503 on inventory snapshots. Randomize inputs previews a random non-outage case and retains a selected SKU. Click Apply to activate it. One reviewer-controlled overlay persists across restarts. Restore baseline clears it without undoing CSV edits, reservations or orders. The health indicator checks running processes, so an injected read failure may still show three live processes.

**Impact** compares one proposal with no receipt. The daily simulator adds transfer batches on day two with their original expiry dates. Procurement arrives after the SKU lead time and is assumed usable for the remaining horizon. The planner never treats other drafts as received. Shortage and days to first shortage apply to the destination. Expiry and branch risk cover the assessed branches. Branch demand bars use rounded expectations. Purchase spend uses the editable illustrative JOD price and excludes transport. No field savings are claimed.

[View a real Agent Workspace run](evidence/agent_workspace.jpg)

## Optional language assistance

The core workflow is fully functional without a language model. With Ollama installed and running locally, run `ollama pull qwen2.5:1.5b` once, then `./.venv/bin/python scripts/check_language.py`. **Suggest filters · Ollama** sends only the typed synthetic goal to the loopback chat API. Check the suggested fields before starting an investigation. The model has no access to approval or order tools. Its schema limits output to intent, SKU, branch and horizon. Explicit supported objectives take priority. Conflicts may require clarification. A failed connection, timeout or invalid response falls back to the bounded parser for supported goals. Use Scenario lab for explicit demand shocks. Do not enter personal information.

## Canonical complete case

1. Click **Stock imbalance / PG-001**, or enter:
   > Protect both branches from stockouts and expiry risks for PG-001 over the next 30 days.
2. Click **Investigate & prepare review**. Observe real inventory and demand HTTP calls in the timeline. Orders are still empty.
3. Inspect the transfer candidate, its quantity, donor/recipient forecasts, batch allocation and alternatives. The seed deliberately contains an A/B imbalance; the planner computes the outcome from queried data.
4. Unlock the reviewer. Click **Approve administrative order** on the transfer card, enter a reason, check the explicit confirmation box, and confirm.
5. Open **Orders & inbox**. Verify the stable order ID, `approved_administrative` state and local notification receipt. Inventory physical quantities remain unchanged; transfer reservations increase.
6. Start the **14-day shortage / PG-002** example and reject its proposal. The order count must not increase. Open **Audit trail** to see `human_rejected`.

Approval of one stock-changing administrative action increments the global inventory revision. Other pending proposals from the old snapshot deliberately become stale: **rerun the mission before approving another action**. A decision is final; a rejected proposal cannot later be approved. Repeated identical approval returns the same order ID.

The notification is a real, persistent **local test inbox**, not email, SMS, or a commercial supplier integration. Transfers and reorders are administrative drafts. This prototype does not implement physical fulfillment or order cancellation; reset the synthetic demonstration when a fresh scenario is needed.

## New inputs and scenario changes

Supported goals use inventory vocabulary: stockout/shortage/protect, expiry/waste/short-dated, balance/transfer/surplus. The constrained parser extracts `Branch A`/`Branch B`, `PG-001`–`PG-200`, and a 1–90 day horizon. It is not an unrestricted natural-language model. Unknown branches/SKUs, conflicting horizons, clinical requests and unsupported goals receive an explicit validation error. Form overrides take precedence over parsed fields.

Try:

- `Assess stockout exposure for Branch B PG-002 over the next 14 days.`
- `Identify short-dated expiry surplus in Branch A PG-001 over 30 days.`
- `Balance Branch B for PG-157 over the next 23 days.`
- `Inspect expiry waste in Branch A PG-003 over 45 days.`
- `Protect Branch C over 30 days.` (must reject)

In **Scenario lab**, a reviewer can change a synthetic batch quantity/expiry or import synthetic CSV. The selected mission reruns after a successful edit. Traces, quantities and safe candidates change. Imports require the exact header `sku,branch,day,units`, valid existing SKU/branch, nonnegative integer units ≤10,000, and a date within the seeded 180-day history. Limit: 10,000 rows and 2 MB per request. Duplicate rows or an invalid row reject the entire import. Existing dates are upserted; absent days are not converted to zero demand. `runtime/demand_sample.csv` is a small valid import fixture.

## Data and reset

The default seed is **20261202**: 2 branches, 200 synthetic SKUs, 800 batches, 72,000 daily demand rows (180 × 200 × 2). Products have fictional labels, not real treatment specifications. Default first-run anchor is the current local date; that **simulation date stays fixed** until reset and is shown in the UI. The exported `data/synthetic/` sample uses 2026-12-02, matching the verified evidence.

Stop the app with Ctrl+C, then:

```bash
./scripts/reset_demo.sh --confirm --as-of 2026-12-02
./scripts/start.sh
```

Reset replaces synthetic databases, missions, orders and inbox contents. It retains local credentials. Do not reset while services are running. Runtime data are local to `runtime/`; to use another directory, export `PG_DATA_DIR` consistently before all commands. A single machine/local filesystem is required for SQLite and the evidence lock.

## Architecture and source map

| Process | Default port | Responsibility | Source |
|---|---:|---|---|
| Dashboard / orchestrator | 8000 | UI, goal parser, adaptive investigation, trace | `guardian/api.py`, `agent.py`, `policy.py`, `frontend/` |
| Inventory API | 8001 | SQL stock, proposals, authorization, atomic orders/reservations, outbox | `guardian/inventory.py` |
| Demand / CSV API | 8002 | Live demand, completeness checks, forecasting, transactional import | `guardian/demand.py` |
| Notification API | 8003 | Durable local test inbox, idempotent delivery | `guardian/notifications.py` |

All services are separate operating-system processes, callable independently over HTTP, each with OpenAPI at `/docs`. They are **team-built local external tools relative to the orchestrator**, not third-party internet APIs. They read/write real SQLite databases. No fake static tool responses or paid LLM calls are used.

The planner parses the objective, inspects target stock, obtains demand, and expands to the counterpart branch only when observations warrant it. Missing history changes the plan to an evidence-gap alert. It ranks feasible candidates and shows up to three; no-risk goals create no proposal. It has no approval tool or reviewer credential.

Safety is recomputed in the inventory service before approval. Complete recent demand, global inventory/demand revisions and a 30-minute proposal validity window are checked. Transfer policy excludes expired, cold-chain and regulated items, applies FEFO, requires two transit days plus at least seven remaining shelf-life days, caps quantity by donor surplus and recipient consumption capacity, and prevents increased donor projected shortfall. An alert approval records an acknowledgement, not an order.

`BEGIN IMMEDIATE` serializes inventory commits. A local cross-service advisory lock prevents CSV changes during approval revalidation/commit. Transfer reservations, order, audit and notification outbox are one transaction. Notifications are delivered after commit; failed delivery remains pending and can be retried from the UI. No physical inventory deduction occurs on approval. The UI exposes outstanding administrative inbound quantity separately; it is not claimed as arrived stock.

### Changes from Phase 1's proposed implementation stack

The accepted **problem and scope are preserved**. This implementation uses SQLite instead of PostgreSQL, plain browser JavaScript instead of React, and an explicit moving average instead of scikit-learn. These reduce setup dependencies. **PostgreSQL, React and production multi-user identity are not implemented.** The source guide permits an engine rather than requiring an LLM. See `docs/ARCHITECTURE.md` and the two-page technical summary for limits.

## Test and reproduce evidence

Tests use their own temporary databases and real subprocess/TCP services. They do not change your demo data.

```bash
./.venv/bin/python -m pip install -r requirements-dev.txt
./.venv/bin/python -m playwright install chromium
./scripts/test.sh
./.venv/bin/python scripts/benchmark.py
```

If Chromium reports missing shared libraries on a fresh Pop!_OS install, run `./.venv/bin/python -m playwright install --with-deps chromium` (the OS dependency step may request sudo). For backend-only checks after installing development dependencies: `./.venv/bin/python -m pytest -q tests/test_system.py`.

`evidence/v2_pytest.xml` (57 tests passed), `benchmark.json`, `recorded_run.json` and `docs/VERIFICATION_REPORT.md` contain measured outputs. Historical recordings, screenshots and recorded_run.json describe v1. See evidence/judge_acceptance.json and evidence/language.json for v2. `scripts/record_acceptance.py` records actual browser operation with an explicit automated-test label. **It simulates reviewer clicks and is NOT a substitute for the human-operated competition submission video.** Follow `docs/DEMO_SCRIPT.md` to make that final recording.

## Inspect APIs independently

```bash
curl -s http://127.0.0.1:8000/api/health | python3 -m json.tool
curl -s 'http://127.0.0.1:8001/snapshot?sku=PG-001' | python3 -m json.tool
curl -s 'http://127.0.0.1:8002/forecast?branch=B&skus=PG-001&horizon=30' | python3 -m json.tool
curl -s http://127.0.0.1:8001/orders | python3 -m json.tool
curl -s http://127.0.0.1:8003/messages | python3 -m json.tool
curl -s http://127.0.0.1:8000/api/missions -H 'Content-Type: application/json' \
  -d '{"goal":"Protect both branches from stockouts for PG-001 over 30 days."}'
```

This returns a mission ID. Inspect `/api/missions/<returned-id>`. API JSON and service logs (`runtime/*.log`) provide independent proof of requests and effects. The dashboard uses exactly these endpoints. Authentication is enforced at the inventory service, not just in the UI.

## Troubleshooting

- **Port in use:** stop the other program or `export PG_BASE_PORT=8100` before starting; all four ports shift together, and the UI becomes `http://127.0.0.1:8100`.
- **403 on review:** retrieve the credential for the same `PG_DATA_DIR`, then unlock again. The agent key cannot approve.
- **409 on review:** stock/demand changed, proposal expired, or a decision was already made. Refresh; rerun a new mission. Never bypass the guard.
- **503 / blocked mission:** inspect health and `runtime/*.log`. Stop/restart the launcher, then rerun. Reads retry once; no invented fallback evidence is used.
- **Notification pending:** restore the notification service, then use Retry pending delivery. The committed order is preserved.
- **No new order after acknowledging an alert:** expected; only transfer/reorder proposals create orders.
- **Empty candidates:** a supported goal may have no actionable risk. Try a longer horizon or a different SKU; do not expect a forced positive result.
- **Service restart:** interrupted missions are marked interrupted; committed orders survive. Any already-created pending proposals remain visible in the mission.

## Submission materials

See `docs/SUBMISSION_CHECKLIST.md`. The package includes source, instructions, the two-page PDF, data declaration, measured test evidence, a historical v1 automated UI recording, and a timed human-demo script. **Before submitting:** rehearse the canonical case (the owner demonstrated approval, rejection and inbox delivery on Pop!_OS), review pharmacy assumptions, record the human-operated video, verify committee access to the published repository, and submit before the deadline. Repository publication and competition submission are separate steps.

This is a trusted-local, synthetic competition MVP. Do not expose its HTTP ports publicly. It does not provide production authentication, real pharmacy integration, treatment advice, purchasing, dispensing, fulfillment, or proven clinical/economic benefit. See `docs/SAFETY_AND_LIMITATIONS.md`.

## Additional reproducible judging evidence

With development dependencies installed, run `./.venv/bin/python scripts/collect_judge_evidence.py`. It creates isolated temporary databases, makes real HTTP calls and exports `evidence/judge_acceptance.json`. It does not touch your running demo data. Automated review is clearly labeled. See `docs/SUBMISSION_TEXT.md` for platform copy and `VIDEO_SCRIPT_AR.md` for the human recording.
