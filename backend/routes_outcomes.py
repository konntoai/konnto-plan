"""Permission-scoped K-BRAIN business outcome records and attestations."""
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from core import db, iso, new_id, get_ctx, has_scope, is_owner
from kbrain_outcome_verification import build_outcome_record

router = APIRouter(prefix="/api/outcomes", tags=["outcomes"])


class OutcomeIn(BaseModel):
    title: str = Field(min_length=3, max_length=240)
    expected_outcome: str = Field(min_length=3, max_length=1000)
    owner_id: Optional[str] = None
    due_at: Optional[str] = None
    evidence_requirements: List[str] = Field(default_factory=list, max_length=20)
    dependencies: List[str] = Field(default_factory=list, max_length=50)
    source_refs: List[str] = Field(default_factory=list, max_length=20)


class AttestationIn(BaseModel):
    note: str = Field(min_length=2, max_length=2000)
    source_ref: Optional[str] = Field(default=None, max_length=200)
    claimed_result: str = Field(default="completed", pattern="^(completed|blocked|not_completed)$")


def _can_manage(member: dict) -> bool:
    return is_owner(member) or has_scope(member, "team_work")


@router.get("")
async def list_outcomes(status: Optional[str] = Query(default=None), ctx: dict = Depends(get_ctx)):
    member, org = ctx["member"], ctx["org"]
    query = {"org_id": org["org_id"], "deleted": {"$ne": True}}
    if status:
        if status not in ("pending", "awaiting_evidence", "verified", "failed", "disputed", "needs_review"):
            raise HTTPException(400, "Invalid outcome status.")
        query["status"] = status
    if not _can_manage(member):
        query["$or"] = [{"owner_id": member["member_id"]}, {"created_by": member["member_id"]}]
    records = await db.outcomes.find(query, {"_id": 0}).sort("created_at", -1).to_list(200)
    return {"outcomes": records}


@router.post("")
async def create_outcome(body: OutcomeIn, ctx: dict = Depends(get_ctx)):
    member, org = ctx["member"], ctx["org"]
    if not _can_manage(member):
        raise HTTPException(403, "You need owner or team-work authority to record a business outcome.")
    owner_id = body.owner_id or member["member_id"]
    if owner_id != member["member_id"]:
        target = await db.members.find_one({
            "member_id": owner_id, "org_id": org["org_id"], "status": "active"
        }, {"_id": 0, "member_id": 1})
        if not target:
            raise HTTPException(404, "Outcome owner must be an active member of this organisation.")
    record = build_outcome_record(
        outcome_id=new_id("outcome"), org_id=org["org_id"],
        title=body.title, expected_outcome=body.expected_outcome,
        owner_id=owner_id, created_by=member["member_id"], created_at=iso(),
        due_at=body.due_at, evidence_requirements=body.evidence_requirements,
        dependencies=body.dependencies, source_refs=body.source_refs,
    )
    record["attestations"] = []
    await db.outcomes.insert_one(dict(record))
    return {"ok": True, "outcome": record}


@router.post("/{outcome_id}/attest")
async def attest_outcome(outcome_id: str, body: AttestationIn, ctx: dict = Depends(get_ctx)):
    member, org = ctx["member"], ctx["org"]
    record = await db.outcomes.find_one({
        "outcome_id": outcome_id, "org_id": org["org_id"], "deleted": {"$ne": True}
    }, {"_id": 0})
    if not record:
        raise HTTPException(404, "Outcome not found.")
    if not _can_manage(member) and record.get("owner_id") != member["member_id"]:
        raise HTTPException(403, "You may attest only outcomes assigned to you.")
    attestation = {
        "attestation_id": new_id("attest"),
        "member_id": member["member_id"],
        "created_at": iso(),
        "claimed_result": body.claimed_result,
        "note": body.note.strip(),
        "source_ref": body.source_ref,
        "verification": "user_attested",
    }
    result = await db.outcomes.update_one(
        {"outcome_id": outcome_id, "org_id": org["org_id"], "deleted": {"$ne": True}},
        {"$push": {"attestations": attestation},
         "$set": {"status": "disputed" if body.claimed_result != "completed" else "awaiting_evidence",
                  "updated_at": iso(),
                  "verification.status": "not_verified",
                  "verification.reason": "user_attestation_is_not_independent_evidence"}},
    )
    if not result.modified_count:
        raise HTTPException(409, "Outcome changed; reload and try again.")
    return {"ok": True, "attestation": attestation, "verified": False,
            "message": "Recorded as a user attestation. Independent evidence is still required."}
