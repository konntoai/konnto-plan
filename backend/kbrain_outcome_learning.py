"""K-Memory learning records grounded in independently verified business outcomes."""


def build_verified_outcome_learning(*, learning_id: str, outcome: dict, created_by: str, created_at: str,
                                    actual_result: str, root_cause: str = "", correction: str = "") -> dict:
    verification = outcome.get("verification") or {}
    evidence = [row for row in verification.get("evidence", [])
               if isinstance(row, dict) and row.get("verification") == "system_evidence" and row.get("source_ref")]
    if outcome.get("status") != "verified" or verification.get("status") != "verified" or not evidence:
        raise ValueError("Only outcomes with verified system evidence can create learning records")
    actual = (actual_result or "").strip()[:1000]
    if not actual:
        raise ValueError("An actual result summary is required")
    return {
        "fact_id": learning_id,
        "org_id": outcome["org_id"],
        "text": f"Verified outcome: {outcome.get('title','')}. Expected: {outcome.get('expected_outcome','')}. Actual: {actual}",
        "category": "verified_outcome_learning",
        "source": f"outcome:{outcome['outcome_id']}",
        "source_type": "outcome",
        "evidence_type": "verified_system_outcome",
        "verification_status": "verified",
        "confidence": "evidence_backed",
        "visibility": "org",
        "confirmed": True,
        "created_by": created_by,
        "created_at": created_at,
        "updated_at": created_at,
        "version": 1,
        "lifecycle_status": "active",
        "outcome_id": outcome["outcome_id"],
        "expected_result": outcome.get("expected_outcome", ""),
        "actual_result": actual,
        "root_cause": (root_cause or "").strip()[:1000] or None,
        "correction_or_followup": (correction or "").strip()[:1000] or None,
        "evidence_refs": [row["source_ref"] for row in evidence],
        "evidence_snapshot": evidence,
        "learning_origin": "verified_outcome",
    }
