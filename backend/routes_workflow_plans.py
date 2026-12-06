"""Draft industry-neutral workflow plans using the authenticated tenant's live profile."""
from typing import Any, Dict, List
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from core import db, get_ctx, is_owner, has_scope
from kbrain_business_discovery import plan_adaptive_workflow, build_discovery_questions
from kbrain_tenant_operating_context import build_tenant_operating_context

router = APIRouter(prefix="/api/kbrain/workflow-plans", tags=["kbrain-workflow-plans"])


class PlanRequest(BaseModel):
    goal: str = Field(min_length=3, max_length=3000)
    context: str = Field(default="", max_length=5000)
    evidence_refs: List[str] = Field(default_factory=list, max_length=50)


@router.post("/draft")
async def draft_adaptive_plan(body: PlanRequest, ctx: dict = Depends(get_ctx)):
    member, org = ctx["member"], ctx["org"]
    if not (is_owner(member) or has_scope(member, "team_work")):
        raise HTTPException(403, "Owner or team-work authority is required to draft an organisation workflow.")
    org_id = org["org_id"]
    profile = await db.business_profiles.find_one({"org_id": org_id, "deleted": {"$ne": True}}, {"_id": 0}) or {}
    connectors = await db.tenant_connectors.find({"org_id": org_id, "deleted": {"$ne": True}}, {"_id": 0}).to_list(40)
    # Convert flexible persisted profile fields into planner slots without imposing an industry schema.
    planner_profile = {**profile,
        "roles": profile.get("roles", profile.get("departments", [])),
        "partners": profile.get("partners", profile.get("partner_roles", [])),
        "systems": profile.get("systems", []),
    }
    evidence = [{"source_ref": ref} for ref in body.evidence_refs]
    try:
        plan = plan_adaptive_workflow({"goal": body.goal, "description": body.context}, planner_profile, evidence)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    tenant_context = build_tenant_operating_context(profile, connectors, member, body.goal)
    plan["tenant_context_status"] = tenant_context["context_status"]
    plan["profile_reviewed"] = tenant_context["profile_reviewed"]
    plan["connector_readiness"] = [{"connector_id": c.get("connector_id"), "connection_state": c.get("connection_state", "not_configured"),
        "connection_verified": c.get("connection_verified") is True and c.get("connection_state") == "connected",
        "approved_capabilities": c.get("approved_capabilities", []),
        "ready_capabilities": sorted(set(c.get("capabilities", [])) & set(c.get("approved_capabilities", []))) if c.get("connection_verified") is True and c.get("connection_state") == "connected" else []}
        for c in connectors]
    plan["discovery_questions"] = build_discovery_questions(planner_profile)
    plan["missing_information"] = list(dict.fromkeys(plan.get("missing_information", []) + tenant_context["connector_gaps"]))
    plan["execution_authorised"] = False
    plan["owner_summary"] = "Draft workflow only. Connector records are capability context, not proof of permission to execute. No partner has been contacted and no external action was taken."
    return {"ok": True, "plan": plan}
