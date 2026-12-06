from datetime import datetime, timezone

import pytest

from kbrain_procurement_orchestration import apply_procurement_event, build_owner_update, schedule_procurement_work


def test_event_requires_supported_kind_and_source_ref():
    with pytest.raises(ValueError):
        apply_procurement_event({}, {"kind": "invoice_received"})
    with pytest.raises(ValueError):
        apply_procurement_event({}, {"kind": "made_up", "source_ref": "supplier-chat-1"})


def test_transporter_event_records_contact_and_source_timestamp():
    result = apply_procurement_event({"order_reference": "PO-9"}, {
        "kind": "transporter_details_received", "source_ref": "supplier-message-123",
        "values": {"transporter_name": "ABC Logistics", "transporter_phone": "+91-0000000000", "tracking_reference": "LR-44", "eta": "tomorrow"}
    }, at=datetime(2026, 12, 6, tzinfo=timezone.utc))
    assert result["transporter_name"] == "ABC Logistics"
    assert result["tracking_reference"] == "LR-44"
    assert result["last_update_source"] == "supplier-message-123"
    assert result["event_history"][-1]["reported_at"].startswith("2026-12-06")


def test_delivery_location_from_message_is_not_claimed_verified():
    result = apply_procurement_event({}, {"kind": "delivery_status_update", "source_ref": "transport-chat",
                                      "values": {"last_reported_location": "near Siliguri", "eta": "6pm"}})
    assert result["last_reported_location"] == "near Siliguri"
    assert result["last_verified_location"] == "Unknown—not independently verified"


def test_schedule_due_supplier_followup_and_owner_digest():
    record = {"order_reference": "PO-2", "supplier_contact_verified": True,
              "created_at": "2026-12-04T00:00:00Z", "last_supplier_contact_at": "2026-12-04T00:00:00Z",
              "last_owner_digest_at": "2026-12-04T00:00:00Z", "delivery_confirmed": False}
    tasks = schedule_procurement_work(record, now=datetime(2026, 12, 6, tzinfo=timezone.utc))
    kinds = {task["kind"] for task in tasks}
    assert "supplier_followup_due" in kinds
    assert "owner_status_digest_due" in kinds


def test_owner_update_includes_transporter_unknown_location_and_docs():
    message = build_owner_update({"order_reference": "PO-7", "material": "cement"}, event_label="Invoice requested")
    assert "Transporter: Not identified" in message
    assert "Location: Unknown—not verified" in message
    assert "Missing documents:" in message
    assert "Change: Invoice requested" in message
