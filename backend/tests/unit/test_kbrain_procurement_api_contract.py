from pathlib import Path


def test_procurement_api_is_registered_and_org_scoped():
    routes = Path(__file__).parents[2] / "routes_procurement.py"
    server = Path(__file__).parents[2] / "server.py"
    source = routes.read_text()
    server_source = server.read_text()
    assert 'router = APIRouter(prefix="/api/procurement"' in source
    assert '"org_id": org["org_id"]' in source
    assert '"deleted": {"$ne": True}' in source
    assert 'Depends(get_ctx)' in source
    assert 'app.include_router(routes_procurement.router)' in server_source
    assert '"procurements": [IndexModel' in server_source


def test_procurement_api_has_role_and_sensitive_amount_gates():
    source = (Path(__file__).parents[2] / "routes_procurement.py").read_text()
    assert "if not _can_manage(member):" in source
    assert "if not _can_read_money(member):" in source
    assert "record[\"quote_amount\"] = None" in source
    assert "record[\"budget_amount\"] = None" in source


def test_procurement_events_require_source_reference_and_audit():
    source = (Path(__file__).parents[2] / "routes_procurement.py").read_text()
    assert "source_ref: str = Field(min_length=3" in source
    assert "procurement_event_recorded" in source
    assert "apply_procurement_event(record, event)" in source
