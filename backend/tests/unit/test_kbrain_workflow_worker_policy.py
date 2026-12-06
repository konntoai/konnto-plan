import pytest
from backend.kbrain_workflow_worker_policy import claim_query, claim_update, classify_step, advance_step, recover_expired_lease


def test_claim_only_approved_queued_jobs_and_execution_stays_off():
    q = claim_query("2026-12-06T10:00:00Z")
    assert q["status"] == "queued"
    assert q["approval"]["$ne"] is None
    assert q["execution_authorised"] is False
    u = claim_update("worker-a", "now", "later")
    assert u["$set"]["status"] == "running"
    assert u["$set"]["execution_authorised"] is False


@pytest.mark.parametrize("kind", ["payment", "purchase_commitment", "contract_signature", "delete_business_records", "external_email"])
def test_external_and_reserved_actions_go_to_review(kind):
    assert classify_step({"action_type": kind}) == "needs_review"


def test_internal_allowlist_only():
    assert classify_step({"action_type": "prepare_brief"}) == "internal_only"
    assert classify_step({"action_type": "check_status", "capability": "crm", "capability_verified": False}) == "blocked"


def test_step_advance_requires_worker_lease_and_never_authorises_execution():
    job = {"status": "running", "worker_id": "w", "lease_token": "t", "steps": [{"action_type": "prepare_brief", "status": "queued"}]}
    with pytest.raises(PermissionError):
        advance_step(job, 0, "other", "t", "now")
    result = advance_step(job, 0, "w", "t", "now")
    assert result["status"] == "completed"
    assert result["execution_authorised"] is False
    assert result["steps"][0]["verification"] == "internal_policy_completion_only"


def test_expired_worker_lease_requires_review_not_auto_replay():
    job = {"status": "running", "lease_until": "2026-01-01", "execution_authorised": False}
    result = recover_expired_lease(job, "2026-12-06")
    assert result["status"] == "needs_review"
    assert result["lease_token"] is None
