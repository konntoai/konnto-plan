# Persist Adaptive Workflow Plans as Drafts

Authenticated owner/team-work endpoint: `POST /api/kbrain/workflow-plans/save-draft`.

This stores a user-reviewed workflow plan in the tenant's existing workflow collection as `status=draft`. Draft steps are not eligible for queue claims. The endpoint records missing information and connector gaps, requires tenant context, and emits an audit event. It does not approve, schedule, execute, contact third parties, or infer connector permission. The response explicitly returns `execution_authorised=false`.

Next required work before production: integration tests for tenant isolation and auth, workflow transition validation, queue worker claim/recovery, and real connector adapters with capability allowlists and evidence-backed outcomes.
