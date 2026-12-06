"""Fail-closed workflow worker claim and step-result policy.

This foundation permits atomic claim bookkeeping only. It deliberately does not
invoke connectors, send messages, or perform external business actions.
"""
from __future__ import annotations
from typing import Any, Dict, Mapping

CLAIMABLE = {"queued"}
TERMINAL = {"completed", "failed", "cancelled", "needs_review", "verified", "disputed"}


def claimable(job: Mapping[str, Any], org_id: str, now: str) -> bool:
    if job.get("org_id") != org_id:
        return False
    if job.get("status") not in CLAIMABLE:
        return False
    if job.get("execution_authorised") is not False:
        return False
    if job.get("review_blockers") or job.get("missing_information") or job.get("connector_gaps"):
        return False
    if job.get("next_run_at") and job["next_run_at"] > now:
        return False
    if job.get("lease_until") and job["lease_until"] > now:
        return False
    if job.get("approval", {}).get("approved_by") is None:
        return False
    if any(step.get("approval_required") or step.get("action_type", "").lower() in {
        "payment", "bank_account_change", "purchase_commitment", "contract_signature",
        "payroll_change", "price_policy_change", "data_export_sensitive",
        "delete_business_records", "legal_or_regulatory_submission"
    } for step in job.get("steps", [])):
        return False
    return bool(job.get("steps"))


def claimed_record(job: Mapping[str, Any], worker_id: str, token: str, lease_until: str, now: str) -> Dict[str, Any]:
    """Return claim bookkeeping only; caller must use atomic DB predicate to persist."""
    if not worker_id or not token:
        raise ValueError("worker identity and unique lease token are required")
    if job.get("status") != "queued" or job.get("execution_authorised") is not False:
        raise ValueError("job is not safe for worker claim")
    return {**dict(job), "status": "running", "lease_token": token, "lease_owner": worker_id,
            "lease_until": lease_until, "claimed_at": now, "updated_at": now,
            "execution_authorised": False, "worker_mode": "bookkeeping_only"}


def interrupted_record(job: Mapping[str, Any], token: str, now: str, reason: str) -> Dict[str, Any]:
    if job.get("lease_token") != token:
        raise PermissionError("lease token mismatch; worker cannot update this job")
    if job.get("status") != "running":
        raise ValueError("only running jobs can be marked interrupted")
    return {**dict(job), "status": "needs_review", "lease_token": None, "lease_owner": None,
            "lease_until": None, "interruption_reason": reason[:1000], "interrupted_at": now,
            "updated_at": now, "execution_authorised": False}


def step_needs_review(job: Mapping[str, Any], token: str, step_index: int, now: str, reason: str) -> Dict[str, Any]:
    if job.get("lease_token") != token:
        raise PermissionError("lease token mismatch; worker cannot update this job")
    steps = list(job.get("steps", []))
    if step_index < 0 or step_index >= len(steps):
        raise IndexError("step index out of range")
    steps[step_index] = {**steps[step_index], "status": "needs_review",
                         "result": None, "reason": reason[:1000], "updated_at": now}
    return {**dict(job), "steps": steps, "status": "needs_review", "lease_token": None,
            "lease_owner": None, "lease_until": None, "updated_at": now,
            "execution_authorised": False}
