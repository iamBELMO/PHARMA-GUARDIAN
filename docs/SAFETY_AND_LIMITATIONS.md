# Safety boundaries and operational limits

## Enforced in code

- Administrative goals only; constrained goal validation rejects clinical requests it recognizes. No clinical functions or patient data schema exist.
- No order before server-authorized explicit pharmacist approval. Agent credential cannot review.
- Rejection produces an audit entry and no order/notification/reservation.
- Approval transaction rechecks current evidence, complete demand, revisions, proposal age and full action policy.
- Cold-chain, regulated, expired and insufficient-shelf-life batches are excluded from transfer recommendations.
- FEFO allocation, nonnegative inventory, recipient consumption cap and donor shortfall protection.
- Transfer approval reserves stock; physical `qty` never changes automatically.
- Duplicate approval/delivery is idempotent; stale/conflicting approvals fail closed.
- Parameterized SQL; bounded values; atomic CSV upsert; HTML escaping and restrictive content security policy.
- Role-specific runtime credentials generated locally, excluded from the package and repository.

## Not production guarantees

This is a trusted-local demonstration. Processes share an OS account and filesystem; separation of loaded credentials is not an OS security sandbox. Someone who controls the machine or reads `runtime/credentials.json` can act as the demo reviewer. There is no SSO, MFA, per-person identity verification, credential rotation UI, tamper-evident audit, public deployment hardening, backups service or formal penetration test. Do not expose ports beyond loopback.

The parser is limited to documented English inventory vocabulary plus structured overrides. It does not understand arbitrary intent, nuanced constraints, medical text, or general prompt instructions. Unsupported requests are rejected when recognized, and no clinical execution mechanism exists regardless of wording. All displayed quantities are synthetic estimates.

Qwen2.5 1.5B is an optional input helper. There is no model training, PostgreSQL driver, React build, production cloud deployment, real pharmacy connector, SMS/email delivery, supplier purchase, physical fulfillment, dispensing or order cancellation. No GPU is needed. These implementation changes reduce dependencies while preserving the accepted scope.

Outstanding administrative inbound quantities are counted to avoid repeated procurement suggestions, but their actual arrival/fulfillment is not modeled. No promised stockout avoidance is inferred from approval. Only three highest-priority candidates are surfaced per mission. The global revision guard is conservative: one approved order can stale other proposals, even for unrelated SKUs. Rerun before approving another.

Simulation date stays fixed until a deliberate reset. Stock is treated expired at the start of its expiry date. Transit time, shelf-life threshold and synthetic lead times require pharmacy-domain validation; they are not asserted to be legal or clinical requirements. Actual pharmacist/domain review remains pending.

Service reads have 4-second timeouts and one retry. Failure causes a blocked mission; no fabricated fallback is used. Notifications are best-effort after order commit and use a durable retryable outbox. In-process mission tasks are not a distributed durable queue; restart marks unfinished missions interrupted. Source-code/reset operations while the app runs are unsupported. Use a single local filesystem, not network storage.

Synthetic benchmark results are not real-world impact. No manual preparation-time comparison, real cost savings, clinical benefit, statistically validated generalization, or independent pharmacist acceptance has been measured.
