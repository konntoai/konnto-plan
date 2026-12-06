# K-BRAIN Workflow Worker Foundation

This policy module is the safety boundary for a future worker loop. It defines:
- Claim eligibility: tenant match, queued status, explicit owner approval, schedule due, no active lease, no discovery/connector gaps.
- Reject reserved actions and any step marked approval-required from generic processing.
- Lease bookkeeping requires a worker identity and unique token.
- Interruption and step-level uncertainty go to `needs_review`; they are not replayed automatically.
- Every state returned by this policy keeps `execution_authorised=false`.

**Important:** This is a pure policy foundation, not a deployed worker, DB claim loop, scheduler or connector executor. A production claim must use a single atomic Mongo predicate/update and a unique lease token; stale worker writes must be rejected by token. External effects require dedicated verified adapters, action-specific permission checks and evidence-based outcome handling. Do not interpret `running` or `queued` as evidence that an action occurred.
