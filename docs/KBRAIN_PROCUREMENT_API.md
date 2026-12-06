# K-BRAIN Procurement API Foundation

This PR registers a first authenticated procurement-record API in the existing FastAPI backend.

## Endpoints
- `GET /api/procurement` — list visible procurement records; amounts hidden without money scope.
- `POST /api/procurement` — owner/team-work creates a material procurement request.
- `GET /api/procurement/{id}` — org-scoped detail plus owner brief; amounts hidden without money scope.
- `POST /api/procurement/{id}/events` — owner/team-work records a source-referenced event and receives an owner-update draft.

## Controls
- Existing `get_ctx` authentication and active organisation membership are used.
- Reads/writes are scoped by org_id and deleted != true.
- Limited members see only created/owned/assigned records.
- Owner/team-work is required to create records or attach events.
- Amount fields are hidden unless owner or money scope.
- Events require a source reference and write an audit event.
- Unique procurement ID and org/stage/update indexes are registered.

## Limitations / next steps
- This is CRUD/event intake, not an autonomous worker or connector. It does not send WhatsApp/email, poll suppliers, read attachments, schedule follow-ups or update owners by itself.
- Event ingestion is not yet atomically deduplicated by external event ID; callers must avoid replay until idempotency is added.
- Event source references are required but their authenticity is not independently validated by this API. Add connector webhook signature validation and source-type verification before relying on external events.
- Review Mongo integration tests, auth negative tests, concurrency, field allowlists and staged migration before production use.
