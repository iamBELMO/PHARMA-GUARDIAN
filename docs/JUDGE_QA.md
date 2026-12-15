# Technical judge questions and defensible answers

**Why an agent rather than a chatbot?** It accepts an objective, selects evidence calls, conditionally expands its investigation, compares feasible actions, creates reviewable proposals and observes persistent effects after separate human authorization. There is no chat-only “done” response. Its autonomy is bounded, not general intelligence.

**Which AI model?** Optional Qwen2.5 1.5B via Ollama suggests filters. What decides? A constraint-based goal planner plus a 28-day moving average. This is auditable, runs on CPU, and has no paid-key dependency. We do not claim learned planning or model training.

**Are the tools genuinely external?** Inventory, Demand/CSV and Notifications are independent local HTTP processes with separate APIs/databases. They are external to the orchestrator and return state-derived results. They are team-built services, not third-party cloud APIs. Show their ports, OpenAPI, access logs and a data-change test.

**Where does autonomy change the path?** A short no-risk branch goal stops after target inventory/demand. A shortage adds counterpart calls. An expiry objective searches for a recipient. Missing demand creates an evidence-gap alert instead of an order. A service outage blocks rather than inventing values.

**Can the agent approve itself?** It receives only an agent token. Inventory's review endpoint requires a different reviewer token and an explicit confirmation. The human supplies it in a separate UI operation. This is a trusted-local credential boundary, not an OS sandbox against the machine owner.

**What exactly persists?** Proposal, final review, order ID/status, batch reservation, audit and outbox. The local inbox receipt also persists. A reject persists only the decision/audit, not an order.

**Does approval transfer medicine?** No. It creates an administrative order and reserves stock. Physical quantity is unchanged. Fulfillment, purchasing and dispensing are outside this MVP.

**What prevents double ordering?** Unique proposal/order linkage, idempotent repeat approval, inventory transaction locking, outstanding inbound consideration and revision invalidation. A second mission based on an old snapshot cannot reserve the same stock after the first approval.

**What if data change just before approval?** Inventory and demand revision checks plus policy recomputation fail closed. A local evidence lock serializes imports against approval's read/commit interval. Proposal age is capped at 30 minutes. Direct DB edits are unsupported.

**Why did approving one item stale another?** A deliberately conservative global inventory revision. Replanning is required; fine-grained per-SKU revisions are future work.

**How are quantities calculated?** Daily mean from 28 complete observations; FEFO projection removes expired stock and accumulates shortages. Transfer is capped by donor surplus, recipient consumption before expiry, shelf-life constraints and no increased donor shortage. Reorder covers the remaining projected deficit, subject to synthetic lead-time caveats.

**What is missing demand versus zero demand?** A recorded zero is a valid observation. An absent day is missing evidence. Fewer than 28 recent records prevents a stock order for that branch/SKU.

**How do you prove unseen inputs?** Change horizon from 14 to 45; use PG-157 at 23 days; change a batch; import changed demand; remove evidence in an isolated test; request Branch C; stop a service. Results and traces are verified by tests rather than canned output.

**What happens if notification delivery fails?** The order remains committed with a pending outbox entry. Retry delivers to the real local inbox without duplicating the order or message. We do not claim email delivery.

**Are regulated/cold items supported?** They can trigger administrative shortage review but never autonomous transfer proposals. Expired/short-shelf-life batches are excluded from transfer. Real policy still needs domain review.

**What are the measured results?** See the current benchmark JSON and verification report. The one-seed, 400-series holdout benchmark gives 4.155-unit MAE on 14-day totals versus 12.5175 for last-day naive prediction. Counterfactual shortage recall is 14/16 (87.5%) versus 4/16 (25%) for stock below 20. Two positive cases were missed. These are synthetic measurements, not real-world benefit.

**Why not PostgreSQL / React as originally proposed?** SQLite and vanilla browser JavaScript reduce local dependencies. The problem, dataset scale, agent actions and approval scope remain unchanged. PostgreSQL/React are disclosed as not implemented, not silently claimed complete.

**What does it cost?** Incremental external service/API cost is JOD 0/month for local offline operation. Hardware, electricity, internet setup, developer time and optional future hosting are excluded. There is no vendor bill or paid model cost.

**What remains before real use?** Real-world permissions and validation, professional pharmacy review, production authentication/access control, operational integrations, fulfillment/cancellation, backups, hardened deployment and broader evaluation. This demonstration does not prescribe or make patient decisions.
