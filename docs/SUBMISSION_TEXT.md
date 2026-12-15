# Submission text — ready to copy into corresponding fields

Use the sections that match the actual platform form. This is not a new Phase 1 proposal. Do not invent registration codes or member details; use the team's existing official registration. Add only tested links in the form's link fields.

## Team / track / project

Team: BELMO
Track: Pharmacy & Medicine
Project: PHARMA GUARDIAN
Release: 2.0.0 — local working MVP

## Short project description

PHARMA GUARDIAN turns an inventory protection goal into an evidence-based, pharmacist-controlled administrative workflow. Across two simulated pharmacy branches and 200 synthetic medicine SKUs, it queries independent inventory and demand HTTP services, evaluates shortage and expiry risks, compares feasible transfers and reorders, and pauses for explicit approval. Authorized decisions create persistent administrative orders, batch reservations, audit records and local notification receipts. Rejection creates no order. Physical stock is not moved by this prototype.

## Problem and beneficiaries

Pharmacists and pharmacy managers need to assess stock, demand, expiry and branch imbalance together before preparing replenishment or transfer decisions. Fragmented review can delay corrective action. Published OECD shortage evidence and WHO pharmaceutical-waste guidance establish the broader relevance of availability and waste management. The current project validates the administrative workflow with synthetic data; it does not claim measured local prevalence or real-world savings. References and boundaries are documented in `docs/PROBLEM_EVIDENCE.md`.

## Agent autonomy and tools

A constraint-based planner interprets supported inventory goals, branch, SKU and planning horizon. After inspecting target inventory and demand, it conditionally adds counterpart-branch calls when risk warrants them. Missing demand produces an evidence-gap alert; unavailable tools block safely. It compares constrained candidates and presents up to three priority proposals. Inventory, Demand/CSV and Notifications are independently running, team-built HTTP services external to the orchestrator, not third-party cloud APIs. Outputs are computed from persistent database state. Optional local Qwen2.5 1.5B suggests filters via Ollama. A deterministic engine controls decisions.

## Human checkpoint and external effect

The review card presents quantity, branches, forecast, expiry evidence and alternatives. The reviewer must authenticate separately, provide a reason and explicitly confirm. The inventory service revalidates evidence and policy, then atomically stores the order, reservation, audit and notification outbox. The notification API persists a local inbox receipt. The agent credential cannot approve. Rejecting a proposal records the decision without creating an order.

## Data and reproducibility

All operational records are team-generated synthetic: two branches, 200 SKUs, 800 batches and 72,000 daily demand observations. The Python generator uses seed 20261202; the reference evaluation uses simulation date 2026-12-02. No patient, prescription, customer or real pharmacy dataset is used. Initial dependency installation requires internet; subsequent local operation needs no internet or paid credentials.

## Measured results

The 400-series synthetic holdout evaluation uses 28 training days and 14 held-out days. Moving-average MAE for 14-day total demand is 4.155 units versus 12.5175 for a last-day naive baseline. In counterfactual inventory replay, shortage recall is 14/16 (87.5%) versus 4/16 (25%) for available stock below 20; precision is 82.35%. These results come from one synthetic seed, not a clinical study or a field deployment. The final build suite passed 57 tests, including browser and real-service tests. The original version separately passed 37 tests on the owner's Pop!_OS laptop. Current evidence and provenance are listed in `docs/VERIFICATION_REPORT.md`.

## Implemented scope and limitations

Implemented: goal interpretation, conditional tool selection, inventory/expiry analysis, CSV import, forecasting, proposals, verified reviewer unlock, explicit approval/rejection, persisted administrative orders, reservations, audit, local notifications and automated tests. Not implemented: real purchasing/fulfillment, treatment advice, real pharmacy connectors, production identity, public hosting, PostgreSQL or React. SQLite and vanilla JavaScript preserve the accepted problem and dataset scope while reducing setup dependencies.

## Operating cost

Estimated incremental external service cost: JOD 0/month in the local configuration. Hardware, electricity, initial downloads, development time and optional future hosting are excluded.

## Recommended first judging case

Start the local application using README instructions. Choose “Stock imbalance / PG-001”, investigate, inspect the pending transfer and approve explicitly as the fictional demo pharmacist. Verify the persisted order and delivered local inbox message. Run “14-day shortage / PG-002” and reject; the order count must remain unchanged. Then compare 14 and 45 days for PG-002 to inspect computed changes.

## Link fields to complete before submitting

- Local-run release ZIP: upload the delivered release file or provide its verified download link.
- Source repository: paste the actual repository URL only after committee read access is verified. A ZIP does not replace a required repository URL for this Python application.
- README: link to README.md at the same submitted revision.
- Technical description: attach the supplied two-page PDF.
- Data statement: attach the supplied data-source PDF or Markdown statement.
- Demonstration video: provide the actual human-operated screen recording, no longer than 10 minutes. The automated evidence clip is supplementary only.

No link or final video is fabricated in this document. Retain the platform's confirmation after submission.
