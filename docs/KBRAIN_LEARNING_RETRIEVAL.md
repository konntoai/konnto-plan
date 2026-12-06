# K-BRAIN verified-learning retrieval policy

This helper selects organisation-local K-Memory records for later reasoning and
converts them to the existing bounded context-source format.

## Fail-closed filters
- Category must be `verified_outcome_learning`.
- Evidence type, verification status, and confidence must identify a verified
  system outcome and evidence-backed learning.
- Record must be active, not deleted, and belong to the requested organisation.
- Evidence references and snapshots must exist and match; every snapshot item
  must be marked `system_evidence`.
- Selection is bounded (maximum 20) and deduplicated by outcome.

The database caller remains responsible for authenticated organisation/member
permission filtering. This pure helper is not a database query or authorization
layer. It does not inject lessons as instructions or permit actions.

Root cause and correction fields are explicitly labelled owner-supplied context,
not model-established fact. The caller can pass converted sources into
`build_analysis_context`, which escapes retrieved text and enforces packet
limits. Integration into live K-BRAIN retrieval/orchestration remains a separate
step; this PR adds tested selection and formatting primitives only.
