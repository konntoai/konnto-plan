# K-BRAIN Workflow Queue API

- `GET /api/kbrain/workflows`: list tenant workflows, optional status filter and bounded page size; limited members see only their own/assigned records.
- `POST /api/kbrain/workflows`: create a durable job; owner or team-work scope required.
- `POST /api/kbrain/workflows/{job_id}/approve`: approve a pending job; owner or explicit approve scope required, with tenant-bound lookup and conditional state update.

Jobs use the policy model in `kbrain_workflow_queue.py`. Reserved/high-impact steps remain blocked pending approval. These endpoints only persist/list/approve queue records; they do not execute external actions or call connectors.

A background worker is intentionally not enabled in this change. Before worker launch, add atomic lease/claim operations, strict approved-capability checking, connector execution adapters, cancellation and lease recovery, bounded retry with uncertain-outcome quarantine, source evidence validation, outcome state updates, tenant-isolation integration tests and operational observability. No production data or deployment was touched.
