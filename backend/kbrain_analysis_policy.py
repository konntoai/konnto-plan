"""Evidence-aware business analysis and recommendation policy for K-BRAIN.

This is a deterministic output guard/normalizer, not a substitute for model reasoning.
It labels claims by evidence class, requires traceable sources for facts, and marks
high-impact recommendations as owner-approval-required.
"""
from typing import Any

CLAIM_TYPES = {"fact", "user_claim", "inference", "hypothesis", "estimate", "unknown"}
IMPACT_LEVELS = {"low", "medium", "high", "critical"}
APPROVAL_IMPACT = {"high", "critical"}


def _text(value: Any, limit: int = 500) -> str:
    if value is None:
        return ""
    return str(value).strip()[:limit]


def normalize_claim(claim: dict, allowed_source_refs: set[str]) -> dict:
    """Normalize a claim; unsupported fact claims are downgraded to hypotheses."""
    if not isinstance(claim, dict):
        claim = {}
    kind = claim.get("kind") if claim.get("kind") in CLAIM_TYPES else "hypothesis"
    refs = claim.get("source_refs")
    refs = [str(ref)[:160] for ref in refs if str(ref) in allowed_source_refs] if isinstance(refs, list) else []
    statement = _text(claim.get("statement"))
    if not statement:
        return {"kind": "unknown", "statement": "Claim not provided", "source_refs": [], "confidence": "low"}
    if kind == "fact" and not refs:
        kind = "hypothesis"
    confidence = claim.get("confidence") if claim.get("confidence") in {"low", "medium", "high"} else "low"
    if kind in {"hypothesis", "inference", "estimate", "unknown"} and confidence == "high":
        confidence = "medium"
    return {"kind": kind, "statement": statement, "source_refs": refs, "confidence": confidence}


def normalize_recommendation(recommendation: dict, allowed_source_refs: set[str]) -> dict:
    """Return a bounded, explicit recommendation with risk and approval boundary."""
    if not isinstance(recommendation, dict):
        recommendation = {}
    impact = recommendation.get("impact_level")
    if impact not in IMPACT_LEVELS:
        impact = "medium"
    risks = recommendation.get("risks")
    risks = [_text(r, 250) for r in risks[:5] if _text(r, 250)] if isinstance(risks, list) else []
    deps = recommendation.get("dependencies")
    deps = [_text(d, 250) for d in deps[:5] if _text(d, 250)] if isinstance(deps, list) else []
    refs = recommendation.get("source_refs")
    refs = [str(ref)[:160] for ref in refs if str(ref) in allowed_source_refs] if isinstance(refs, list) else []
    return {
        "action": _text(recommendation.get("action"), 500) or "No action specified",
        "rationale": _text(recommendation.get("rationale"), 700),
        "expected_impact": _text(recommendation.get("expected_impact"), 400),
        "impact_level": impact,
        "risks": risks,
        "dependencies": deps,
        "owner": _text(recommendation.get("owner"), 120) or "Unassigned",
        "due_date": _text(recommendation.get("due_date"), 40) or "Not set",
        "source_refs": refs,
        "approval_required": impact in APPROVAL_IMPACT,
        "status": "recommendation_only",
    }


def build_analysis_brief(claims: list, recommendations: list, allowed_source_refs: list) -> dict:
    """Create a safe structured analysis brief from model-proposed content."""
    refs = {str(ref)[:160] for ref in (allowed_source_refs or []) if str(ref).strip()}
    safe_claims = [normalize_claim(c, refs) for c in (claims or [])[:12]]
    safe_recs = [normalize_recommendation(r, refs) for r in (recommendations or [])[:8]]
    return {
        "claims": safe_claims,
        "recommendations": safe_recs,
        "limitations": [
            "Model analysis is advisory and may be incomplete.",
            "Source references are limited to authorised evidence supplied to this analysis.",
            "High-impact and critical recommendations require owner approval before execution.",
            "A recommendation is not an instruction, approval, completed action, or verified outcome.",
        ],
    }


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
