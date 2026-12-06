import pytest
from backend.kbrain_workflow_worker_policy import claimable, claimed_record, interrupted_record, step_needs_review


def queued(**updates):
    return {"job_id": "wf1", "org_id": "org-a", "status": "queued", "execution_authorised": False,
            "steps": [{"title": "Draft internal report", "action_type": "draft_or_internal", "approval_required": False}],
            "approval": {"approved_by": "owner"}, "review_blockers": [], "missing_information": [],
            "connector_gaps": [], "next_run_at": "2026-01-01T00:00:00Z", "lease_until": None, **updates}


def test_claim_requires_approved_safe_tenant_job():
    assert claimable(queued(), "org-a", "2026-02-01T00:00:00Z")
    assert not claimable(queued(), "org-b", "2026-02-01T00:00:00Z")
    assert not claimable(queued(status="draft"), "org-a", "2026-02-01T00:00:00Z")
    assert not claimable(queued(approval={}), "org-a", "2026-02-01T00:00:00Z")


def test_claim_fails_closed_on_gaps_reserved_actions_or_approval_required():
    assert not claimable(queued(connector_gaps=["CRM unavailable"]), "org-a", "2026-02-01T00:00:00Z")
    assert not claimable(queued(steps=[{"action_type": "payment"}]), "org-a", "2026-02-01T00:00:00Z")
    assert not claimable(queued(steps=[{"action_type": "routine", "approval_required": True}]), "org-a", "2026-02-01T00:00:00Z")


def test_claim_fails_closed_before_schedule_or_during_active_lease():
    assert not claimable(queued(next_run_at="2027-01-01T00:00:00Z"), "org-a", "2026-02-01T00:00:00Z")
    assert not claimable(queued(lease_until="2027-01-01T00:00:00Z"), "org-a", "2026-02-01T00:00:00Z")


def test_claim_bookkeeping_keeps_execution_off_and_requires_token():
    claimed = claimed_record(queued(), "worker-1", "lease-abc", "2026-02-01T00:05:00Z", "now")
    assert claimed["status"] == "running"
    assert claimed["execution_authorised"] is False
    assert claimed["worker_mode"] == "bookkeeping_only"
    with pytest.raises(ValueError):
        claimed_record(queued(), "", "", "later", "now")


def test_interruption_and_step_review_require_current_lease():
    claimed = claimed_record(queued(), "worker-1", "lease-abc", "later", "now")
    interrupted = interrupted_record(claimed, "lease-abc", "later", "worker stopped")
    assert interrupted["status"] == "needs_review"
    assert interrupted["execution_authorised"] is False
    with pytest.raises(PermissionError):
        interrupted_record(claimed, "wrong-token", "later", "worker stopped")
    step = step_needs_review(claimed, "lease-abc", 0, "later", "no verified connector")
    assert step["steps"][0]["status"] == "needs_review"
    assert step["status"] == "needs_review"
    with pytest.raises(IndexError):
        step_needs_review(claimed, "lease-abc", 9, "later", "bad index")
