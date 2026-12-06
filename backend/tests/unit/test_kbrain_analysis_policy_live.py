from kbrain_analysis_policy import normalise_analysis


def test_legacy_model_facts_are_marked_hypotheses():
    result = normalise_analysis({"known_facts": ["Company sales are falling"]}, [{"n": 1, "title": "Sales"}])
    assert result["known_facts"][0]["kind"] == "hypothesis"
    assert result["known_facts"][0]["source_refs"] == []


def test_structured_fact_without_matching_authorised_source_downgraded():
    result = normalise_analysis({"known_facts": [{"kind": "fact", "statement": "Late invoice", "source_refs": ["2"]}]}, [{"n": 1}])
    assert result["known_facts"][0]["kind"] == "hypothesis"
    assert result["known_facts"][0]["source_refs"] == []


def test_source_reference_is_allowlisted_from_retrieval_packet():
    result = normalise_analysis({"known_facts": [{"kind": "fact", "statement": "Invoice found", "source_refs": ["1"]}]}, [{"n": 1}])
    assert result["known_facts"][0]["kind"] == "fact"
    assert result["known_facts"][0]["source_refs"] == ["1"]
