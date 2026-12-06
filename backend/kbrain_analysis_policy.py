"""Conservative live normalization of K-BRAIN understanding claims."""
CLAIM_TYPES = {"fact", "user_claim", "inference", "hypothesis", "estimate", "unknown"}


def normalise_analysis(analysis: dict, authorised_sources: list[dict]) -> dict:
    if not isinstance(analysis, dict):
        return analysis
    allowed = {str(s.get("n")) for s in authorised_sources if isinstance(s, dict) and s.get("n") is not None}
    facts = analysis.get("known_facts")
    facts = facts if isinstance(facts, list) else []
    safe_facts = []
    for value in facts[:20]:
        if isinstance(value, dict):
            kind = value.get("kind") if value.get("kind") in CLAIM_TYPES else "hypothesis"
            refs = value.get("source_refs") if isinstance(value.get("source_refs"), list) else []
            refs = [str(ref) for ref in refs if str(ref) in allowed]
            statement = str(value.get("statement") or value.get("text") or "").strip()[:500]
            if kind == "fact" and not refs:
                kind = "hypothesis"
            if statement:
                safe_facts.append({"kind": kind, "statement": statement, "source_refs": refs})
        elif isinstance(value, str) and value.strip():
            safe_facts.append({"kind": "hypothesis", "statement": value.strip()[:500], "source_refs": []})
    analysis["known_facts"] = safe_facts
    analysis["evidence_refs_available"] = sorted(allowed)
    analysis["analysis_evidence_note"] = "Model-generated understanding is fallible; source labels identify supplied context only."
    return analysis
