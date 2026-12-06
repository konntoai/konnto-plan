"""Fail-closed durable workflow worker primitives.

This module only claims queue records and advances explicitly internal/draft steps.
It does not invoke connectors, send messages, purchase, pay, or perform external side effects.
"""
from __future__ import annotations
from typing import Any, Dict, Mapping, Optional
from uuid import uuid4

SAFE_INTERNAL = {"draft_or_internal", "prepare_brief", "summarise_evidence", "check_status", "create_internal_task"}
RESERVED = {"payment", "bank_account_change", "purchase_commitment", "contract_signature",
            "payroll_change", "price_policy_change", "data_export_sensitive",
            "delete_business_records", "legal_or_regulatory_submission"}


def claim_query(now: str) -> Dict[str, Any]:
    return {"deleted": {"$ne": True}, "status": "queued", "next_run_at": {"$lte": now},
            "approval": {"$ne": None}, "execution_authorised": False}


def claim_update(worker_id: str, now: str, lease_until: str) -> Dict[str, Any]:
    token = str(uuid4())
    return {"$set": {"status": "running", "worker_id": worker_id, "lease_token": token,
                     "lease_until": lease_until, "claimed_at": now, "updated_at": now,
                     "execution_authorised": False}, "$inc": {"attempts": 1}}


def classify_step(step: Mapping[str, Any]) -> str:
    kind = str(step.get("action_type", "draft_or_internal")).strip().lower()
    if kind in RESERVED or step.get("approval_required"):
        return "needs_review"
    if kind not in SAFE_INTERNAL:
        return "needs_review"
    if step.get("capability") and not step.get("capability_verified"):
        return "blocked"
    return "internal_only"


def advance_step(job: Mapping[str, Any], step_index: int, worker_id: str, lease_token: str,
                 now: str, evidence: Optional[Mapping[str, Any]] = None) -> Dict[str, Any]:
    if job.get("status") != "running" or job.get("worker_id") != worker_id or job.get("lease_token") != lease_token:
        raise PermissionError("worker lease ownership required")
    steps = list(job.get("steps", []))
    if step_index < 0 or step_index >= len(steps):
        raise ValueError("invalid workflow step index")
    step = dict(steps[step_index])
    outcome = classify_step(step)
    if outcome == "needs_review":
        step["status"] = "needs_review"
        step["review_reason"] = "Action is not in the safe internal worker allowlist or requires separate approval."
        steps[step_index] = step
        return {**dict(job), "steps": steps, "status": "needs_review", "execution_authorised": False,
                "lease_token": None, "lease_until": None, "updated_at": now}
    if outcome == "blocked":
        step["status"] = "blocked"
        step["blocked_reason"] = "Required capability is not verified as available."
        steps[step_index] = step
        return {**dict(job), "steps": steps, "status": "blocked", "execution_authorised": False,
                "lease_token": None, "lease_until": None, "updated_at": now}
    step["status"] = "completed"
    step["completed_at"] = now
    step["verification"] = "internal_policy_completion_only"
    if evidence:
        # Evidence is attached as submitted metadata, not represented as independently verified truth.
        step["reported_evidence"] = dict(evidence)
    steps[step_index] = step
    done = all(str(s.get("status", "")).lower() == "completed" for s in steps)
    return {**dict(job), "steps": steps, "status": "completed" if done else "running",
            "execution_authorised": False, "lease_token": None if done else lease_token,
            "lease_until": None if done else job.get("lease_until"), "updated_at": now}


def recover_expired_lease(job: Mapping[str, Any], now: str) -> Dict[str, Any]:
    if job.get("status") != "running" or not job.get("lease_until") or job["lease_until"] > now:
        raise ValueError("workflow lease is not expired")
    # Never replay uncertain work automatically. A human must inspect the interrupted record.
    return {**dict(job), "status": "needs_review", "last_error": "Worker lease expired; inspect before resuming.",
            "lease_token": None, "lease_until": None, "execution_authorised": False, "updated_at": now}
