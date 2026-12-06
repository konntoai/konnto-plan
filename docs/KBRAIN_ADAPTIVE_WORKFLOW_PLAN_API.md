# K-BRAIN Adaptive Workflow Plan API

`POST /api/kbrain/workflow-plans/draft` accepts a goal, optional context and source references. It requires authenticated owner or team-work authority, loads the current tenant's business profile and connector records, and calls the existing industry-neutral workflow planner.

The response is a transparent draft with workflow scaffolding, profile-review state, discovery questions, known roles/partners/systems, connector verification and approved capability status, plus gaps. Flexible profile fields are mapped into planner slots without forcing a fixed vertical schema.

This endpoint does not save or enqueue the plan, contact partners, invoke external connectors, or execute work. `execution_authorised` is always false. Connector metadata is not proof of connection or permission; reserved actions remain governed by the existing approval policy. Evidence references supplied by the caller are treated as reference strings, not independently verified evidence.

Current tests are static route contracts plus the existing planner unit tests. Mongo/FastAPI/auth integration, malformed profile hardening, model-assisted plan quality and execution worker tests remain required before production use.
