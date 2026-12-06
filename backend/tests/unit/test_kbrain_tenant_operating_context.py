from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from kbrain_tenant_operating_context import build_tenant_operating_context


def test_profile_is_open_ended_and_draft_status_is_not_overstated():
    profile = {"business_name": "Example", "industry": "hybrid", "profile_status": "draft",
               "partner_roles": [{"role": "custom specialist", "needs": ["quotes", "availability"]}],
               "custom_fields": {"seasonal_model": "project + retail"}}
    result = build_tenant_operating_context(profile, [], {"member_id": "m1"}, "need a workflow")
    assert "draft/unreviewed" in result["text"]
    assert "custom specialist" in result["text"]
    assert "seasonal_model" in result["text"]
    assert result["profile_reviewed"] is False


def test_declared_connector_is_not_treated_as_connected_or_authorised():
    connector = {"connector_id": "mail", "display_name": "Mail", "supported_roles": ["supplier outreach"],
                 "capabilities": ["send_email"], "connection_state": "pending_authorisation",
                 "connection_verified": False, "approved_capabilities": []}
    result = build_tenant_operating_context({}, [connector], {"member_id": "m1"})
    assert "connection verified=False" in result["text"]
    assert "ready capabilities=none" in result["text"]
    assert result["execution_ready_connector_ids"] == []


def test_only_verified_and_approved_capability_is_reported_ready():
    connector = {"connector_id": "mail", "capabilities": ["send_email", "read_inbox"],
                 "connection_state": "connected", "connection_verified": True,
                 "approved_capabilities": ["send_email"]}
    result = build_tenant_operating_context({}, [connector], {"member_id": "m1"})
    assert result["execution_ready_connector_ids"] == ["mail"]
    assert "['send_email']" in result["text"]


def test_brain_analysis_loads_org_profile_and_connectors_before_prompt():
    brain = (ROOT / "brain.py").read_text()
    assert 'db.business_profiles.find_one({"org_id": org_id' in brain
    assert 'db.tenant_connectors.find({"org_id": org_id' in brain
    assert "build_tenant_operating_context(profile, connectors, member, text)" in brain
    assert "business_context = (business_context or \"\") +" in brain
