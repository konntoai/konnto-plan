"""Tenant-scoped persisted draft lifecycle endpoints. These endpoints never execute workflow steps."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from core import db, get_ctx, is_owner, has_scope, iso, audit
from backend.kbrain_workflow_transitions import request_approval, approve_draft, cancel_draft

router = APIRouter(prefix="/api/kbrain/workflow-plans", tags=["kbrain-workflow-plans"])


class TransitionRequest(BaseModel):
    job_id: str = Field(min_length=1, max_length=200)


def _can_manage(member):
    return is_owner(member) or has_scope(member, "team_work")


async def _get_tenant_draft(job_id: str, org_id: str):
    record = await db.kbrain_workflows.find_one({"job_id": job_id, "org_id": org_id, "deleted": {"$ne": True}})
    if not record:
        raise HTTPException(404, "Workflow draft not found.")
    return record


@router.get("/drafts")
async def list_workflow_drafts(ctx: dict = Depends(get_ctx)):
    member, org = ctx["member"], ctx["org"]
    if not _can_manage(member):
        raise HTTPException(403, "Owner or team-work authority is required.")
    cursor = db.kbrain_workflows.find({"org_id": org["org_id"], "status": {"$in": ["draft", "awaiting_approval", "queued", "cancelled"]}, "deleted": {"$ne": True}}).sort("updated_at", -1).limit(100)
    items = []
    async for row in cursor:
        row.pop("_id", None)
        items.append(row)
    return {"ok": True, "items": items}


@router.post("/submit-for-approval")
async def submit_workflow_draft(body: TransitionRequest, ctx: dict = Depends(get_ctx)):
    member, org = ctx["member"], ctx["org"]
    if not _can_manage(member):
        raise HTTPException(403, "Owner or team-work authority is required.")
    record = await _get_tenant_draft(body.job_id, org["org_id"])
    try:
        updated = request_approval(record, org["org_id"], member["member_id"], iso())
    except (ValueError, PermissionError) as exc:
        raise HTTPException(409, str(exc))
    updated.pop("_id", None)
    result = await db.kbrain_workflows.replace_one({"job_id": body.job_id, "org_id": org["org_id"], "status": "draft"}, updated)
    if result.modified_count != 1:
        raise HTTPException(409, "Workflow changed concurrently; reload before retrying.")
    await audit(org["org_id"], member["member_id"], "kbrain_workflow_submitted_for_approval", {"job_id": body.job_id})
    return {"ok": True, "workflow": updated, "execution_authorised": False}


@router.post("/approve")
async def approve_workflow_draft(body: TransitionRequest, ctx: dict = Depends(get_ctx)):
    member, org = ctx["member"], ctx["org"]
    if not is_owner(member):
        raise HTTPException(403, "Only the business owner can approve workflow drafts.")
    record = await _get_tenant_draft(body.job_id, org["org_id"])
    try:
        updated = approve_draft(record, org["org_id"], member["member_id"], iso())
    except (ValueError, PermissionError) as exc:
        raise HTTPException(409, str(exc))
    updated.pop("_id", None)
    result = await db.kbrain_workflows.replace_one({"job_id": body.job_id, "org_id": org["org_id"], "status": "awaiting_approval"}, updated)
    if result.modified_count != 1:
        raise HTTPException(409, "Workflow changed concurrently; reload before retrying.")
    await audit(org["org_id"], member["member_id"], "kbrain_workflow_approved_for_queue", {"job_id": body.job_id})
    return {"ok": True, "workflow": updated, "execution_authorised": False}


@router.post("/cancel")
async def cancel_workflow_draft(body: TransitionRequest, ctx: dict = Depends(get_ctx)):
    member, org = ctx["member"], ctx["org"]
    if not _can_manage(member):
        raise HTTPException(403, "Owner or team-work authority is required.")
    record = await _get_tenant_draft(body.job_id, org["org_id"])
    try:
        updated = cancel_draft(record, org["org_id"], member["member_id"], iso())
    except (ValueError, PermissionError) as exc:
        raise HTTPException(409, str(exc))
    updated.pop("_id", None)
    result = await db.kbrain_workflows.replace_one({"job_id": body.job_id, "org_id": org["org_id"], "status": record["status"]}, updated)
    if result.modified_count != 1:
        raise HTTPException(409, "Workflow changed concurrently; reload before retrying.")
    await audit(org["org_id"], member["member_id"], "kbrain_workflow_cancelled", {"job_id": body.job_id})
    return {"ok": True, "workflow": updated, "execution_authorised": False}
