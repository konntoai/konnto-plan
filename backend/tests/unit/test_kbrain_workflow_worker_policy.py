from backend.kbrain_workflow_worker_policy import eligible_query, claim_update, validate_claimed_job


def test_claim_query_is_tenant_scoped_approved_queued_and_not_deleted():
    q = eligible_query("org-x", "2026-12-06T12:00:00Z")
    assert q["org_id"] == "org-x"
    assert q["status"] == "queued"
    assert q["deleted"] == {"$ne": True}
    assert q["approval"] == {"$ne": None}
    assert q["execution_authorised"] == {"$ne": True}
    assert q["next_run_at"] == {"$lte": "2026-12-06T12:00:00Z"}


def test_claim_update_sets_lease_and_keeps_execution_disabled():
    u = claim_update("lease-123", "now", "later")["$set"]
    assert u["status"] == "running"
    assert u["lease_token"] == "lease-123"
    assert u["lease_until"] == "later"
    assert u["execution_authorised"] is False
    assert u["worker_phase"] == "claim_only"


def test_claimed_work_only_allows_explicit_internal_action_types():
    job = {"status": "running", "lease_token": "l", "execution_authorised": False,
           "steps": [{"action_type": "summarise", "status": "queued"}]}
    assert validate_claimed_job(job) == (True, "safe_internal_only")


def test_claimed_work_fails_closed_on_payment_or_external_action():
    job = {"status": "running", "lease_token": "l", "execution_authorised": False,
           "steps": [{"action_type": "payment"}]}
    ok, reason = validate_claimed_job(job)
    assert not ok and reason.startswith("action_requires_connector")


def test_claimed_work_fails_closed_on_approval_flag_or_malformed_steps():
    job = {"status": "running", "lease_token": "l", "execution_authorised": False,
           "steps": [{"action_type": "internal_task", "approval_required": True}]}
    assert validate_claimed_job(job)[0] is False
    assert validate_claimed_job({"status": "running", "lease_token": "l", "steps": []})[0] is False
