"""Policy and planning primitives for K-BRAIN procurement follow-through.

This module builds safe, auditable next steps and message drafts. It does not send
messages, approve purchases, or assert external delivery status.
"""
from datetime import datetime, timezone
from typing import Any

PROCUREMENT_STAGES = (
    "request_created",
    "supplier_outreach",
    "quote_received",
    "owner_approval",
    "purchase_order_sent",
    "invoice_received",
    "dispatch_confirmed",
    "transporter_identified",
    "in_transit",
    "delivery_confirmed",
    "documents_reconciled",
    "closed",
)

DOCUMENT_CHECKLIST = (
    "supplier_quote",
    "owner_purchase_approval",
    "purchase_order",
    "tax_invoice",
    "dispatch_challan",
    "transport_receipt_or_lr",
    "delivery_acknowledgement",
    "quality_or_quantity_confirmation",
)

def build_supplier_enquiry(*, company: str, material: str, quantity: str,
                           delivery_location: str, required_by: str,
                           specifications: str = "", request_quote: bool = True) -> str:
    """Draft an enquiry; caller must verify identity/contact and send permission."""
    required = [company, material, quantity, delivery_location, required_by]
    if any(not str(value).strip() for value in required):
        raise ValueError("Company, material, quantity, delivery location and required-by date are required")
    lines = [
        f"Hello, this is {company}.",
        f"We require {quantity} of {material}.",
        f"Delivery location: {delivery_location}.",
        f"Required by: {required_by}.",
    ]
    if specifications.strip():
        lines.append(f"Specifications: {specifications.strip()}.")
    if request_quote:
        lines.extend([
            "Please share your best rate, GST/tax details, availability, delivery timeline,",
            "payment terms, freight/transport charges, and a formal quotation.",
        ])
    lines.append("Please confirm the details in writing. Thank you.")
    return "\n".join(lines)

def build_followup_message(*, company: str, order_reference: str,
                           ask_for: tuple[str, ...], due_context: str = "") -> str:
    if not company.strip() or not order_reference.strip() or not ask_for:
        raise ValueError("Company, order reference and at least one follow-up item are required")
    items = "\n".join(f"- {item}" for item in ask_for)
    context = f" Timing: {due_context.strip()}." if due_context.strip() else ""
    return (f"Hello, this is {company}, following up on order {order_reference}.{context}\n"
            f"Please share an update on:\n{items}\n"
            "If another person or transporter is handling this, please share their name, "
            "phone number and tracking/LR reference. Please send supporting documents too. Thank you.")

def next_procurement_actions(record: dict[str, Any], now: datetime | None = None) -> list[dict[str, Any]]:
    """Return ordered tasks based on missing facts; no fabricated status or auto-approval."""
    now = now or datetime.now(timezone.utc)
    stage = record.get("stage", "request_created")
    if stage not in PROCUREMENT_STAGES:
        stage = "request_created"
    tasks: list[dict[str, Any]] = []
    if not record.get("supplier_contact_verified"):
        tasks.append({"kind": "verify_contact", "priority": "high", "requires_owner_or_staff": True,
                      "reason": "Supplier identity/contact is not verified; do not message an unknown recipient."})
    if not record.get("quote_received"):
        tasks.append({"kind": "request_quote", "priority": "normal", "message_draft_required": True})
    if record.get("quote_received") and not record.get("owner_approved"):
        tasks.append({"kind": "request_owner_approval", "priority": "high", "blocks_purchase": True})
    if record.get("owner_approved") and not record.get("purchase_order_sent"):
        tasks.append({"kind": "prepare_purchase_order", "requires_approval_check": True})
    if record.get("purchase_order_sent") and not record.get("invoice_received"):
        tasks.append({"kind": "request_tax_invoice", "message_draft_required": True})
    if record.get("dispatch_confirmed") and not record.get("transporter_contact"):
        tasks.append({"kind": "request_transporter_details", "message_draft_required": True,
                      "fields": ["transporter_name", "phone", "vehicle_or_lr_reference", "ETA"]})
    if record.get("dispatch_confirmed") and not record.get("delivery_confirmed"):
        tasks.append({"kind": "delivery_status_check", "message_draft_required": True,
                      "check": ["last_known_location", "ETA", "delay_reason", "proof_of_delivery"]})
    missing_docs = [doc for doc in DOCUMENT_CHECKLIST if doc not in set(record.get("documents", []))]
    if record.get("delivery_confirmed") and missing_docs:
        tasks.append({"kind": "reconcile_documents", "priority": "normal", "missing": missing_docs})
    if record.get("delivery_confirmed") and not record.get("quantity_quality_confirmed"):
        tasks.append({"kind": "confirm_received_quantity_quality", "requires_site_confirmation": True})
    if record.get("due_at"):
        try:
            due = datetime.fromisoformat(str(record["due_at"]).replace("Z", "+00:00"))
            if due.tzinfo is None:
                due = due.replace(tzinfo=timezone.utc)
            if due < now and not record.get("delivery_confirmed"):
                tasks.append({"kind": "escalate_delay_to_owner", "priority": "high",
                              "overdue_since": due.isoformat(), "status_must_be_evidence_based": True})
        except ValueError:
            tasks.append({"kind": "flag_invalid_due_date", "priority": "normal"})
    return tasks

def owner_procurement_brief(record: dict[str, Any]) -> dict[str, Any]:
    """Compact exact-position brief; missing/uncorroborated values stay explicitly unknown."""
    return {
        "order_reference": record.get("order_reference") or "Not assigned",
        "material": record.get("material") or "Not specified",
        "supplier": record.get("supplier_name") or "Not confirmed",
        "stage": record.get("stage") if record.get("stage") in PROCUREMENT_STAGES else "request_created",
        "quote_amount": record.get("quote_amount") if record.get("quote_received") else None,
        "owner_approval": "Approved" if record.get("owner_approved") else "Awaiting owner approval",
        "invoice": "Received" if record.get("invoice_received") else "Not received",
        "transporter": record.get("transporter_name") or "Not identified",
        "transporter_phone": record.get("transporter_phone") or "Not provided",
        "tracking_or_lr": record.get("tracking_reference") or "Not provided",
        "last_verified_location": record.get("last_verified_location") or "Unknown—not verified",
        "eta": record.get("eta") or "Not confirmed",
        "delivery": "Confirmed" if record.get("delivery_confirmed") else "Not confirmed",
        "missing_documents": [doc for doc in DOCUMENT_CHECKLIST if doc not in set(record.get("documents", []))],
        "last_update_at": record.get("last_update_at") or "No update recorded",
        "open_actions": record.get("open_actions", []),
        "exceptions": record.get("exceptions", []),
    }
