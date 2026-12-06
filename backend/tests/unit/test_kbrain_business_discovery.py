from backend.kbrain_business_discovery import build_discovery_questions, plan_adaptive_workflow, assess_connection_need


def test_discovery_questions_adapt_to_missing_profile_fields():
    questions = build_discovery_questions({"business_description": "Custom garments"})
    keys = {q["key"] for q in questions}
    assert "partners" in keys and "approval_limits" in keys and "systems" in keys
    assert "business_description" not in keys


def test_plan_is_generic_and_never_claims_execution_or_connection():
    plan = plan_adaptive_workflow({"goal": "Deliver a custom dress"}, {
        "business_name": "Atelier", "industry": "fashion", "partners": ["tailor"]
    })
    assert plan["known_partners"] == ["tailor"]
    assert plan["execution_authorised"] is False
    assert plan["external_connections_needed"] == []
    assert plan["status"] == "draft_needs_review"


def test_connector_name_alone_does_not_claim_connection_verified():
    result = assess_connection_need("tailor", "send measurements and ask availability", [
        {"name": "email connector", "supported_roles": ["tailor", "supplier"]}
    ])
    assert result["status"] == "candidate_found_needs_authorisation"
    assert result["connection_verified"] is False


def test_missing_connector_returns_gap_not_fake_solution():
    result = assess_connection_need("specialist artisan", "request quote", [])
    assert result["status"] == "connector_gap"
    assert result["candidate_connectors"] == []
