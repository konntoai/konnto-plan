# K-BRAIN Connector Registry Foundation

Connector catalog entries describe provider metadata, supported partner/system roles and capability names. Catalog matches are discovery hints only; they do not indicate that a service is installed, authenticated, or usable by the tenant.

Tenant connector records separately track org, connection state, verifier evidence, approved capabilities, actor and update time. Credential material is not stored in this model; only a future vault reference may be added after secret-management design. A `connected` state without dated verification evidence and a verification method is downgraded to `pending_authorisation`.

Execution readiness requires all requested capabilities to be declared, connection verification to be true, and every requested capability to be explicitly approved for that tenant. Connection setup requires owner approval. This module does not perform OAuth, API calls, message delivery, secret storage, or workflow execution.
