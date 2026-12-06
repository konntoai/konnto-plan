# K-BRAIN Business Profile API

This phase wires the tenant-scoped profile policy into authenticated backend routes.

- `GET /api/business-profile`: fetch current organisation profile or return `exists: false`.
- `PUT /api/business-profile`: create/update profile; owner or `team_work` scope required.
- Profile fields remain open-ended across business contexts: name, free-text industry/context, description, departments, partner roles, systems, channels, custom fields and source refs.
- Every query is scoped to the authenticated organisation and excludes deleted profiles. One profile per org is enforced by a unique index. Updates are audited.
- `owner_reviewed` records review state only; it does not authorize spend, commitments, or connector actions.

This API stores user-entered/discovery profile data but does not independently verify its truth, run autonomous discovery, authenticate external connectors, or execute workflows. Route contract tests are static checks; database/auth integration tests are still needed before production release. No production data or deployment was touched.
