from pathlib import Path


def test_analysis_entrypoint_accepts_and_forwards_business_context_and_sources():
    source = Path("backend/brain.py").read_text(encoding="utf-8")
    assert 'business_context: str = ""' in source
    assert "evidence_refs: list[dict] | None = None" in source
    assert "normalise_analysis(a, evidence_refs or [])" in source


def test_engine_passes_authorised_retrieval_sources_into_analysis():
    source = Path("backend/engine.py").read_text(encoding="utf-8")
    assert "business_context=business_context, evidence_refs=sources" in source


def test_live_analysis_normalizer_imported_before_action_pipeline():
    source = Path("backend/brain.py").read_text(encoding="utf-8")
    assert "from kbrain_analysis_policy import normalise_analysis" in source
    assert "return normalise_analysis(a, evidence_refs or [])" in source
