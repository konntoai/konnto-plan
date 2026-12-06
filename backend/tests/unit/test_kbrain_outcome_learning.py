import pytest

from kbrain_outcome_learning import build_verified_outcome_learning


def verified_outcome():
    return {
        "outcome_id": "out-22", "org_id": "org-1", "title": "Reduce delivery delays",
        "expected_outcome": "Deliveries on time", "status": "verified",
        "verification": {"status": "verified", "evidence": [
            {"source_ref": "work:item-7", "kind": "completed_work", "verification": "system_evidence"}
        ]},
    }


def test_learning_record_keeps_provenance_and_expected_actual():
    record = build_verified_outcome_learning(
        learning_id="learn-1", outcome=verified_outcome(), created_by="member-1",
        created_at="2026-12-06T10:00:00Z", actual_result="Delivery times improved",
        root_cause="Supplier confirmation arrived late", correction="Confirm supplier dates 48h earlier",
    )
    assert record["verification_status"] == "verified"
    assert record["evidence_refs"] == ["work:item-7"]
    assert record["expected_result"] == "Deliveries on time"
    assert record["actual_result"] == "Delivery times improved"
    assert record["root_cause"] == "Supplier confirmation arrived late"
    assert record["correction_or_followup"] == "Confirm supplier dates 48h earlier"


def test_unverified_or_user_only_outcome_cannot_become_learning():
    outcome = verified_outcome()
    outcome["status"] = "awaiting_evidence"
    with pytest.raises(ValueError):
        build_verified_outcome_learning(
            learning_id="learn-2", outcome=outcome, created_by="member-1",
            created_at="now", actual_result="It went well",
        )


def test_empty_actual_result_rejected():
    with pytest.raises(ValueError):
        build_verified_outcome_learning(
            learning_id="learn-3", outcome=verified_outcome(), created_by="member-1",
            created_at="now", actual_result=" ",
        )


def test_evidence_must_be_system_evidence():
    outcome = verified_outcome()
    outcome["verification"]["evidence"] = [
        {"source_ref": "chat:1", "kind": "claim", "verification": "user_attested"}
    ]
    with pytest.raises(ValueError):
        build_verified_outcome_learning(
            learning_id="learn-4", outcome=outcome, created_by="member-1",
            created_at="now", actual_result="Reported success",
        )
