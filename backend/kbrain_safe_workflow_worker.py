"""Safe queue worker primitives: claim internal-only jobs, persist step state, never call connectors."""
from __future__ import annotations
from datetime import datetime, timezone, timedelta
from typing import Any, Dict
from uuid import uuid4

from fastapi import APIRouter

router = APIRouter(prefix="/api/kbrain/workflow-worker", tags=["kbrain-workflow-worker"])
SAFE_ACTIONS = {"draft_or_internal", "internal_check", "summarise", "classify", "prepare_brief", "verify_evidence"}
RESERVED_ACTIONS = {"payment", "bank_account_change", "purchase_commitment", "contract_signature", "payroll_change", "price_policy_change", "data_export_sensitive", "delete_business_records", "legal_or_regulatory_submission"}


def _utcnow():
    return datetime.now(timezone.utc)


def _iso(value):
    return value.isoformat()


def claim_filter(now_iso: str):
    return {"status": "queued", "deleted": {"$ne": True}, "execution_authorised": False,
            "approval": {"$ne": None}, "next_run_at": {"$lte": now_iso},
            "worker_claim": {"$in": [None, ""]}}


def prepare_claim(job: Dict[str, Any], now: datetime, lease_seconds: int = 120) -> Dict[str, Any]:
    if not job.get("org_id") or job.get("deleted") is True or job.get("status") != "queued":
        raise ValueError("job is not eligible for worker claim")
    if not job.get("approval") or job.get("execution_authorised") is not False:
        raise ValueError("workflow must be explicitly approved and execution must remain disabled")
    if any(str(step.get("action_type", "")).lower() not in SAFE_ACTIONS for step in job.get("steps", [])):
        raise ValueError("workflow contains non-internal action types; worker fails closed")
    if any(step.get("approval_required") for step in job.get("steps", [])):
        raise ValueError("step-level approval remains unresolved")
    token = str(uuid4())
    return {**job, "status": "running", "worker_claim": token, "lease_token": token,
            "lease_until": _iso(now + timedelta(seconds=lease_seconds)), "worker_started_at": _iso(now),
            "step_cursor": int(job.get("step_cursor", 0)), "updated_at": _iso(now),
            "execution_authorised": False, "execution_mode": "internal_only_no_external_effects"}


def advance_internal_step(job: Dict[str, Any], claim_token: str, result: Dict[str, Any], now: datetime) -> Dict[str, Any]:
    if job.get("status") != "running" or job.get("worker_claim") != claim_token:
        raise PermissionError("worker claim lost or stale")
    cursor = int(job.get("step_cursor", 0))
    steps = list(job.get("steps", []))
    if cursor >= len(steps):
        raise ValueError("no remaining step")
    step = dict(steps[cursor])
    step.update({"status": "completed", "completed_at": _iso(now), "internal_result": result})
    steps[cursor] = step
    next_cursor = cursor + 1
    complete = next_cursor >= len(steps)
    return {**job, "steps": steps, "step_cursor": next_cursor,
            "status": "completed" if complete else "running",
            "worker_claim": None if complete else claim_token,
            "lease_token": None if complete else job.get("lease_token"),
            "lease_until": None if complete else job.get("lease_until"),
            "completed_at": _iso(now) if complete else None, "updated_at": _iso(now),
            "execution_authorised": False}


def interrupt_claim(job: Dict[str, Any], claim_token: str, reason: str, now: datetime) -> Dict[str, Any]:
    if job.get("status") != "running" or job.get("worker_claim") != claim_token:
        raise PermissionError("worker claim lost or stale")
    return {**job, "status": "needs_review", "worker_claim": None, "lease_token": None, "lease_until": None,
            "last_error": str(reason)[:500], "updated_at": _iso(now), "execution_authorised": False}


def eligible_internal_job(job: Dict[str, Any]) -> bool:
    return bool(job.get("org_id") and job.get("status") == "queued" and job.get("approval") and
                job.get("execution_authorised") is False and job.get("deleted") is not True and
                all(str(step.get("action_type", "")).lower() in SAFE_ACTIONS and not step.get("approval_required")
                    for step in job.get("steps", [])))
