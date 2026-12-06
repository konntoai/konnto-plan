from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from core import db, iso, new_id, get_ctx, has_scope, is_owner, audit
from kbrain_procurement_autopilot import owner_procurement_brief
from kbrain_procurement_orchestration import apply_procurement_event, build_owner_update

router = APIRouter(prefix="/api/procurement", tags=["procurement"])


def _can_manage(member: dict) -> bool:
    return is_owner(member) or has_scope(member, "team_work")


def _can_read_money(member: dict) -> bool:
    return is_owner(member) or has_scope(member, "money")


class ProcurementIn(BaseModel):
    material: str = Field(min_length=2, max_length=240)
    quantity: str = Field(min_length=1, max_length=100)
    specification: str = Field(default="", max_length=2000)
    delivery_location: str = Field(min_length=2, max_length=500)
    required_by: Optional[str] = Field(default=None, max_length=80)
    supplier_name: Optional[str] = Field(default=None, max_length=240)
    supplier_contact: Optional[str] = Field(default=None, max_length=100)
    order_reference: Optional[str] = Field(default=None, max_length=100)
    budget_amount: Optional[float] = Field(default=None, ge=0)
    currency: str = Field(default="INR", max_length=3)


class ProcurementEventIn(BaseModel):
    kind: str = Field(min_length=3, max_length=60)
    source_ref: str = Field(min_length=3, max_length=200)
    actor: str = Field(default="company_user", max_length=80)
    values: Dict[str, Any] = Field(default_factory=dict)


@router.get("")
async def list_procurements(status: Optional[str] = Query(default=None), ctx: dict = Depends(get_ctx)):
    member, org = ctx["member"], ctx["org"]
    query = {"org_id": org["org_id"], "deleted": {"$ne": True}}
    if status:
        query["stage"] = status
    if not _can_manage(member):
        query["$or"] = [{"created_by": member["member_id"]}, {"owner_id": member["member_id"]}, {"assignee_id": member["member_id"]}]
    rows = await db.procurements.find(query, {"_id": 0}).sort("updated_at", -1).to_list(100)
    if not _can_read_money(member):
        rows = [{**row, "quote_amount": None, "budget_amount": None, "amount_hidden": True} for row in rows]
    return {"procurements": rows}


@router.post("")
async def create_procurement(body: ProcurementIn, ctx: dict = Depends(get_ctx)):
    member, org = ctx["member"], ctx["org"]
    if not _can_manage(member):
        raise HTTPException(403, "Owner or team-work authority is required to create a procurement record.")
    record = {
        "procurement_id": new_id("proc"), "org_id": org["org_id"], "created_by": member["member_id"],
        "owner_id": member["member_id"], "material": body.material.strip(), "quantity": body.quantity.strip(),
        "specification": body.specification.strip(), "delivery_location": body.delivery_location.strip(),
        "required_by": body.required_by, "supplier_name": body.supplier_name, "supplier_contact": body.supplier_contact,
        "order_reference": body.order_reference or new_id("PO"), "budget_amount": body.budget_amount,
        "currency": body.currency.upper(), "stage": "request_created", "owner_approved": False,
        "quote_received": False, "purchase_order_sent": False, "invoice_received": False,
        "dispatch_confirmed": False, "delivery_confirmed": False, "documents": [],
        "event_history": [], "open_actions": ["Verify supplier contact", "Request quotation"],
        "exceptions": [], "deleted": False, "created_at": iso(), "updated_at": iso(),
    }
    await db.procurements.insert_one(dict(record))
    await audit(org["org_id"], member["member_id"], "procurement_created", {"procurement_id": record["procurement_id"]})
    record.pop("_id", None)
    return {"ok": True, "procurement": record}


@router.get("/{procurement_id}")
async def get_procurement(procurement_id: str, ctx: dict = Depends(get_ctx)):
    member, org = ctx["member"], ctx["org"]
    query = {"procurement_id": procurement_id, "org_id": org["org_id"], "deleted": {"$ne": True}}
    if not _can_manage(member):
        query["$or"] = [{"created_by": member["member_id"]}, {"owner_id": member["member_id"]}, {"assignee_id": member["member_id"]}]
    record = await db.procurements.find_one(query, {"_id": 0})
    if not record:
        raise HTTPException(404, "Procurement record not found in this organisation or you lack access.")
    if not _can_read_money(member):
        record["quote_amount"] = None
        record["budget_amount"] = None
        record["amount_hidden"] = True
    return {"procurement": record, "owner_brief": owner_procurement_brief(record)}


@router.post("/{procurement_id}/events")
async def add_procurement_event(procurement_id: str, body: ProcurementEventIn, ctx: dict = Depends(get_ctx)):
    member, org = ctx["member"], ctx["org"]
    if not _can_manage(member):
        raise HTTPException(403, "Owner or team-work authority is required to record procurement events.")
    query = {"procurement_id": procurement_id, "org_id": org["org_id"], "deleted": {"$ne": True}}
    record = await db.procurements.find_one(query, {"_id": 0})
    if not record:
        raise HTTPException(404, "Procurement record not found.")
    event = body.model_dump()
    try:
        updated = apply_procurement_event(record, event)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    updated["updated_at"] = iso()
    result = await db.procurements.update_one(query, {"$set": {key: value for key, value in updated.items() if key != "procurement_id"}})
    if not result.modified_count:
        raise HTTPException(409, "Procurement changed; reload and retry.")
    await audit(org["org_id"], member["member_id"], "procurement_event_recorded", {"procurement_id": procurement_id, "event_kind": body.kind, "source_ref": body.source_ref})
    return {"ok": True, "event": updated.get("event_history", [])[-1], "procurement": updated,
            "owner_update_draft": build_owner_update(updated, event_label=body.kind)}
