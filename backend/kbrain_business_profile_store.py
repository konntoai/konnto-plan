"""Tenant-scoped persistent business profile helpers for K-BRAIN."""
from __future__ import annotations
from typing import Any, Dict, Mapping, Optional
from kbrain_business_adaptive import normalise_business_profile

PROFILE_SCHEMA_VERSION = 1


def build_profile_document(profile: Mapping[str, Any], org_id: str, actor_member_id: str, existing: Optional[Mapping[str, Any]] = None, now: str = "") -> Dict[str, Any]:
    if not org_id or not actor_member_id:
        raise ValueError("org_id and actor_member_id are required")
    cleaned = normalise_business_profile(profile)
    existing = existing or {}
    return {
        "profile_id": str(existing.get("profile_id") or f"business-profile:{org_id}"),
        "org_id": org_id, "schema_version": PROFILE_SCHEMA_VERSION,
        "business_name": cleaned["business_name"], "industry": cleaned["industry"],
        "business_description": cleaned["business_description"], "departments": cleaned["departments"],
        "partner_roles": cleaned["partner_roles"], "systems": cleaned["systems"],
        "communication_channels": cleaned["communication_channels"], "custom_fields": cleaned["custom_fields"],
        "updated_by": actor_member_id, "updated_at": now, "deleted": False,
        "profile_status": "owner_reviewed" if profile.get("owner_reviewed") is True else "draft_or_unreviewed",
        "source_refs": [str(ref) for ref in profile.get("source_refs", []) if str(ref).strip()] if isinstance(profile.get("source_refs", []), list) else [],
    }


def profile_query(org_id: str) -> Dict[str, Any]:
    if not org_id:
        raise ValueError("org_id is required")
    return {"org_id": org_id, "deleted": {"$ne": True}}


def merge_profile_update(current: Mapping[str, Any], patch: Mapping[str, Any], org_id: str, actor_member_id: str, now: str = "") -> Dict[str, Any]:
    if current.get("org_id") != org_id:
        raise PermissionError("cross-tenant business profile update denied")
    allowed = {"business_name", "industry", "business_description", "departments", "partner_roles", "systems", "communication_channels", "custom_fields", "source_refs", "owner_reviewed"}
    unknown = set(patch) - allowed
    if unknown:
        raise ValueError(f"unsupported profile fields: {sorted(unknown)}")
    merged = {key: current.get(key) for key in allowed if key in current}
    merged.update(patch)
    return build_profile_document(merged, org_id, actor_member_id, existing=current, now=now)
