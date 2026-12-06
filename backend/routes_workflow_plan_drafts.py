"""Persist reviewed adaptive workflow drafts in the tenant queue; persistence never authorises execution."""
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from core import db, get_ctx, is_owner, has_scope, new_id, iso, audit

router = APIRouter(prefix="/api/kbrain/workflow-plans", tags=["kbrain-workflow-plans"])


class DraftStep(BaseModel):
    title: str = Field(min_length=1, max_length=500)
    description: str = Field(default="", max_length=5000)
    action_type: str = Field(default="draft_or_internal", max_length=100)
    capability: Optional[str] = Field(default=None, max_length=200)
    approval_required: bool = False
    evidence_required: List[str] = Field(default_factory=list, max_length=30)


class SavePlanRequest(BaseModel):
    title: str = Field(min_length=1, max_length=500)
    goal: str = Field(min_length=3, max_length=3000)
    steps: List[DraftStep] = Field(min_length=1, max_length=100)
    plan_source: str = Field(default="adaptive_planner", max_length=100)
    missing_information: List[str] = Field(default_factory=list, max_length=100)
    connector_gaps: List[str] = Field(default_factory=list, max_length=100)


@router.post("/save-draft")
async def save_workflow_plan_draft(body: SavePlanRequest, ctx: dict = Depends(get_ctx)):
    member, org = ctx["member"], ctx["org"]
    if not (is_owner(member) or has_scope(member, "team_work")):
        raise HTTPException(403, "Owner or team-work authority is required to save workflow drafts.")
    now = iso()
    record = {
        "job_id": new_id("wfplan"), "org_id": org["org_id"],
        "title": body.title.strip(), "description": body.goal.strip(),
        "created_by": member["member_id"], "owner_id": member["member_id"],
        "steps": [{**step.model_dump(), "step_id": f"step-{i+1}", "status": "draft"} for i, step in enumerate(body.steps)],
        "status": "draft", "approval_required": True, "approval": None,
        "plan_source": body.plan_source, "missing_information": body.missing_information,
        "connector_gaps": body.connector_gaps, "execution_authorised": False,
        "schedule_at": None, "next_run_at": None, "attempts": 0, "max_attempts": 3,
        "lease_token": None, "lease_until": None, "last_error": None, "result_evidence": [],
        "created_at": now, "updated_at": now, "deleted": False,
        "execution_mode": "persisted_draft_no_execution",
    }
    await db.kbrain_workflows.insert_one(record)
    await audit(org["org_id"], member["member_id"], "kbrain_workflow_plan_saved_as_draft", {"job_id": record["job_id"]})
    return {"ok": True, "workflow_draft": record, "execution_authorised": False}
