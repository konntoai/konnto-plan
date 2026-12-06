"""Explicit, guarded workflow transitions; drafts cannot be approved or claimed accidentally."""
from __future__ import annotations
from typing import Any, Dict, Mapping

DRAFT = "draft"
AWAITING = "awaiting_approval"
QUEUED = "queued"
CANCELLED = "cancelled"
RESERVED_ACTIONS = {"payment", "bank_account_change", "purchase_commitment", "contract_signature",
                    "payroll_change", "price_policy_change", "data_export_sensitive",
                    "delete_business_records", "legal_or_regulatory_submission"}


def request_approval(job: Mapping[str, Any], org_id: str, actor_id: str, now: str) -> Dict[str, Any]:
    if job.get("org_id") != org_id:
        raise PermissionError("cross-tenant workflow transition denied")
    if job.get("status") != DRAFT:
        raise ValueError("only a draft can be submitted for approval")
    if not job.get("steps"):
        raise ValueError("workflow must contain at least one step")
    missing = job.get("missing_information", [])
    gaps = job.get("connector_gaps", [])
    # The owner can review a plan with known gaps, but those gaps stay explicit and block execution.
    return {**dict(job), "status": AWAITING, "submitted_by": actor_id, "submitted_at": now,
            "approval": None, "execution_authorised": False, "updated_at": now,
            "review_blockers": list(dict.fromkeys(list(missing) + list(gaps)))}


def approve_draft(job: Mapping[str, Any], org_id: str, approver_id: str, now: str) -> Dict[str, Any]:
    if job.get("org_id") != org_id:
        raise PermissionError("cross-tenant workflow approval denied")
    if job.get("status") != AWAITING:
        raise ValueError("workflow is not awaiting approval")
    blockers = job.get("review_blockers", [])
    if blockers:
        raise ValueError("workflow has unresolved discovery or connector gaps; resolve or explicitly disposition them first")
    if any(str(step.get("action_type", "")).lower() in RESERVED_ACTIONS for step in job.get("steps", [])):
        raise ValueError("reserved actions require their separate action-specific approval flow")
    # Approval only promotes a safe internal/routine workflow to queue eligibility.
    return {**dict(job), "status": QUEUED, "approval": {"approved_by": approver_id, "approved_at": now},
            "execution_authorised": False, "next_run_at": now, "updated_at": now}


def cancel_draft(job: Mapping[str, Any], org_id: str, actor_id: str, now: str) -> Dict[str, Any]:
    if job.get("org_id") != org_id:
        raise PermissionError("cross-tenant workflow cancellation denied")
    if job.get("status") not in {DRAFT, AWAITING}:
        raise ValueError("only an unqueued draft or approval request can be cancelled")
    return {**dict(job), "status": CANCELLED, "cancelled_by": actor_id, "cancelled_at": now,
            "execution_authorised": False, "lease_token": None, "lease_until": None, "updated_at": now}
