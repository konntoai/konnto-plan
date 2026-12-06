# K-BRAIN offline analysis evaluation harness

Run validator and fixture tests from backend using the existing CI test command.
This harness checks report shape, fact source references, source-reference allowlists,
recommendation action/rationale, recommendation-only status, and approval flags for
high/critical impact.

It does not judge semantic correctness, root-cause quality, hallucination rate,
model stability, privacy leakage, latency, cost, or live provider behavior. Fixture
outputs are authored synthetic examples. Provider evaluations require a separately
approved test harness, non-production fixtures, configured model access and explicit
evaluation criteria. Never put customer secrets or production records in fixtures.
