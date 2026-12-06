import pytest

from kbrain_outcome_verification import (
    assess_outcome_evidence,
    build_outcome_record,
    outcome_status_from_assessment,
)


def test_new_outcome_is_pending_and_not_verified():
    record = build_outcome_record(
        outcome_id="out-1", org_id="org-1", title="Deliver drawings",
        expected_outcome="Approved structural drawings uploaded",
        owner_id="member-1", created_by="member-2",
        created_at="2026-11-30T10:00:00Z",
    )
    assert record["status"] == "pending"
    assert record["verification"]["status"] == "not_verified"


def test_user_attestation_alone_does_not_verify_outcome():
    assessment = assess_outcome_evidence(evidence=[{
        "source_ref": "chat-1", "kind": "completion_claim",
        "verification": "user_attested",
    }])
    assert assessment["verified"] is False
    assert assessment["status"] == "awaiting_evidence"
    assert len(assessment["attestations"]) == 1


def test_required_system_evidence_verifies_only_when_present():
    evidence = [{"source_ref": "doc-1", "kind": "approved_drawing",
                 "verification": "system_evidence"}]
    missing = assess_outcome_evidence(evidence=evidence, required_kinds=["approved_drawing", "owner_signoff"])
    assert missing["status"] == "awaiting_evidence"
    assert missing["missing_kinds"] == ["owner_signoff"]

    complete = assess_outcome_evidence(evidence=evidence, required_kinds=["approved_drawing"])
    assert complete["status"] == "verified"
    assert complete["verified"] is True


def test_dispute_overrides_otherwise_sufficient_evidence():
    assessment = assess_outcome_evidence(
        evidence=[{"source_ref": "work-1", "kind": "completed_work",
                   "verification": "system_evidence"}],
        disputed=True,
    )
    assert assessment["status"] == "disputed"
    assert outcome_status_from_assessment(assessment) == "disputed"


def test_invalid_outcome_is_rejected():
    with pytest.raises(ValueError):
        build_outcome_record(
            outcome_id="out-1", org_id="org-1", title="",
            expected_outcome="x", owner_id="member-1",
            created_by="member-2", created_at="now",
        )


def test_unknown_assessment_state_fails_closed():
    assert outcome_status_from_assessment({"status": "made_up"}) == "needs_review"
