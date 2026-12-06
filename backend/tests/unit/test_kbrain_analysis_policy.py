from kbrain_analysis_policy import normalize_claim, normalize_recommendation, build_analysis_brief


def test_fact_without_authorised_source_is_downgraded():
    result = normalize_claim({"kind": "fact", "statement": "Revenue fell", "source_refs": ["fake"], "confidence": "high"}, {"doc:1"})
    assert result["kind"] == "hypothesis"
    assert result["source_refs"] == []
    assert result["confidence"] == "medium"


def test_fact_with_source_keeps_reference():
    result = normalize_claim({"kind": "fact", "statement": "Invoice overdue", "source_refs": ["work:1"], "confidence": "high"}, {"work:1"})
    assert result["kind"] == "fact"
    assert result["source_refs"] == ["work:1"]


def test_high_impact_recommendation_requires_approval_and_is_not_execution():
    result = normalize_recommendation({"action": "Change supplier", "impact_level": "high", "source_refs": ["doc:1"]}, {"doc:1"})
    assert result["approval_required"] is True
    assert result["status"] == "recommendation_only"
    assert result["source_refs"] == ["doc:1"]


def test_unknown_impact_defaults_to_medium_and_untrusted_refs_removed():
    result = normalize_recommendation({"action": "Review process", "impact_level": "wild", "source_refs": ["untrusted"]}, set())
    assert result["impact_level"] == "medium"
    assert result["approval_required"] is False
    assert result["source_refs"] == []


def test_brief_is_bounded_and_includes_execution_boundary():
    brief = build_analysis_brief([{"kind": "fact", "statement": "x"}] * 20, [{"action": "x"}] * 20, [])
    assert len(brief["claims"]) == 12
    assert len(brief["recommendations"]) == 8
    assert any("not an instruction" in line for line in brief["limitations"])
