from kbrain_outcome_verification import build_outcome_record


def test_outcome_record_keeps_explicit_org_owner_and_unverified_status():
    row = build_outcome_record(
        outcome_id="o-1", org_id="org-1", title="Close customer order",
        expected_outcome="Order is signed and entered into the sales system",
        owner_id="mem-1", created_by="mem-2", created_at="2026-12-01T10:00:00Z",
        evidence_requirements=["signed_order", "crm_entry"],
    )
    assert row["org_id"] == "org-1"
    assert row["owner_id"] == "mem-1"
    assert row["status"] == "pending"
    assert row["verification"]["status"] == "not_verified"
    assert row["evidence_requirements"] == ["signed_order", "crm_entry"]
