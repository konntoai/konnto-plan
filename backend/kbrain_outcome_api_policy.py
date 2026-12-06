"""Permission query policy helpers used by API routes; pure and testable."""
def outcomes_query(org_id: str, member_id: str, can_manage: bool, status: str | None = None) -> dict:
    query = {"org_id": org_id, "deleted": {"$ne": True}}
    if status:
        query["status"] = status
    if not can_manage:
        query["$or"] = [{"owner_id": member_id}, {"created_by": member_id}]
    return query


def outcome_source_query(org_id: str, source_id: str, source_type: str) -> dict:
    if source_type == "work":
        return {"item_id": source_id, "org_id": org_id, "deleted": {"$ne": True}}
    if source_type == "pcm":
        return {"instruction_id": source_id, "org_id": org_id, "deleted": {"$ne": True}}
    raise ValueError("unsupported outcome evidence source type")
