import pytest
from backend.kbrain_business_profile_store import build_profile_document, profile_query, merge_profile_update


def test_profile_document_is_open_ended_and_tenant_scoped():
    doc = build_profile_document({"business_name": "Atelier", "industry": "fashion", "partner_roles": ["tailor", "pattern maker"], "systems": ["mail"], "owner_reviewed": True}, "org-a", "member-1", now="2026-12-06T00:00:00Z")
    assert doc["org_id"] == "org-a"
    assert doc["partner_roles"] == [{"name": "tailor"}, {"name": "pattern maker"}]
    assert doc["profile_status"] == "owner_reviewed"
    assert doc["deleted"] is False


def test_profile_query_always_scopes_org_and_non_deleted():
    assert profile_query("org-a") == {"org_id": "org-a", "deleted": {"$ne": True}}


def test_update_rejects_cross_tenant_record():
    with pytest.raises(PermissionError):
        merge_profile_update({"org_id": "org-b", "business_name": "Other", "industry": "other"}, {"business_name": "Changed"}, "org-a", "member-1")


def test_update_rejects_unexpected_fields():
    current = build_profile_document({"business_name": "Shop", "industry": "retail"}, "org-a", "member-1")
    with pytest.raises(ValueError):
        merge_profile_update(current, {"is_admin": True}, "org-a", "member-1")
