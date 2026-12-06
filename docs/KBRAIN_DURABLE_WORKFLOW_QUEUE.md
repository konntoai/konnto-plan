# K-BRAIN Durable Workflow Queue

This queue foundation turns a reviewed workflow into durable job metadata with tenant, owner, steps, schedule, retry budget, approval record, lease fields, status and evidence slots.

Reserved action types (payments, purchase commitments, contracts, payroll, sensitive exports, record deletion and legal/regulatory submissions) are approval-gated regardless of model/profile output. Approval is tenant-bound. Scheduled jobs are not eligible before their run time. Uncertain external side effects are quarantined as `needs_review`, not replayed.

**This PR is queue policy only.** It does not add API endpoints, a worker, scheduler integration, connector calls or action execution. It deliberately labels execution mode as no external side effects. Next phase must add atomic Mongo claims, bounded worker processing, cancellation/lease recovery, evidence-backed completion and authenticated owner approval routes; integration tests are required.
