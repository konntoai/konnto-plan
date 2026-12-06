from datetime import datetime, timezone

import pytest

from kbrain_procurement_autopilot import DOCUMENT_CHECKLIST, build_followup_message, build_supplier_enquiry, next_procurement_actions, owner_procurement_brief


def test_supplier_enquiry_requires_core_fields_and_drafts_terms():
    with pytest.raises(ValueError):
        build_supplier_enquiry(company="Co", material="", quantity="10", delivery_location="Site", required_by="Friday")
    draft = build_supplier_enquiry(company="KONNTO client", material="cement", quantity="100 bags", delivery_location="Project site", required_by="Friday", specifications="43 grade")
    assert "GST/tax details" in draft and "freight/transport charges" in draft and "43 grade" in draft


def test_followup_asks_for_transporter_details_and_tracking():
    draft = build_followup_message(company="Company", order_reference="PO-42", ask_for=("invoice copy", "delivery ETA"))
    assert "transporter" in draft.lower() and "phone number" in draft and "LR reference" in draft


def test_purchase_is_blocked_until_owner_approval():
    tasks = next_procurement_actions({"quote_received": True, "owner_approved": False})
    approval = next(item for item in tasks if item["kind"] == "request_owner_approval")
    assert approval["blocks_purchase"] is True
    assert not any(item["kind"] == "prepare_purchase_order" for item in tasks)


def test_missing_transporter_and_delivery_evidence_generate_followups():
    kinds = {item["kind"] for item in next_procurement_actions({"dispatch_confirmed": True})}
    assert "request_transporter_details" in kinds and "delivery_status_check" in kinds


def test_owner_brief_labels_unknowns_and_missing_documents():
    brief = owner_procurement_brief({"material": "steel", "delivery_confirmed": False, "documents": []})
    assert brief["last_verified_location"] == "Unknown—not verified"
    assert brief["transporter_phone"] == "Not provided" and brief["delivery"] == "Not confirmed"
    assert brief["missing_documents"] == list(DOCUMENT_CHECKLIST)


def test_overdue_delivery_creates_owner_escalation():
    tasks = next_procurement_actions({"due_at": "2026-12-01T12:00:00Z", "delivery_confirmed": False}, now=datetime(2026, 12, 6, tzinfo=timezone.utc))
    assert any(item["kind"] == "escalate_delay_to_owner" for item in tasks)
