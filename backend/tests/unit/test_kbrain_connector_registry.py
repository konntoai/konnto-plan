import pytest
from backend.kbrain_connector_registry import validate_catalog_entry, build_tenant_connector, connector_query, capability_match


def test_catalog_is_open_ended_and_does_not_claim_connection():
    item = validate_catalog_entry({"connector_id": "tailor-mail", "supported_roles": ["tailor"], "capabilities": ["send_quote_request", "receive_quote"]})
    assert item["catalog_status"] == "declared_capability_metadata"
    assert item["connection_verified"] is False


def test_connected_state_without_verification_is_downgraded():
    item = build_tenant_connector({"connector_id": "mail", "capabilities": ["send"], "supported_roles": ["supplier"], "connection_state": "connected"}, "org-a", "owner")
    assert item["connection_state"] == "pending_authorisation"
    assert item["connection_verified"] is False
    assert item["credentials_present"] is False


def test_verified_connection_still_needs_approved_capability():
    item = build_tenant_connector({"connector_id": "mail", "capabilities": ["send", "read"], "supported_roles": [], "connection_state": "connected", "verification": {"verified_at": "2026-12-06T00:00:00Z", "method": "oauth_callback"}, "approved_capabilities": ["read"]}, "org-a", "owner")
    result = capability_match(["send"], item)
    assert item["connection_verified"] is True
    assert result["execution_ready"] is False


def test_query_requires_org_and_excludes_deleted():
    assert connector_query("org-a") == {"org_id": "org-a", "deleted": {"$ne": True}}


def test_invalid_catalog_rejected():
    with pytest.raises(ValueError):
        validate_catalog_entry({"supported_roles": [], "capabilities": []})
