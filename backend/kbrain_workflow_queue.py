"""Durable workflow queue policy: schedules approved work, never executes actions."""
from __future__ import annotations
from typing import Any, Dict, Mapping

STATES = {"draft", "awaiting_approval", "queued", "running", "blocked", "needs_review", "completed", "cancelled"}
RESERVED = {"payment", "bank_account_change", "purchase_commitment", "contract_signature", "payroll_change", "price_policy_change", "data_export_sensitive", "delete_business_records", "legal_or_regulatory_submission"}


def build_workflow_job(payload: Mapping[str, Any], org_id: str, actor_id: str, job_id: str, now: str) -> Dict[str, Any]:
    if not org_id or not actor_id or not job_id:
        raise ValueError("org, actor and job identifiers required")
    title = str(payload.get("title", "")).strip()
    if not title:
        raise ValueError("workflow title required")
    steps = payload.get("steps", [])
    if not isinstance(steps, list) or not steps:
        raise ValueError("workflow requires at least one step")
    clean_steps = []
    needs_approval = False
    for index, raw in enumerate(steps):
        if not isinstance(raw, Mapping) or not str(raw.get("title", "")).strip():
            raise ValueError("each workflow step requires a title")
        step = dict(raw)
        action_type = str(step.get("action_type", "draft_or_internal")).strip().lower()
        approval = bool(step.get("approval_required", False)) or action_type in RESERVED
        needs_approval = needs_approval or approval
        step.update({"step_id": str(step.get("step_id") or f"step-{index+1}"), "action_type": action_type,
                     "approval_required": approval, "status": "blocked_on_approval" if approval else "queued"})
        clean_steps.append(step)
    requested = str(payload.get("requested_status", "queued"))
    status = "awaiting_approval" if needs_approval or requested != "queued" else "queued"
    return {"job_id": job_id, "org_id": org_id, "title": title, "description": str(payload.get("description", "")),
            "created_by": actor_id, "owner_id": str(payload.get("owner_id") or actor_id), "steps": clean_steps,
            "status": status, "approval_required": needs_approval, "approval": None,
            "schedule_at": str(payload.get("schedule_at") or now), "next_run_at": str(payload.get("schedule_at") or now),
            "attempts": 0, "max_attempts": min(max(int(payload.get("max_attempts", 3)), 1), 5),
            "lease_token": None, "lease_until": None, "last_error": None, "result_evidence": [],
            "created_at": now, "updated_at": now, "deleted": False,
            "execution_mode": "policy_gated_queue_no_external_side_effects"}


def approve_job(job: Mapping[str, Any], org_id: str, approver_id: str, now: str) -> Dict[str, Any]:
    if job.get("org_id") != org_id:
        raise PermissionError("cross-tenant workflow approval denied")
    if job.get("status") != "awaiting_approval":
        raise ValueError("workflow is not awaiting approval")
    return {**dict(job), "status": "queued", "approval": {"approved_by": approver_id, "approved_at": now},
            "next_run_at": now, "updated_at": now}


def claim_eligible(job: Mapping[str, Any], now: str) -> bool:
    return job.get("org_id") and job.get("deleted") is not True and job.get("status") == "queued" and job.get("next_run_at", "") <= now and not job.get("approval_required") or (job.get("status") == "queued" and job.get("approval") and job.get("next_run_at", "") <= now and job.get("deleted") is not True)


def mark_needs_review(job: Mapping[str, Any], reason: str, now: str) -> Dict[str, Any]:
    return {**dict(job), "status": "needs_review", "last_error": str(reason)[:500], "lease_token": None, "lease_until": None, "updated_at": now}
