"""Tenant-scoped connector catalog and connection state policy.

Catalog metadata describes capabilities only; it never proves a live authenticated
connection. Tenant configuration, permissions and credential state remain distinct.
"""
from __future__ import annotations
from typing import Any, Dict, Mapping, List

CONNECTION_STATES = {"not_configured", "pending_authorisation", "connected", "paused", "error", "revoked"}


def validate_catalog_entry(entry: Mapping[str, Any]) -> Dict[str, Any]:
    connector_id = str(entry.get("connector_id", "")).strip()
    if not connector_id:
        raise ValueError("connector_id is required")
    capabilities = entry.get("capabilities", [])
    roles = entry.get("supported_roles", [])
    if not isinstance(capabilities, list) or not all(isinstance(x, str) and x.strip() for x in capabilities):
        raise ValueError("capabilities must be a list of non-empty strings")
    if not isinstance(roles, list) or not all(isinstance(x, str) and x.strip() for x in roles):
        raise ValueError("supported_roles must be a list of non-empty strings")
    return {"connector_id": connector_id, "display_name": str(entry.get("display_name", connector_id)).strip(),
            "provider": str(entry.get("provider", "unspecified")).strip(), "capabilities": sorted(set(capabilities)),
            "supported_roles": sorted(set(roles)), "channels": list(entry.get("channels", [])) if isinstance(entry.get("channels", []), list) else [],
            "catalog_status": "declared_capability_metadata", "connection_verified": False}


def build_tenant_connector(entry: Mapping[str, Any], org_id: str, actor_member_id: str, now: str = "") -> Dict[str, Any]:
    if not org_id or not actor_member_id:
        raise ValueError("org_id and actor_member_id are required")
    catalog = validate_catalog_entry(entry)
    state = str(entry.get("connection_state", "not_configured"))
    if state not in CONNECTION_STATES:
        raise ValueError("unsupported connection_state")
    # Connected is only accepted when a verifier supplied a dated verification record.
    verification = entry.get("verification")
    verified = state == "connected" and isinstance(verification, Mapping) and bool(verification.get("verified_at")) and bool(verification.get("method"))
    if state == "connected" and not verified:
        state = "pending_authorisation"
    permissions = entry.get("approved_capabilities", [])
    if not isinstance(permissions, list) or not all(isinstance(x, str) for x in permissions):
        raise ValueError("approved_capabilities must be a list")
    return {**catalog, "org_id": org_id, "connection_state": state,
            "connection_verified": verified, "verification": dict(verification) if verified else None,
            "approved_capabilities": sorted(set(permissions)), "credential_reference": None,
            "credentials_present": False, "updated_by": actor_member_id, "updated_at": now,
            "deleted": False, "requires_owner_approval_to_connect": True}


def connector_query(org_id: str) -> Dict[str, Any]:
    if not org_id:
        raise ValueError("org_id is required")
    return {"org_id": org_id, "deleted": {"$ne": True}}


def capability_match(required: List[str], connector: Mapping[str, Any]) -> Dict[str, Any]:
    declared = set(connector.get("capabilities", []))
    missing = sorted(set(required) - declared)
    return {"connector_id": connector.get("connector_id"), "capability_match": not missing,
            "missing_capabilities": missing, "connection_state": connector.get("connection_state", "not_configured"),
            "connection_verified": connector.get("connection_verified") is True,
            "execution_ready": not missing and connector.get("connection_verified") is True and set(required).issubset(set(connector.get("approved_capabilities", [])))}
