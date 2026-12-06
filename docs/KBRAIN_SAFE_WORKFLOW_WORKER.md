# Safe K-BRAIN Workflow Worker Policy

This first worker slice deliberately handles **internal-only workflow steps** (drafting, internal checks, summaries, classification, briefs, evidence verification). It never invokes external connectors, sends messages, makes purchases, pays vendors, changes payroll/banking, signs contracts, exports sensitive data or deletes records.

## Claim requirements
- Tenant/org exists; workflow is queued and not deleted
- Owner approval record exists
- `execution_authorised` remains false (this worker is not an external-action authorizer)
- Every step is an allowlisted internal action and has no unresolved step approval
- Claim uses a unique token and lease; updates must match the token

## Progress and interruption
Step cursor and per-step status are persisted by the lifecycle API integration to come. Stale claim tokens fail closed. Interrupted work is marked `needs_review`, not automatically replayed. Internal step result payloads should be evidence-linked and validated before production use.

This module currently provides pure policy/transition primitives and tests. It is not yet a live scheduler or Mongo worker loop. A production loop needs atomic Mongo claim/update, lease expiry handling, bounded concurrency, telemetry, idempotency/evidence contracts and deployment review.
