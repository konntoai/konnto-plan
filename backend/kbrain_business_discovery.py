"""Business discovery and adaptive workflow planning (industry-neutral)."""
from __future__ import annotations
from typing import Any, Dict, List, Mapping


def build_discovery_questions(profile: Mapping[str, Any]) -> List[Dict[str, Any]]:
    """Create concise discovery prompts from known gaps; no fixed industry survey."""
    questions = []
    if not str(profile.get("business_description", "")).strip():
        questions.append({"key": "business_description", "question": "What does this business sell or deliver, and to whom?", "why": "Understand its operating model", "required": True})
    for key, prompt, why in [
        ("goals", "What are the business's main goals and current priorities?", "Align recommendations to outcomes"),
        ("workflow_examples", "Which recurring process takes the most time or gets stuck most often?", "Find a high-value workflow to map"),
        ("roles", "Who owns each important decision and task today?", "Map accountability and approval boundaries"),
        ("partners", "Which outside people, vendors or services does this process depend on?", "Discover connectivity requirements"),
        ("systems", "Which software, documents or communication channels are already used?", "Identify available sources and integration paths"),
        ("approval_limits", "What can K-BRAIN do routinely, and what must always come to an authorised person?", "Set safe autonomy limits"),
        ("success_criteria", "How will we know this process has completed successfully?", "Define verifiable outcomes"),
    ]:
        if not profile.get(key):
            questions.append({"key": key, "question": prompt, "why": why, "required": key in {"roles", "approval_limits"}})
    return questions


def plan_adaptive_workflow(request: Mapping[str, Any], business_profile: Mapping[str, Any], evidence: List[Mapping[str, Any]] | None = None) -> Dict[str, Any]:
    """Return a transparent draft plan from user request/profile/evidence.

    This is a deterministic scaffolding function, not an LLM business analyst or executor.
    It never fabricates discovered partners, connected systems or verified outcomes.
    """
    evidence = evidence or []
    goal = str(request.get("goal", request.get("description", ""))).strip()
    if not goal:
        raise ValueError("request needs a goal or description")
    known_roles = business_profile.get("roles", [])
    known_partners = business_profile.get("partners", [])
    known_systems = business_profile.get("systems", [])
    return {
        "business_name": str(business_profile.get("business_name", "Unknown business")),
        "industry_context": str(business_profile.get("industry", "unspecified")),
        "goal": goal,
        "status": "draft_needs_review",
        "workflow_steps": [{"step": 1, "name": "Clarify request and success criteria", "status": "needs_context"},
                           {"step": 2, "name": "Map internal roles and external dependencies", "status": "needs_context"},
                           {"step": 3, "name": "Check available systems, permissions and evidence", "status": "planned"},
                           {"step": 4, "name": "Prepare task sequence and communication drafts", "status": "planned"},
                           {"step": 5, "name": "Execute only approved/authorised routine steps", "status": "approval_gated"},
                           {"step": 6, "name": "Collect evidence, verify outcome and brief owner", "status": "planned"}],
        "known_roles": list(known_roles) if isinstance(known_roles, list) else [],
        "known_partners": list(known_partners) if isinstance(known_partners, list) else [],
        "known_systems": list(known_systems) if isinstance(known_systems, list) else [],
        "evidence_refs": [str(item.get("source_ref")) for item in evidence if item.get("source_ref")],
        "missing_information": ["business-specific process details", "responsible role", "required partner/system", "success evidence"],
        "external_connections_needed": [],
        "connection_discovery_status": "not_assessed",
        "execution_authorised": False,
        "owner_summary": "Draft only. K-BRAIN has not contacted partners or executed any work.",
    }


def assess_connection_need(role: str, purpose: str, available_connectors: List[Mapping[str, Any]]) -> Dict[str, Any]:
    """Match capability by declared role/purpose, never claim a connection from name alone."""
    role = role.strip()
    if not role:
        raise ValueError("partner/system role is required")
    matches = [dict(c) for c in available_connectors if role.casefold() in str(c.get("supported_roles", "")).casefold() or role.casefold() in [str(x).casefold() for x in c.get("supported_roles", [])] if isinstance(c.get("supported_roles", []), (str, list))]
    return {
        "role": role,
        "purpose": purpose.strip(),
        "candidate_connectors": matches,
        "status": "candidate_found_needs_authorisation" if matches else "connector_gap",
        "connection_verified": False,
        "next_step": "authorise_and_configure_connector" if matches else "identify_supported_channel_or_request_manual_process",
    }
