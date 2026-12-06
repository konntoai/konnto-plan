import pytest
from backend.kbrain_workflow_queue import build_workflow_job, approve_job, claim_eligible, mark_needs_review


def job(payload=None):
    return build_workflow_job(payload or {"title": "Send weekly status", "steps": [{"title": "Draft update"}]}, "org-a", "member-a", "job-a", "2026-12-06T00:00:00Z")


def test_routine_job_is_queued_but_queue_does_not_execute():
    record = job()
    assert record["status"] == "queued"
    assert record["execution_mode"] == "policy_gated_queue_no_external_side_effects"
    assert claim_eligible(record, "2026-12-06T00:01:00Z")


def test_reserved_action_requires_owner_approval_before_queueing():
    record = job({"title": "Pay supplier", "steps": [{"title": "Make payment", "action_type": "payment"}]})
    assert record["status"] == "awaiting_approval"
    assert not claim_eligible(record, "2026-12-07T00:00:00Z")
    approved = approve_job(record, "org-a", "owner-1", "2026-12-06T01:00:00Z")
    assert approved["status"] == "queued"
    assert approved["approval"]["approved_by"] == "owner-1"


def test_approval_rejects_cross_tenant_and_wrong_state():
    with pytest.raises(PermissionError):
        approve_job(job(), "org-b", "owner-1", "now")
    with pytest.raises(ValueError):
        approve_job(job(), "org-a", "owner-1", "now")


def test_schedule_blocks_until_due_and_deleted_job_never_eligible():
    record = job({"title": "Scheduled", "schedule_at": "2026-12-07T00:00:00Z", "steps": [{"title": "Check inbox"}]})
    assert not claim_eligible(record, "2026-12-06T23:00:00Z")
    record["deleted"] = True
    assert not claim_eligible(record, "2026-12-08T00:00:00Z")


def test_needs_review_quarantines_job():
    record = mark_needs_review(job(), "uncertain external side effect", "now")
    assert record["status"] == "needs_review"
    assert record["lease_token"] is None


def test_missing_title_or_steps_rejected():
    with pytest.raises(ValueError):
        job({"title": "", "steps": [{"title": "Step"}]})
    with pytest.raises(ValueError):
        job({"title": "No steps", "steps": []})
