# K-BRAIN Safe Workflow Worker Policy

The first worker policy layer allows only explicitly internal workflow step types: `draft_or_internal`, `prepare_brief`, `summarise_evidence`, `check_status`, and `create_internal_task`.

Queue claims require queued state, due time, a recorded approval, and execution_authorised=false. Every claim gets a worker lease token. Step advancement requires matching worker and lease ownership.

Unknown action types, reserved/high-impact actions, and steps with explicit approval requirements move to `needs_review`; missing verified capability moves to `blocked`. A worker lease timeout goes to `needs_review` and is not automatically replayed because the prior outcome may be uncertain.

This is a policy and worker primitive, not an enabled background service. No connector adapter, external message, purchase, payment, contract, sensitive export, or autonomous production execution is included. Internal completion status means the worker policy step completed; it is not proof of business outcome.
