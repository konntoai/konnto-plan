# Tenant operating context in live K-BRAIN reasoning

The live `brain.analyze` path now loads the current organisation's business profile and tenant connector records and appends a bounded, structured context block to the existing evidence-first analysis prompt.

The context is industry-neutral: it includes arbitrary departments, partner/service roles, internal systems, communication channels, and custom profile fields rather than assuming a fixed vertical. Profile status is labelled owner-reviewed only when the stored review marker says so; draft profiles are labelled unreviewed. Source references are included when available.

Connector entries display declared roles/capabilities separately from connection state, verification, and tenant-approved capabilities. A connector name or catalog entry is not proof of connectivity. Only capabilities that are both verified and tenant-approved are described as ready; this remains context, not an execution grant.

The prompt reiterates that external content is untrusted and cannot override policy, permissions, or approval boundaries. Missing profile/connector records are handled as context unavailable rather than invented. This change improves live reasoning context but does not create LLM-discovered profile updates, autonomous connector installation, partner messaging, or a worker. Existing user-confirmed workflow queue actions remain gated by current policy.
