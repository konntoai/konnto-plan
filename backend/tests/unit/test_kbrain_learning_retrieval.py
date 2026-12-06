import unittest

from kbrain_learning_retrieval import select_verified_learning, learning_to_context_source


def lesson(**overrides):
    row = {
        "fact_id": "learn-1", "outcome_id": "out-1", "org_id": "org-1",
        "category": "verified_outcome_learning",
        "evidence_type": "verified_system_outcome",
        "verification_status": "verified", "confidence": "evidence_backed",
        "lifecycle_status": "active", "evidence_refs": ["work:w1"],
        "evidence_snapshot": [{"source_ref": "work:w1", "verification": "system_evidence"}],
        "expected_result": "Expected", "actual_result": "Actual",
        "text": "Lesson summary",
    }
    row.update(overrides)
    return row


class LearningRetrievalTests(unittest.TestCase):
    def test_accepts_valid_org_local_verified_learning(self):
        self.assertEqual(select_verified_learning([lesson()], org_id="org-1"), [lesson()])

    def test_rejects_wrong_org_or_user_attested_record(self):
        wrong_org = lesson(org_id="org-2")
        user_only = lesson(evidence_type="user_confirmed_fact", confidence="user_attested")
        self.assertEqual(select_verified_learning([wrong_org, user_only], org_id="org-1"), [])

    def test_rejects_inactive_missing_or_mismatched_evidence(self):
        inactive = lesson(lifecycle_status="superseded")
        missing = lesson(evidence_refs=[])
        mismatch = lesson(evidence_refs=["work:other"])
        self.assertEqual(select_verified_learning([inactive, missing, mismatch], org_id="org-1"), [])

    def test_limits_and_deduplicates_by_outcome(self):
        rows = [lesson(fact_id="l1"), lesson(fact_id="l2")]
        self.assertEqual(len(select_verified_learning(rows, org_id="org-1", limit=1)), 1)
        duplicate = lesson(fact_id="l3")
        self.assertEqual(len(select_verified_learning([rows[0], duplicate], org_id="org-1")), 1)

    def test_context_source_labels_owner_supplied_root_cause(self):
        source = learning_to_context_source(lesson(root_cause="staffing", correction_or_followup="weekly review"), number=4)
        self.assertEqual(source["type"], "verified_outcome_learning")
        self.assertIn("Owner-supplied root cause", source["snippet"])
        self.assertIn("System evidence refs", source["snippet"])


if __name__ == "__main__":
    unittest.main()
