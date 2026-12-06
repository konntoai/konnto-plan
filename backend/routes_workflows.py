"""Authenticated tenant-scoped workflow queue API; does not execute external actions."""
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from core import db, iso, new_id, get_ctx, has_scope, is_owner, audit
from kbrain_workflow_queue import build_workflow_job, approve_job

router = APIRouter(prefix="/api/kbrain/workflows", tags=["kbrain-workflows"])


def _can_manage(member: dict) -> bool:
    return is_owner(member) or has_scope(member, "team_work")


class WorkflowStepIn(BaseModel):
    title: str = Field(min_length=1, max_length=500)
    description: str = Field(default="", max_length=5000)
    action_type: str = Field(default="draft_or_internal", max_length=100)
    capability: Optional[str] = Field(default=None, max_length=200)
    approval_required: bool = False
    due_at: Optional[str] = None
    evidence_required: List[str] = Field(default_factory=list, max_length=30)


class WorkflowIn(BaseModel):
    title: str = Field(min_length=1, max_length=500)
    description: str = Field(default="", max_length=5000)
    steps: List[WorkflowStepIn] = Field(min_length=1, max_length=100)
    schedule_at: Optional[str] = None
    max_attempts: int = Field(default=3, ge=1, le=5)


@router.get("")
async def list_workflows(status: Optional[str] = None, limit: int = 50, ctx: dict = Depends(get_ctx)):
    member, org = ctx["member"], ctx["org"]
    query = {"org_id": org["org_id"], "deleted": {"$ne": True}}
    if status:
        query["status"] = status
    limit = max(1, min(int(limit), 100))
    if not _can_manage(member):
        query["$or"] = [{"created_by": member["member_id"]}, {"owner_id": member["member_id"]}, {"assigned_member_id": member["member_id"]}]
    rows = await db.kbrain_workflows.find(query, {"_id": 0}).sort("created_at", -1).to_list(limit)
    return {"workflows": rows, "count": len(rows)}


@router.post("")
async def create_workflow(body: WorkflowIn, ctx: dict = Depends(get_ctx)):
    member, org = ctx["member"], ctx["org"]
    if not _can_manage(member):
        raise HTTPException(403, "Owner or team-work authority is required to queue workflows.")
    payload = body.model_dump()
    record = build_workflow_job(payload, org["org_id"], member["member_id"], new_id("wf"), iso())
    await db.kbrain_workflows.insert_one(record)
    await audit(org["org_id"], member["member_id"], "kbrain_workflow_created", {"job_id": record["job_id"], "status": record["status"]})
    return {"ok": True, "workflow": record}


@router.post("/{job_id}/approve")
async def approve_workflow(job_id: str, ctx: dict = Depends(get_ctx)):
    member, org = ctx["member"], ctx["org"]
    if not is_owner(member) and not has_scope(member, "approve"):
        raise HTTPException(403, "Owner or approval scope is required.")
    query = {"job_id": job_id, "org_id": org["org_id"], "deleted": {"$ne": True}}
    job = await db.kbrain_workflows.find_one(query, {"_id": 0})
    if not job:
        raise HTTPException(404, "Workflow not found.")
    try:
        updated = approve_job(job, org["org_id"], member["member_id"], iso())
    except (ValueError, PermissionError) as exc:
        raise HTTPException(409, str(exc))
    result = await db.kbrain_workflows.update_one({**query, "status": "awaiting_approval"}, {"$set": updated})
    if result.modified_count != 1:
        raise HTTPException(409, "Workflow changed concurrently; reload and retry.")
    await audit(org["org_id"], member["member_id"], "kbrain_workflow_approved", {"job_id": job_id})
    return {"ok": True, "workflow": updated}
