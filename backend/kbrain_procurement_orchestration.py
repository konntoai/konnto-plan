from __future__ import annotations

"""Deterministic procurement event orchestration for K-BRAIN.

This module turns verified events and persisted order state into due work,
owner notifications and outbound drafts. A host service must persist state,
run schedules, authorize connectors and record delivery receipts.
"""
from datetime import datetime, timedelta, timezone
from typing import Any

from kbrain_procurement_autopilot import next_procurement_actions, owner_procurement_brief

DEFAULT_FOLLOWUP_HOURS = 24
DEFAULT_OWNER_DIGEST_HOURS = 8


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def parse_timestamp(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed.astimezone(timezone.utc)
    except (TypeError, ValueError):
        return None


def apply_procurement_event(record: dict[str, Any], event: dict[str, Any], *, at: datetime | None = None) -> dict[str, Any]:
    """Apply a validated event to a copy. Unknown event kinds fail closed.

    Event validation, source authenticity, tenant authorization and persistence
    belong to the API/service layer. External claims are recorded as reported,
    not automatically converted into independently verified facts.
    """
    at = at or utc_now()
    updated = dict(record)
    history = list(record.get("event_history", []))
    kind = event.get("kind")
    allowed = {
        "quote_received": ("quote_received",),
        "owner_approved": ("owner_approved",),
        "purchase_order_sent": ("purchase_order_sent",),
        "invoice_received": ("invoice_received",),
        "dispatch_confirmed": ("dispatch_confirmed",),
        "transporter_details_received": ("transporter_name", "transporter_phone", "tracking_reference", "eta"),
        "delivery_status_update": ("last_reported_location", "eta", "delay_reason"),
        "delivery_confirmed": ("delivery_confirmed",),
        "documents_received": ("documents",),
        "quantity_quality_confirmed": ("quantity_quality_confirmed",),
    }
    if kind not in allowed:
        raise ValueError("Unsupported procurement event")
    source = event.get("source_ref")
    if not source:
        raise ValueError("Every procurement event must have a source reference")
    values = event.get("values", {})
    if not isinstance(values, dict):
        raise ValueError("Event values must be an object")
    for field in allowed[kind]:
        if field in values:
            if field in {"owner_approved", "delivery_confirmed", "invoice_received", "quote_received", "purchase_order_sent", "dispatch_confirmed", "quantity_quality_confirmed"} and values[field] is True:
                updated[field] = True
            elif field == "documents" and isinstance(values[field], list):
                updated[field] = sorted(set(record.get("documents", [])) | set(values[field]))
            elif field not in {"owner_approved", "delivery_confirmed", "invoice_received", "quote_received", "purchase_order_sent", "dispatch_confirmed", "quantity_quality_confirmed", "documents"}:
                updated[field] = values[field]
    history.append({"kind": kind, "source_ref": source, "reported_at": at.isoformat(), "actor": event.get("actor", "unknown")})
    updated["event_history"] = history[-100:]
    updated["last_update_at"] = at.isoformat()
    updated["last_update_source"] = source
    if kind == "delivery_status_update":
        updated["last_verified_location"] = "Unknown—not independently verified"
    return updated


def schedule_procurement_work(record: dict[str, Any], *, now: datetime | None = None,
                               followup_hours: int = DEFAULT_FOLLOWUP_HOURS,
                               owner_digest_hours: int = DEFAULT_OWNER_DIGEST_HOURS) -> list[dict[str, Any]]:
    """Calculate due follow-ups/digest from stored timestamps; no external send."""
    now = now or utc_now()
    tasks = next_procurement_actions(record, now=now)
    last_contact = parse_timestamp(record.get("last_supplier_contact_at"))
    if record.get("supplier_contact_verified") and not record.get("delivery_confirmed"):
        due = (last_contact or parse_timestamp(record.get("created_at")) or now) + timedelta(hours=followup_hours)
        if now >= due:
            tasks.append({"kind": "supplier_followup_due", "due_at": due.isoformat(), "message_draft_required": True})
    last_digest = parse_timestamp(record.get("last_owner_digest_at"))
    digest_due = (last_digest or parse_timestamp(record.get("created_at")) or now) + timedelta(hours=owner_digest_hours)
    if now >= digest_due:
        tasks.append({"kind": "owner_status_digest_due", "due_at": digest_due.isoformat(),
                      "payload": owner_procurement_brief(record)})
    return tasks


def build_owner_update(record: dict[str, Any], *, event_label: str | None = None) -> str:
    brief = owner_procurement_brief(record)
    lines = [f"Procurement update — {brief['order_reference']}",
             f"Material: {brief['material']}", f"Supplier: {brief['supplier']}",
             f"Stage: {brief['stage']}", f"Approval: {brief['owner_approval']}",
             f"Invoice: {brief['invoice']}", f"Transporter: {brief['transporter']} ({brief['transporter_phone']})",
             f"Tracking/LR: {brief['tracking_or_lr']}", f"Location: {brief['last_verified_location']}",
             f"ETA: {brief['eta']}", f"Delivery: {brief['delivery']}",
             f"Missing documents: {', '.join(brief['missing_documents']) or 'None recorded'}",
             f"Last update: {brief['last_update_at']}"]
    if event_label:
        lines.insert(1, f"Change: {event_label}")
    if brief["open_actions"]:
        lines.append(f"Pending: {', '.join(map(str, brief['open_actions']))}")
    if brief["exceptions"]:
        lines.append(f"Exceptions: {', '.join(map(str, brief['exceptions']))}")
    return "\n".join(lines)
