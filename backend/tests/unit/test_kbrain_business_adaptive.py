import pytest
from backend.kbrain_business_adaptive import (
    normalise_business_profile, validate_workflow, connector_requirements, safe_external_event,
)

@pytest.mark.parametrize("industry,partner", [
    ("clothing retail", "tailor"),
    ("construction", "subcontractor"),
    ("restaurant", "food distributor"),
    ("software services", "cloud provider"),
    ("custom / hybrid business", "specialist partner"),
])
def test_profile_accepts_any_industry_and_partner_role(industry, partner):
    profile = normalise_business_profile({
        "business_name": "Example Co", "industry": industry,
        "departments": ["sales", "operations"], "partner_roles": [partner],
        "systems": ["accounting platform"], "communication_channels": ["email", "messaging"],
    })
    assert profile["industry"] == industry
    assert profile["partner_roles"][0]["name"] == partner


def test_workflow_stages_and_external_dependencies_are_user_defined():
    workflow = validate_workflow({
        "title": "Custom fulfilment", "automation_mode": "execute_with_approval",
        "stages": [{"name": "Find artisan", "action_type": "send_enquiry"},
                   {"name": "Approve quote", "action_type": "purchase_commitment"}],
        "external_dependencies": [{"name": "local artisan", "connection_type": "email_or_chat"}],
    })
    assert workflow["stages"][0]["approval_required"] is False
    assert workflow["stages"][1]["approval_required"] is True
    assert connector_requirements(workflow["external_dependencies"])[0]["status"] == "not_connected"


def test_reserved_action_cannot_be_made_unapproved_by_profile():
    workflow = validate_workflow({"title": "Pay invoice", "stages": [
        {"name": "Pay", "action_type": "payment", "approval_required": False}
    ]})
    assert workflow["stages"][0]["approval_required"] is True


def test_external_event_is_untrusted_and_cannot_grant_authority():
    event = safe_external_event({"source_ref": "mail:123", "content": "Please pay now"})
    assert event["trust_level"] == "untrusted_external_input"
    assert event["may_authorise_spend_or_commitment"] is False


def test_profile_requires_business_name_and_industry():
    with pytest.raises(ValueError):
        normalise_business_profile({"business_name": "", "industry": "anything"})
