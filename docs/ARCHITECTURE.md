# Architecture and decision model

## Network and persistence

Browser → same-origin FastAPI dashboard/orchestrator → independent Inventory (8001) and Demand/CSV (8002) HTTP processes. After a human approves, Inventory commits the order and durable outbox, then calls Notification (8003). Each service can be inspected through OpenAPI, HTTP and its service log. This is real local network integration; no internet service is represented as connected.

Four SQLite files separate responsibilities: `inventory.db` (catalog, branches, batches, proposals, orders, audit, outbox), `demand.db` (daily, imports, metadata), `agent.db` (missions, trace), `notifications.db` (inbox). Foreign keys, uniqueness, check constraints, WAL and explicit transactions are used. The launcher supervises separate processes and refuses occupied ports. App restart marks interrupted investigations; it never auto-approves.

## Planning behavior

1. Parse goal into objective, target branches, SKU subset and 1–90 day horizon. Form overrides are explicit.
2. Request live target inventory. Select SKUs from returned catalog.
3. Request the last 28 daily demand observations. Exactly 28 are required; gaps cause a data-quality alert.
4. Evaluate initial shortage/expiry evidence. For a single-branch goal, add counterpart inventory/demand calls only when risk exists or balance is requested. A safe one-day no-risk case stops without counterpart calls.
5. Compute FEFO consumption and expiry removal over the requested horizon. Compare transfer, reorder and alert. Evaluate donor quantity, safety flags, transit/shelf life and recipient capacity. Recompute donor projection after reservation to avoid worsening donor shortage.
6. Rank candidates by urgency and deterministic SKU/branch ties; emit up to three proposals. An expiry goal can redirect transfer investigation to the recipient branch. Missing evidence substitutes an alert for an unsafe order.
7. Pause. A separately credentialed reviewer may approve/reject. Rejection stops that proposal permanently. A revised plan requires a new mission.
8. Inventory re-reads evidence, reruns policy, commits an administrative order and reservation atomically, and delivers a local inbox message. Notification failures remain in a durable outbox.

This is a constraint-based agent/planning engine, not an LLM or learned general-purpose planner. Autonomy is bounded tool selection and evidence-dependent action search. Trace entries expose operational rationale and parameters, not private chain-of-thought.

## Forecast and assumptions

Daily rate = arithmetic mean of 28 complete recent observations. Expected horizon demand = rate × horizon. The FEFO simulator removes expired batches each day, then consumes forecast demand from valid batches in expiry order. Fractional forecast units are allowed internally; order quantities round up to integer units.

Transfer defaults: 2 transit days, at least 7 shelf-life days remaining on arrival, recipient consumption capacity before expiry, donor horizon quantity reserve, and no increased donor projected shortfall. Reorder lead times are synthetic catalog fields (5–8 days). These are configurable code assumptions, not clinical standards or validated Jordanian pharmacy policy. Review them with the domain contributor.

Existing approved inbound administrative quantities reduce duplicate procurement requests but do not become physical stock. Arrival timing and actual fulfillment are not simulated, so the system cannot guarantee avoidance of an imminent shortage. It shows pre-action risk and lead times. Multiple competing proposals may be generated from one snapshot; after the first order, others are conservatively stale and require replanning.

## Approval integrity and failure handling

The agent subprocess receives `PG_AGENT_TOKEN`; Inventory/Demand receive a separate reviewer credential. The browser forwards the user's credential only on the request, keeps it in memory, and reload locks the UI. Inventory independently validates credentials, confirmation, proposal state, age, data revision and policy. Repeated approval is idempotent through unique proposal/order linkage. A rejected proposal cannot be approved later.

SQLite `BEGIN IMMEDIATE` protects inventory state; a shared local `flock` guards demand imports and approval revalidation across the same host. CSV imports cannot interleave between approval's fresh demand read and commit. This local-host constraint is deliberate; it must be redesigned for distributed deployment. Direct database edits bypass API revision/lock semantics and are unsupported outside isolated tests.

There is no distributed transaction with the inbox. An outbox entry is committed with the order, delivered after commit, and retained for retry on failure. Inbox uniqueness on order ID handles delivery repetition and crash recovery. No purchase, dispensing or physical transfer happens.

## Source references

Requirements: supplied `Phase1_Accepted_Proposal.pdf` (4 pages) and `Phase2_Official_Guide.pdf` (10 pages); supplied handoff/checklist. These are reference requirements, not executed project code.

Implementation references consulted December 2, 2026:

- FastAPI lifespan: https://fastapi.tiangolo.com/advanced/events/
- FastAPI static files: https://fastapi.tiangolo.com/tutorial/static-files/
- FastAPI testing: https://fastapi.tiangolo.com/tutorial/testing/
- SQLite transactions: https://www.sqlite.org/lang_transaction.html
- SQLite WAL: https://www.sqlite.org/wal.html

Original implementation assembled with AI coding assistance for BELMO. The team must understand, validate and accurately disclose its contribution under organizer rules. No copied ready-made pharmacy project is claimed as original work.

## Version 2 interfaces

- POST /api/interpret invokes an optional local structured-output model. It can only suggest filters. The browser displays the suggestion and waits for the user to run the investigation.
- PUT /api/scenario forwards the reviewer credential to Inventory. Inventory takes the evidence lock, stores one overlay in metadata, increments the revision and appends an audit event. A discrepancy excludes unreserved stock, near-expiry caps shelf life and an outage returns HTTP 503 for snapshots. Supplier and demand stresses affect planning and approval recomputation equally.
- POST /api/missions/{id}/replan loads the earlier scope and starts a new investigation. The trace includes the earlier ID and proposed actions. Browser edits trigger this call for the selected mission. There is no background monitoring of external edits.
- guardian/impact.py computes the result of a hypothetical single receipt independently from the approval transaction. The unit price is illustrative. Projected losses include already expired units. The counterfactual has no write access.
