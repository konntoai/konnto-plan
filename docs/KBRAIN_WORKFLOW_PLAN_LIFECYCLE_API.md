# Workflow Plan Lifecycle API

Tenant-scoped endpoints:
- `GET /api/kbrain/workflow-plans/drafts`
- `POST /api/kbrain/workflow-plans/submit-for-approval`
- `POST /api/kbrain/workflow-plans/approve` (owner only)
- `POST /api/kbrain/workflow-plans/cancel`

Transitions use the pure guarded policy module and Mongo compare-state writes to avoid silently overwriting concurrent edits. Requests are tenant-scoped through the authenticated context. Approval only moves eligible routine work to queued state and leaves `execution_authorised=false`. No worker or external action is implemented by these endpoints.
