from kbrain_outcome_api_policy import outcomes_query, outcome_source_query


def test_owner_or_team_work_query_stays_org_scoped():
    assert outcomes_query("org-a", "member-x", True) == {"org_id": "org-a", "deleted": {"$ne": True}}


def test_limited_member_query_restricts_to_owned_or_created_records():
    q = outcomes_query("org-a", "member-x", False, "pending")
    assert q["org_id"] == "org-a"
    assert q["status"] == "pending"
    assert q["$or"] == [{"owner_id": "member-x"}, {"created_by": "member-x"}]


def test_source_queries_always_include_org_and_deleted_filter():
    assert outcome_source_query("org-a", "work-1", "work") == {"item_id": "work-1", "org_id": "org-a", "deleted": {"$ne": True}}
    assert outcome_source_query("org-a", "pcm-1", "pcm") == {"instruction_id": "pcm-1", "org_id": "org-a", "deleted": {"$ne": True}}


def test_unknown_source_type_rejected():
    try:
        outcome_source_query("org-a", "x", "external")
    except ValueError:
        return
    assert False, "expected unsupported source type to fail"
