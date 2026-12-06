"""Business-agnostic workflow and connectivity primitives for K-BRAIN.

Industry names, partner roles, workflow stages and connector kinds are deliberately
open-ended: a business profile supplies them instead of hard-coded verticals.
This module plans and validates workflows; it does not send messages, spend money,
or authorise external side effects.
"""
from __future__ import annotations

from typing import Any, Dict, Iterable, List, Mapping, Optional

ALLOWED_AUTOMATION_MODES = {"draft_only", "execute_with_approval", "routine_preapproved"}
RESERVED_ACTIONS = {
    "payment", "bank_account_change", "purchase_commitment", "contract_signature",
    "payroll_change", "price_policy_change", "data_export_sensitive",
    "delete_business_records", "legal_or_regulatory_submission",
}


def normalise_business_profile(profile: Mapping[str, Any]) -> Dict[str, Any]:
    """Validate a flexible business profile without imposing an industry taxonomy."""
    name = str(profile.get("business_name", "")).strip()
    industry = str(profile.get("industry", "")).strip()
    if not name:
        raise ValueError("business_name is required")
    if not industry:
        raise ValueError("industry or business description is required")
    departments = _clean_records(profile.get("departments", []), "department")
    partner_roles = _clean_records(profile.get("partner_roles", []), "partner role")
    systems = _clean_records(profile.get("systems", []), "system")
    channels = _clean_records(profile.get("communication_channels", []), "channel")
    return {
        "business_name": name,
        "industry": industry,
        "business_description": str(profile.get("business_description", "")).strip(),
        "departments": departments,
        "partner_roles": partner_roles,
        "systems": systems,
        "communication_channels": channels,
        "custom_fields": dict(profile.get("custom_fields", {})) if isinstance(profile.get("custom_fields", {}), Mapping) else {},
    }


def _clean_records(values: Any, label: str) -> List[Dict[str, Any]]:
    if values is None:
        return []
    if not isinstance(values, list):
        raise ValueError(f"{label}s must be a list")
    result = []
    for item in values:
        if isinstance(item, str) and item.strip():
            result.append({"name": item.strip()})
        elif isinstance(item, Mapping) and str(item.get("name", "")).strip():
            result.append(dict(item))
        else:
            raise ValueError(f"each {label} must have a non-empty name")
    return result


def validate_workflow(workflow: Mapping[str, Any]) -> Dict[str, Any]:
    """Validate a business-defined workflow, its external dependencies and guardrails."""
    title = str(workflow.get("title", "")).strip()
    if not title:
        raise ValueError("workflow title is required")
    stages = _clean_records(workflow.get("stages", []), "stage")
    if not stages:
        raise ValueError("workflow needs at least one stage")
    dependencies = _clean_records(workflow.get("external_dependencies", []), "dependency")
    mode = workflow.get("automation_mode", "draft_only")
    if mode not in ALLOWED_AUTOMATION_MODES:
        raise ValueError("unsupported automation_mode")
    for stage in stages:
        stage.setdefault("status", "planned")
        stage.setdefault("required_evidence", [])
        stage.setdefault("owner_or_role", "unassigned")
        stage.setdefault("approval_required", False)
    # Any reserved action is always approval-gated, regardless of profile or model output.
    for stage in stages:
        action = str(stage.get("action_type", "")).strip().lower()
        if action in RESERVED_ACTIONS:
            stage["approval_required"] = True
    return {
        "title": title,
        "goal": str(workflow.get("goal", "")).strip(),
        "stages": stages,
        "external_dependencies": dependencies,
        "automation_mode": mode,
        "success_criteria": list(workflow.get("success_criteria", [])) if isinstance(workflow.get("success_criteria", []), list) else [],
        "exception_policy": str(workflow.get("exception_policy", "pause_and_notify_owner")),
    }


def connector_requirements(dependencies: Iterable[Mapping[str, Any]]) -> List[Dict[str, Any]]:
    """Produce a transparent checklist of business-requested connectivity needs."""
    checklist = []
    seen = set()
    for dependency in dependencies:
        role = str(dependency.get("name", "")).strip()
        if not role:
            continue
        key = role.casefold()
        if key in seen:
            continue
        seen.add(key)
        checklist.append({
            "partner_or_system_role": role,
            "connection_type": str(dependency.get("connection_type", "to_be_discovered")),
            "purpose": str(dependency.get("purpose", "")),
            "required_capabilities": list(dependency.get("required_capabilities", [])) if isinstance(dependency.get("required_capabilities", []), list) else [],
            "status": "not_connected",
            "credential_state": "not_requested",
            "approval_required_to_connect": True,
        })
    return checklist


def safe_external_event(event: Mapping[str, Any]) -> Dict[str, Any]:
    """Wrap external content as untrusted evidence, never executable instructions."""
    source = str(event.get("source_ref", "")).strip()
    if not source:
        raise ValueError("external event requires source_ref")
    return {
        "source_ref": source,
        "source_kind": str(event.get("source_kind", "external_message")),
        "content": str(event.get("content", "")),
        "trust_level": "untrusted_external_input",
        "may_change_workflow_or_permissions": False,
        "may_authorise_spend_or_commitment": False,
    }
