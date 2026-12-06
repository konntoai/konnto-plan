"""Permission-scoped K-BRAIN business outcome records and attestations."""
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from core import db, iso, new_id, get_ctx, has_scope, is_owner
from kbrain_outcome_verification import build_outcome_record, assess_outcome_evidence, outcome_status_from_assessment\nfrom kbrain_outcome_learning import build_verified_outcome_learning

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


class EvidenceIn(BaseModel):
    source_type: str = Field(pattern="^(work|pcm)$")
    source_id: str = Field(min_length=3, max_length=200)
    evidence_kind: str = Field(min_length=2, max_length=80)


@router.post("/{outcome_id}/evidence")
async def attach_system_evidence(outcome_id: str, body: EvidenceIn, ctx: dict = Depends(get_ctx)):
    member, org = ctx["member"], ctx["org"]
    if not _can_manage(member):
        raise HTTPException(403, "Only owner or team-work authority can attach system evidence.")
    record = await db.outcomes.find_one({
        "outcome_id": outcome_id, "org_id": org["org_id"], "deleted": {"$ne": True}
    }, {"_id": 0})
    if not record:
        raise HTTPException(404, "Outcome not found.")

    if body.source_type == "work":
        source = await db.items.find_one({
            "item_id": body.source_id, "org_id": org["org_id"], "deleted": {"$ne": True}
        }, {"_id": 0})
        if not source:
            raise HTTPException(404, "Work item not found in this organisation.")
        if str(source.get("status", "")).lower() not in ("done", "completed", "closed"):
            raise HTTPException(409, "Work item is not marked complete; it cannot verify this outcome.")
        source_title = source.get("title", "")
        source_updated = source.get("updated_at") or source.get("completed_at")
    else:
        source = await db.pcm_instructions.find_one({
            "instruction_id": body.source_id, "org_id": org["org_id"], "deleted": {"$ne": True}
        }, {"_id": 0})
        if not source:
            raise HTTPException(404, "PCM instruction not found in this organisation.")
        if source.get("status") != "completed":
            raise HTTPException(409, "PCM instruction is not completed; it cannot verify this outcome.")
        source_title = source.get("title", "")
        source_updated = source.get("updated_at")

    evidence = {
        "source_ref": f"{body.source_type}:{body.source_id}",
        "kind": body.evidence_kind.strip(),
        "verification": "system_evidence",
        "source_title": source_title,
        "source_updated_at": source_updated,
        "attached_by": member["member_id"],
        "attached_at": iso(),
    }
    existing = record.get("verification", {}).get("evidence", [])
    if any(row.get("source_ref") == evidence["source_ref"] and row.get("kind") == evidence["kind"] for row in existing):
        return {"ok": True, "duplicate": True, "evidence": evidence}

    assessment = assess_outcome_evidence(
        evidence=existing + [evidence],
        required_kinds=record.get("evidence_requirements") or [],
        disputed=record.get("status") == "disputed",
    )
    status = outcome_status_from_assessment(assessment)
    result = await db.outcomes.update_one(
        {"outcome_id": outcome_id, "org_id": org["org_id"], "deleted": {"$ne": True}},
        {"$set": {
            "verification.status": assessment["status"],
            "verification.reason": assessment["reason"],
            "verification.evidence": assessment["evidence"],
            "verification.missing_kinds": assessment["missing_kinds"],
            "verification.verified_at": iso() if assessment["verified"] else None,
            "verification.verified_by": "system_evidence" if assessment["verified"] else None,
            "status": status,
            "updated_at": iso(),
        }},
    )
    if not result.modified_count:
        raise HTTPException(409, "Outcome changed; reload and try again.")
    return {"ok": True, "status": status, "verified": assessment["verified"],
            "missing_kinds": assessment["missing_kinds"], "evidence": evidence}


class OutcomeLearningIn(BaseModel):
    actual_result: str = Field(min_length=3, max_length=1000)
    root_cause: str = Field(default="", max_length=1000)
    correction_or_followup: str = Field(default="", max_length=1000)


@router.post("/{outcome_id}/learn")
async def learn_from_verified_outcome(outcome_id: str, body: OutcomeLearningIn, ctx: dict = Depends(get_ctx)):
    member, org = ctx["member"], ctx["org"]
    if not _can_manage(member):
        raise HTTPException(403, "Only owner or team-work authority can create verified business learning.")
    outcome = await db.outcomes.find_one({
        "outcome_id": outcome_id, "org_id": org["org_id"], "deleted": {"$ne": True}
    }, {"_id": 0})
    if not outcome:
        raise HTTPException(404, "Outcome not found.")
    if outcome.get("status") != "verified" or outcome.get("verification", {}).get("status") != "verified":
        raise HTTPException(409, "Only independently verified outcomes can be added to K-Memory learning.")
    existing = await db.knowledge.find_one({
        "org_id": org["org_id"], "outcome_id": outcome_id,
        "category": "verified_outcome_learning", "deleted": {"$ne": True}
    }, {"_id": 0, "fact_id": 1})
    if existing:
        return {"ok": True, "duplicate": True, "learning_id": existing["fact_id"]}
    learning = build_verified_outcome_learning(
        learning_id=new_id("learn"), outcome=outcome, created_by=member["member_id"],
        created_at=iso(), actual_result=body.actual_result,
        root_cause=body.root_cause, correction=body.correction_or_followup,
    )
    await db.knowledge.insert_one(dict(learning))
    learning.pop("_id", None)
    return {"ok": True, "learning": learning}
