"""Select and format verified K-Memory learning for later K-BRAIN reasoning.

Database access and organisation/member permission checks belong to the caller.
This module fails closed on provenance and lifecycle fields.
"""


def select_verified_learning(records, *, org_id: str, limit: int = 10):
    """Return only active, org-local, evidence-backed outcome learning."""
    safe_limit = max(0, min(int(limit), 20))
    selected = []
    seen = set()
    for record in records or []:
        if not isinstance(record, dict):
            continue
        if record.get("org_id") != org_id:
            continue
        if record.get("category") != "verified_outcome_learning":
            continue
        if record.get("evidence_type") != "verified_system_outcome":
            continue
        if record.get("verification_status") != "verified":
            continue
        if record.get("confidence") != "evidence_backed":
            continue
        if record.get("lifecycle_status", "active") != "active":
            continue
        if record.get("deleted") is True:
            continue
        refs = record.get("evidence_refs")
        snapshot = record.get("evidence_snapshot")
        if not isinstance(refs, list) or not refs:
            continue
        if not isinstance(snapshot, list) or not snapshot:
            continue
        if any(not isinstance(row, dict) or row.get("verification") != "system_evidence"
               or not row.get("source_ref") for row in snapshot):
            continue
        if any(ref not in {row.get("source_ref") for row in snapshot} for ref in refs):
            continue
        key = record.get("outcome_id") or record.get("fact_id")
        if not key or key in seen:
            continue
        seen.add(key)
        selected.append(record)
        if len(selected) >= safe_limit:
            break
    return selected


def learning_to_context_source(record: dict, *, number: int) -> dict:
    """Convert a trusted learning record into a bounded context-source shape."""
    parts = [
        "Evidence-backed lesson from verified outcome.",
        "Expected: " + str(record.get("expected_result") or "Not recorded")[:500],
        "Actual: " + str(record.get("actual_result") or "Not recorded")[:500],
    ]
    root = record.get("root_cause")
    correction = record.get("correction_or_followup")
    if root:
        parts.append("Owner-supplied root cause (not independently inferred): " + str(root)[:500])
    if correction:
        parts.append("Owner-supplied correction/follow-up: " + str(correction)[:500])
    refs = record.get("evidence_refs") or []
    parts.append("System evidence refs: " + ", ".join(str(ref)[:200] for ref in refs[:10]))
    return {
        "n": number,
        "type": "verified_outcome_learning",
        "title": str(record.get("text") or "Verified business learning")[:160],
        "id": str(record.get("fact_id") or "")[:100],
        "snippet": "\n".join(parts)[:700],
    }
