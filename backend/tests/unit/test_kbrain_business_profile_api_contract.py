from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ROUTE = (ROOT / "routes_business_profile.py").read_text()
SERVER = (ROOT / "server.py").read_text()


def test_profile_api_uses_authenticated_org_context_and_org_filter():
    assert "Depends(get_ctx)" in ROUTE
    assert "profile_query(org[\"org_id\"])" in ROUTE
    assert "org_id\": org[\"org_id\"]" in ROUTE


def test_profile_edits_require_owner_or_team_work_scope_and_audit():
    assert "is_owner(member) or has_scope(member, \"team_work\")" in ROUTE
    assert "Owner or team-work authority" in ROUTE
    assert "business_profile_updated" in ROUTE


def test_server_registers_profile_router_and_unique_org_index():
    assert "import routes_business_profile" in SERVER
    assert "app.include_router(routes_business_profile.router)" in SERVER
    assert "business_profile_org" in SERVER
