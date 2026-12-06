import pytest
from backend.kbrain_workflow_transitions import request_approval, approve_draft, cancel_draft


def draft(**updates):
    return {"org_id": "org-a", "status": "draft", "steps": [{"title": "Draft report", "action_type": "draft_or_internal"}],
            "missing_information": [], "connector_gaps": [], "execution_authorised": False, **updates}


def test_submit_draft_requires_correct_tenant_and_draft_state():
    with pytest.raises(PermissionError):
        request_approval(draft(), "org-b", "member", "now")
    with pytest.raises(ValueError):
        request_approval(draft(status="queued"), "org-a", "member", "now")
    assert request_approval(draft(), "org-a", "member", "now")["status"] == "awaiting_approval"


def test_approval_fails_closed_on_discovery_or_connector_gaps():
    submitted = request_approval(draft(connector_gaps=["CRM connector not verified"]), "org-a", "member", "now")
    with pytest.raises(ValueError, match="unresolved"):
        approve_draft(submitted, "org-a", "owner", "now")


def test_approval_cannot_authorise_reserved_actions():
    submitted = request_approval(draft(steps=[{"title": "Pay vendor", "action_type": "payment"}]), "org-a", "member", "now")
    with pytest.raises(ValueError, match="reserved"):
        approve_draft(submitted, "org-a", "owner", "now")


def test_approval_of_gap_free_routine_work_only_queues_not_executes():
    submitted = request_approval(draft(), "org-a", "member", "now")
    approved = approve_draft(submitted, "org-a", "owner", "later")
    assert approved["status"] == "queued"
    assert approved["execution_authorised"] is False
    assert approved["approval"]["approved_by"] == "owner"


def test_cancel_only_draft_or_awaiting_approval_and_keeps_execution_off():
    cancelled = cancel_draft(draft(), "org-a", "member", "now")
    assert cancelled["status"] == "cancelled"
    assert cancelled["execution_authorised"] is False
    with pytest.raises(ValueError):
        cancel_draft(draft(status="running"), "org-a", "member", "now")
