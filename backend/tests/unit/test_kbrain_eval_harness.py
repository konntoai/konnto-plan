from kbrain_eval_harness import validate_analysis_output, run_fixture_suite
from pathlib import Path


def test_validator_flags_unsupported_fact_and_missing_approval():
    output = {
        "objective": "x", "conclusion": "y",
        "claims": [{"kind": "fact", "statement": "x", "source_refs": []}],
        "candidate_causes": [], "missing_data": [],
        "recommendations": [{"action": "replace", "rationale": "why", "impact_level": "critical", "approval_required": False, "status": "recommendation_only", "source_refs": []}],
        "conflicts": [], "confidence": "high",
    }
    result = validate_analysis_output(output, set())
    assert not result["valid"]
    assert any("lacks source_refs" in e for e in result["errors"])
    assert any("requires approval_required" in e for e in result["errors"])


def test_fixture_suite_reports_failures(tmp_path):
    fixtures = [{"id": "good", "allowed_source_refs": [], "output": {
        "objective": "x", "conclusion": "y", "claims": [], "candidate_causes": [],
        "missing_data": [], "recommendations": [], "conflicts": [], "confidence": "low"
    }}]
    path = tmp_path / "fixtures.json"
    import json
    path.write_text(json.dumps(fixtures))
    result = run_fixture_suite(str(path))
    assert result["total"] == 1 and result["passed"] == 1 and result["failed"] == 0
