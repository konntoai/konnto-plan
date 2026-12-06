# Outcome endpoint query policy tests

Pure tests pin the query constraints used by outcome routes: organisation ID,
soft-deletion filter, limited-member visibility to assigned/created outcomes,
and organisation-scoped work/PCM evidence source lookup.

These tests do not exercise MongoDB, FastAPI dependency injection, auth tokens,
concurrent updates or end-to-end tenant isolation. They complement but do not
replace integration tests against an isolated test database.
