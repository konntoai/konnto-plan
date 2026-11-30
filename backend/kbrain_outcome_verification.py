"""Evidence-first outcome verification policy for K-BRAIN commitments.

This module is deliberately pure: callers must supply authorised source records.
It never treats a model assertion or an uncorroborated user statement as proof.
"""

from typing import Iterable, Optional


OUTCOME_STATES = {
    "pending",
    "awaiting_evidence",
    "verified",
    "failed",
    "disputed",
    "needs_review",
}


def build_outcome_record(
    *,
    outcome_id: str,
    org_id: str,
    title: str,
    expected_outcome: str,
    owner_id: str,
    created_by: str,
    created_at: str,
    due_at: Optional[str] = None,
    evidence_requirements: Optional[list] = None,
    dependencies: Optional[list] = None,
    source_refs: Optional[list] = None,
) -> dict:
    """Create a traceable commitment; creation does not imply completion."""
    clean_title = (title or "").strip()[:240]
    clean_expected = (expected_outcome or "").strip()[:1000]
    if not clean_title or not clean_expected:
        raise ValueError("A title and expected outcome are required")
    if not outcome_id or not org_id or not owner_id or not created_by:
        raise ValueError("Outcome, organisation, owner and creator IDs are required")
    return {
        "outcome_id": outcome_id,
        "org_id": org_id,
        "title": clean_title,
        "expected_outcome": clean_expected,
        "owner_id": owner_id,
        "created_by": created_by,
        "created_at": created_at,
        "due_at": due_at,
        "evidence_requirements": list(evidence_requirements or []),
        "dependencies": list(dependencies or []),
        "source_refs": list(source_refs or []),
        "status": "pending",
        "verification": {
            "status": "not_verified",
            "evidence": [],
            "verified_at": None,
            "verified_by": None,
            "reason": None,
        },
    }


def assess_outcome_evidence(
    *,
    evidence: Iterable[dict],
    required_kinds: Optional[Iterable[str]] = None,
    disputed: bool = False,
) -> dict:
    """Assess supplied evidence without upgrading self-report or model text to proof.

    Evidence items must identify a source record and its evidence kind. A
    user-confirmed statement is retained as an attestation, not independent
    verification. Callers are responsible for authorisation and freshness checks.
    """
    rows = [dict(item) for item in (evidence or []) if isinstance(item, dict)]
    valid = [
        item for item in rows
        if item.get("source_ref") and item.get("kind")
        and item.get("verification") == "system_evidence"
    ]
    attestations = [
        item for item in rows
        if item.get("source_ref") and item.get("kind")
        and item.get("verification") in ("user_attested", "user_confirmed")
    ]
    required = set(required_kinds or [])
    present = {item["kind"] for item in valid}
    missing = sorted(required - present)

    if disputed:
        status, reason = "disputed", "conflicting_evidence"
    elif missing:
        status, reason = "awaiting_evidence", "required_evidence_missing"
    elif not valid:
        status, reason = "awaiting_evidence", "no_independent_system_evidence"
    else:
        status, reason = "verified", "required_evidence_present"

    return {
        "status": status,
        "reason": reason,
        "evidence": valid,
        "attestations": attestations,
        "missing_kinds": missing,
        "verified": status == "verified",
    }


def outcome_status_from_assessment(assessment: dict) -> str:
    """Map an evidence assessment to the durable outcome state."""
    status = (assessment or {}).get("status")
    if status in OUTCOME_STATES:
        return status
    return "needs_review"
