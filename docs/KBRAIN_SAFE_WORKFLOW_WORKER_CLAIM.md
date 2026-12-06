# K-BRAIN Safe Workflow Worker Claim Policy

This change defines the first worker boundary, not a full execution engine.

- A claim must be tenant-scoped, queued, approved, due, non-deleted, and not already leased.
- Claim writes move a job to running with a lease token and expiry.
- Claiming never authorises execution.
- Claimed work is validated against an explicit internal-only action allowlist.
- Payments, vendor commitments, contracts, external connectors, approval-required steps, malformed jobs, and other unrecognised action types fail closed.

No scheduler, live connector, external side-effect executor, retry/reclaim worker, or result verification is added in this policy-only slice. Those require separate tests and a durable idempotency/evidence design.
