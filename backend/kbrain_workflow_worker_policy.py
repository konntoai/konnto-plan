"""Safe queue claiming primitives. Claiming is durable; execution is intentionally not provided here."""
from __future__ import annotations
from typing import Any, Mapping

SAFE_INTERNAL_ACTIONS = {"draft_or_internal", "prepare_brief", "summarise", "analyze", "internal_task"}


def eligible_query(org_id: str, now: str) -> dict:
    return {
        "org_id": org_id,
        "deleted": {"$ne": True},
        "status": "queued",
        "next_run_at": {"$lte": now},
        "approval": {"$ne": None},
        "execution_authorised": {"$ne": True},
        "lease_token": None,
    }


def claim_update(token: str, now: str, lease_until: str) -> dict:
    return {"$set": {"status": "running", "lease_token": token, "lease_until": lease_until,
                     "claimed_at": now, "updated_at": now, "worker_phase": "claim_only",
                     "execution_authorised": False}}


def validate_claimed_job(job: Mapping[str, Any]) -> tuple[bool, str]:
    if job.get("status") != "running" or not job.get("lease_token"):
        return False, "claim_missing_or_stale"
    if job.get("execution_authorised") is True:
        return False, "unexpected_execution_authorisation"
    steps = job.get("steps")
    if not isinstance(steps, list) or not steps:
        return False, "no_steps"
    for step in steps:
        if not isinstance(step, Mapping):
            return False, "malformed_step"
        kind = str(step.get("action_type", "draft_or_internal")).strip().lower()
        if kind not in SAFE_INTERNAL_ACTIONS:
            return False, "action_requires_connector_or_special_approval:" + kind
        if step.get("approval_required") is True or step.get("status") == "blocked_on_approval":
            return False, "step_approval_required"
    return True, "safe_internal_only"
