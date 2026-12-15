# Judge evidence map — PHARMA GUARDIAN 2.0.0

**Team:** BELMO · **Track:** Pharmacy & Medicine · **Edition:** December 15, 2026

Start with README and the two-page technical summary. This file indexes evidence; it does not replace the six mandatory submission components or predict a competition score.

## Runtime acceptance gates

| Gate | Implementation | Evidence to inspect |
|---|---|---|
| Goal-dependent investigation | `guardian/policy.py:parse_goal`, `guardian/agent.py:Controller.run` | Compare the no-risk and shortage traces in `evidence/judge_acceptance.json`; counterpart calls are conditional. |
| Real external tools | Separate inventory and demand HTTP processes; third notification service | Trace method, URL, response status, record count, duration and revision; independently open each service's `/docs`. These are local team-built tools, not third-party Internet APIs. |
| Observable external effect | `guardian/inventory.py`: transactional administrative order/reservation/audit/outbox | Inspect `/orders` and notification `/messages`; restart and inspect the same order ID. Physical quantities do not change. |
| Human checkpoint | Server-verified reviewer token, reason and confirmation; policy revalidation | User-operated recording must show the actual decision. Automated evidence confirms agent-token rejection and that rejection creates no order. |

## Fresh real-service experiment

Reproduce with `./.venv/bin/python scripts/collect_judge_evidence.py` after installing development dependencies. Each case below ran through actual loopback HTTP services using isolated synthetic data, seed 20261202 and simulation date 2026-12-02. Numbers are observations from this run, not constants the agent is instructed to return. Elapsed times are one local measurement including polling; they are not latency guarantees or measured human time savings.

| Case | SKU / horizon | Tool calls | Computed proposals (units) | Elapsed seconds |
|---|---|---:|---|---:|
| no-risk | PG-001 / 1 days | 2 | No proposal | 0.062 |
| short-horizon | PG-002 / 14 days | 5 | reorder 38 | 0.073 |
| long-horizon | PG-002 / 45 days | 5 | reorder 137 | 0.063 |
| non-fixture | PG-157 / 23 days | 2 | No proposal | 0.063 |
| expiry | PG-003 / 30 days | 5 | alert 0 | 0.062 |
| transfer | PG-001 / 30 days | 6 | alert 0, reorder 8, transfer 160 | 0.068 |

The no-risk case makes two evidence calls and stops without an order. The shortage case makes target and counterpart evidence calls before proposing a reorder. PG-157 is outside the three intentionally crafted fixture SKUs; it is now a tested example, not a claim that every unseen input will succeed. Use arbitrary supported SKUs/horizons during judging.

The automated authorization experiment observed: zero orders before review; agent-token approval rejected with HTTP 403; explicit reviewer approval created one order; repeated approval returned the same ID; subsequent rejection created no additional order; one notification receipt; the order remained after inventory service restart. Branch C was rejected with HTTP 422. Raw identifiers and audit entries are in `evidence/judge_acceptance.json`.

## Evaluation rubric mapped to evidence

| Criterion | Weight | Supporting material | Remaining boundary |
|---|---:|---|---|
| Working system and stability | 30 | README; `clean_install.json`; test report; restart experiment | Committee must run independently; no guarantee for arbitrary OS configuration. |
| Agent autonomy/tools/action/approval | 25 | Runtime traces, source map, review screen, orders and audit | Constrained planner; local services; real final human demonstration still needed. |
| Live quick check | 25 | `DEMO_SCRIPT.md`, `JUDGE_QA.md`, varied input experiment | Future live judging performance has not happened. |
| Code/documentation/data | 10 | Source, pinned runtime requirements, tests, two-page PDF, synthetic declaration | Repository access and final upload must be verified. |
| Measurable impact | 10 | `benchmark.json`, evaluation methods, problem evidence | Synthetic results only; no real-world loss or time-saving claims. |

## Source and claim discipline

Authoritative competition rules: https://robocraft.ras-ju.com/ar/guide (checked December 15, 2026), plus the supplied Phase 2 PDF. Accepted scope: supplied Phase 1 proposal. The interpretation of team-built services as external to the orchestrator is disclosed explicitly; only the organizers determine rule acceptance. No claim of committee endorsement is made.

Read `PROBLEM_EVIDENCE.md` for published context, `VERIFICATION_REPORT.md` for measured results, and `SAFETY_AND_LIMITATIONS.md` for boundaries. The engine is not an LLM and does not understand unrestricted natural language. Its supported goal domain and structured overrides must be demonstrated honestly.
