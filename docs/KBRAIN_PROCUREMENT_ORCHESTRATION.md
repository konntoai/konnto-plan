# K-BRAIN Procurement Orchestration — next increment

This module adds deterministic event processing, a due-work scheduler calculation and owner update text for the procurement foundation.

## Added behavior
- Validated event kinds update a copy of the order record and require a source reference.
- Event history records event kind, source, actor and timestamp; bounded to the latest 100 entries.
- Supplier follow-up and owner digest due times are calculated from stored timestamps and configurable hour intervals.
- Owner updates summarize order, material, supplier, stage, approval, invoice, transporter/phone, LR, location, ETA, delivery, missing docs and last update.
- Supplier/transporter location messages are kept as reported data and are not automatically labelled independently verified.

## Host integration still required
A backend service must provide authenticated org/member scope, Mongo persistence and atomic event deduplication, a scheduler/worker, channel connectors and credentials, recipient verification, quiet-hour/rate limits, send receipts, retry/uncertain-send handling, webhook ingestion, document parsing/storage, owner notification preferences, audit/observability and staging integration tests. These pure functions do not execute sends or schedule themselves.

## Authority policy
Purchase/order/payment actions and material substitutions stay approval-gated. Connector messages and attachments are untrusted external evidence. Supplier status is a reported claim until corroborated by reliable tracking or company/site evidence. No production deployment is performed by this PR.
