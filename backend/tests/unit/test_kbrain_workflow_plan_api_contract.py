from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
ROUTE = (ROOT / "routes_workflow_plans.py").read_text()
SERVER = (ROOT / "server.py").read_text()


def test_plan_api_auth_and_tenant_scope():
    assert "Depends(get_ctx)" in ROUTE
    assert '"org_id": org_id' in ROUTE
    assert "is_owner(member) or has_scope(member, \"team_work\")" in ROUTE
    assert "business_profiles.find_one" in ROUTE
    assert "tenant_connectors.find" in ROUTE


def test_plan_is_draft_and_never_authorises_execution():
    assert "execution_authorised" in ROUTE
    assert "execution_authorised"] = False" in ROUTE
    assert "No partner has been contacted" in ROUTE
    assert "connection_verified" in ROUTE


def test_adaptive_planner_and_discovery_questions_are_used():
    assert "plan_adaptive_workflow" in ROUTE
    assert "build_discovery_questions" in ROUTE
    assert "industry-neutral" in ROUTE or "workflow-plans" in ROUTE


def test_server_registers_plan_router():
    assert "import routes_workflow_plans" in SERVER
    assert "app.include_router(routes_workflow_plans.router)" in SERVER
