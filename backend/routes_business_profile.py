from typing import Any, Dict, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from core import db, iso, get_ctx, has_scope, is_owner, audit
from kbrain_business_profile_store import build_profile_document, profile_query, merge_profile_update

router = APIRouter(prefix="/api/business-profile", tags=["business-profile"])


def _can_edit(member: dict) -> bool:
    return is_owner(member) or has_scope(member, "team_work")


class BusinessProfileIn(BaseModel):
    business_name: str = Field(min_length=1, max_length=240)
    industry: str = Field(min_length=1, max_length=240)
    business_description: str = Field(default="", max_length=5000)
    departments: list[Any] = Field(default_factory=list, max_length=100)
    partner_roles: list[Any] = Field(default_factory=list, max_length=200)
    systems: list[Any] = Field(default_factory=list, max_length=100)
    communication_channels: list[Any] = Field(default_factory=list, max_length=100)
    custom_fields: Dict[str, Any] = Field(default_factory=dict)
    source_refs: list[str] = Field(default_factory=list, max_length=100)
    owner_reviewed: bool = False


@router.get("")
async def get_business_profile(ctx: dict = Depends(get_ctx)):
    org_id = ctx["org"]["org_id"]
    record = await db.business_profiles.find_one(profile_query(org_id), {"_id": 0})
    return {"profile": record, "exists": bool(record)}


@router.put("")
async def upsert_business_profile(body: BusinessProfileIn, ctx: dict = Depends(get_ctx)):
    member, org = ctx["member"], ctx["org"]
    if not _can_edit(member):
        raise HTTPException(403, "Owner or team-work authority is required to edit the business profile.")
    query = profile_query(org["org_id"])
    current = await db.business_profiles.find_one(query, {"_id": 0})
    payload = body.model_dump()
    try:
        record = merge_profile_update(current, payload, org["org_id"], member["member_id"], iso()) if current else build_profile_document(payload, org["org_id"], member["member_id"], now=iso())
    except (ValueError, PermissionError) as exc:
        raise HTTPException(400, str(exc))
    await db.business_profiles.update_one({"org_id": org["org_id"]}, {"$set": record}, upsert=True)
    await audit(org["org_id"], member["member_id"], "business_profile_updated", {"profile_id": record["profile_id"], "profile_status": record["profile_status"]})
    return {"ok": True, "profile": record}
