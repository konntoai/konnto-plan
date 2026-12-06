from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ROUTE = (ROOT / "routes_workflow_plan_lifecycle.py").read_text()
SERVER = (ROOT / "server.py").read_text()


def test_lifecycle_routes_are_tenant_scoped_and_auth_guarded():
    assert 'ctx["org"]' in ROUTE
    assert 'ctx["member"]' in ROUTE
    assert 'org_id": org["org_id"]' in ROUTE
    assert "is_owner(member) or has_scope(member, \"team_work\")" in ROUTE
    assert "Only the business owner can approve" in ROUTE


def test_lifecycle_uses_guarded_policy_and_compare_state_write():
    assert "request_approval(record" in ROUTE
    assert "approve_draft(record" in ROUTE
    assert "cancel_draft(record" in ROUTE
    assert ' "status": "draft"}' in ROUTE
    assert '"status": "awaiting_approval"}' in ROUTE
    assert "Workflow changed concurrently" in ROUTE


def test_lifecycle_never_authorises_execution():
    assert '"execution_authorised": False' in ROUTE
    assert "execution_authorised" in ROUTE


def test_router_registered():
    assert "import routes_workflow_plan_lifecycle" in SERVER
    assert "app.include_router(routes_workflow_plan_lifecycle.router)" in SERVER
