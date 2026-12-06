from datetime import datetime, timezone, timedelta
import pytest
from backend.kbrain_safe_workflow_worker import prepare_claim, advance_internal_step, interrupt_claim, eligible_internal_job, claim_filter

NOW = datetime(2026, 12, 6, tzinfo=timezone.utc)


def job(**updates):
    return {"job_id": "wf1", "org_id": "org1", "status": "queued", "deleted": False,
            "approval": {"approved_by": "owner"}, "execution_authorised": False,
            "steps": [{"title": "Create internal brief", "action_type": "prepare_brief", "approval_required": False}],
            "step_cursor": 0, **updates}


def test_worker_only_claims_approved_internal_jobs_and_never_authorises_execution():
    claimed = prepare_claim(job(), NOW)
    assert claimed["status"] == "running"
    assert claimed["worker_claim"]
    assert claimed["execution_authorised"] is False


@pytest.mark.parametrize("action", ["payment", "purchase_commitment", "contract_signature", "delete_business_records", "send_external_message"])
def test_non_internal_actions_fail_closed(action):
    with pytest.raises(ValueError):
        prepare_claim(job(steps=[{"title": "External action", "action_type": action}]), NOW)


def test_missing_approval_or_execution_flag_fails_closed():
    with pytest.raises(ValueError):
        prepare_claim(job(approval=None), NOW)
    with pytest.raises(ValueError):
        prepare_claim(job(execution_authorised=True), NOW)


def test_step_progress_requires_current_claim_and_completes_internal_only():
    claimed = prepare_claim(job(), NOW)
    result = advance_internal_step(claimed, claimed["worker_claim"], {"summary": "Prepared"}, NOW)
    assert result["status"] == "completed"
    assert result["steps"][0]["status"] == "completed"
    assert result["execution_authorised"] is False
    with pytest.raises(PermissionError):
        advance_internal_step(claimed, "stale-token", {}, NOW)


def test_interruption_goes_to_needs_review_not_auto_retry():
    claimed = prepare_claim(job(), NOW)
    stopped = interrupt_claim(claimed, claimed["worker_claim"], "worker interruption", NOW)
    assert stopped["status"] == "needs_review"
    assert stopped["worker_claim"] is None
    assert stopped["execution_authorised"] is False


def test_eligibility_and_claim_filter_require_approval_and_internal_steps():
    assert eligible_internal_job(job())
    assert claim_filter(NOW.isoformat())["execution_authorised"] is False
    assert not eligible_internal_job(job(approval=None))
