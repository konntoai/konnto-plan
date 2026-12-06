from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ROUTE = (ROOT / "routes_workflow_plan_drafts.py").read_text()
SERVER = (ROOT / "server.py").read_text()


def test_save_draft_requires_tenant_auth_and_permission():
    assert "Depends(get_ctx)" in ROUTE
    assert 'member, org = ctx["member"], ctx["org"]' in ROUTE
    assert "is_owner(member) or has_scope(member, \"team_work\")" in ROUTE
    assert '"org_id": org["org_id"]' in ROUTE


def test_saved_plan_is_draft_and_execution_disabled():
    assert '"status": "draft"' in ROUTE
    assert '"execution_authorised": False' in ROUTE
    assert '"execution_mode": "persisted_draft_no_execution"' in ROUTE
    assert '"status": "draft"' in ROUTE


def test_saved_draft_has_gaps_and_audit_trail():
    assert '"missing_information": body.missing_information' in ROUTE
    assert '"connector_gaps": body.connector_gaps' in ROUTE
    assert "kbrain_workflow_plan_saved_as_draft" in ROUTE
    assert "await db.kbrain_workflows.insert_one(record)" in ROUTE


def test_router_is_registered():
    assert "import routes_workflow_plan_drafts" in SERVER
    assert "app.include_router(routes_workflow_plan_drafts.router)" in SERVER
