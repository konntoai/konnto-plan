from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
ROUTE = (ROOT / "routes_workflows.py").read_text()
SERVER = (ROOT / "server.py").read_text()


def test_workflow_routes_use_authenticated_org_context_and_scope():
    assert "Depends(get_ctx)" in ROUTE
    assert '"org_id": org["org_id"]' in ROUTE
    assert "_can_manage(member)" in ROUTE
    assert "Owner or team-work authority" in ROUTE


def test_approval_route_is_owner_or_approve_scope_and_tenant_bound():
    assert 'has_scope(member, "approve")' in ROUTE
    assert '"org_id": org["org_id"]' in ROUTE
    assert "approve_workflow(job, org[\"org_id\"]" in ROUTE
    assert '"kbrain_workflow_approved"' in ROUTE


def test_server_registers_workflow_routes_and_indexes():
    assert "import routes_workflows" in SERVER
    assert "app.include_router(routes_workflows.router)" in SERVER
    assert '"kbrain_workflows"' in SERVER
