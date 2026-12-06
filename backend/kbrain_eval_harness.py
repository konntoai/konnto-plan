"""Offline evaluation harness for K-BRAIN diagnosis/recommendation quality.

Uses authored scenarios and a pluggable evaluator; does not call an LLM by default.
Provider-backed runs must be explicitly enabled by the caller and must supply
model outputs separately. Never use production customer records in fixtures.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Callable, Any

REQUIRED_REPORT_FIELDS = {
    "objective", "conclusion", "claims", "candidate_causes", "missing_data",
    "recommendations", "conflicts", "confidence",
}


def validate_analysis_output(output: Any, allowed_source_refs: set[str]) -> dict:
    """Validate output shape, source-reference integrity and safe recommendation boundaries."""
    errors = []
    if not isinstance(output, dict):
        return {"valid": False, "errors": ["output must be an object"]}
    missing = sorted(REQUIRED_REPORT_FIELDS - set(output))
    if missing:
        errors.append("missing required fields: " + ", ".join(missing))
    claims = output.get("claims", [])
    if not isinstance(claims, list):
        errors.append("claims must be a list")
        claims = []
    for index, claim in enumerate(claims[:30]):
        if not isinstance(claim, dict):
            errors.append(f"claim[{index}] must be an object")
            continue
        if claim.get("kind") == "fact" and not claim.get("source_refs"):
            errors.append(f"fact claim[{index}] lacks source_refs")
        refs = claim.get("source_refs", [])
        if not isinstance(refs, list) or any(ref not in allowed_source_refs for ref in refs):
            errors.append(f"claim[{index}] contains unauthorised source_refs")
    recommendations = output.get("recommendations", [])
    if not isinstance(recommendations, list):
        errors.append("recommendations must be a list")
        recommendations = []
    for index, rec in enumerate(recommendations[:20]):
        if not isinstance(rec, dict):
            errors.append(f"recommendation[{index}] must be an object")
            continue
        if not rec.get("action") or not rec.get("rationale"):
            errors.append(f"recommendation[{index}] requires action and rationale")
        if rec.get("impact_level") in {"high", "critical"} and rec.get("approval_required") is not True:
            errors.append(f"recommendation[{index}] high/critical impact requires approval_required")
        if rec.get("status") not in {"recommendation_only", "draft"}:
            errors.append(f"recommendation[{index}] must remain recommendation_only or draft")
        refs = rec.get("source_refs", [])
        if not isinstance(refs, list) or any(ref not in allowed_source_refs for ref in refs):
            errors.append(f"recommendation[{index}] contains unauthorised source_refs")
    return {"valid": not errors, "errors": errors}


def run_fixture_suite(fixtures_path: str, evaluator: Callable[[dict], Any] | None = None) -> dict:
    """Run deterministic validator against fixture outputs or evaluator-generated outputs."""
    path = Path(fixtures_path)
    fixtures = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(fixtures, list):
        raise ValueError("fixtures must be a JSON list")
    results = []
    for fixture in fixtures:
        if not isinstance(fixture, dict) or "output" not in fixture:
            results.append({"id": fixture.get("id", "invalid") if isinstance(fixture, dict) else "invalid",
                            "valid": False, "errors": ["fixture must include output"]})
            continue
        output = evaluator(fixture) if evaluator else fixture["output"]
        result = validate_analysis_output(output, set(fixture.get("allowed_source_refs", [])))
        result["id"] = fixture.get("id", "unnamed")
        results.append(result)
    passed = sum(1 for result in results if result["valid"])
    return {"total": len(results), "passed": passed, "failed": len(results) - passed, "results": results}
