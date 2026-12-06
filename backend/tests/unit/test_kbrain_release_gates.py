from kbrain_release_gates import REQUIRED_GATES, evaluate_release_gates, redact_failure_details


def test_missing_gate_blocks_release():
    result = evaluate_release_gates({"unit_tests": True})
    assert result["release_allowed"] is False
    assert result["status"] == "blocked"
    assert "tenant_isolation_tests" in result["missing_gates"]


def test_all_gates_pass_required_to_allow_candidate():
    result = evaluate_release_gates({gate: "passed" for gate in REQUIRED_GATES})
    assert result["release_allowed"] is True
    assert result["status"] == "release_candidate"


def test_failed_gate_blocks_even_if_others_pass():
    results = {gate: True for gate in REQUIRED_GATES}
    results["backup_restore_drill"] = False
    assert evaluate_release_gates(results)["release_allowed"] is False


def test_failure_details_are_bounded_and_known_secrets_redacted():
    text = redact_failure_details("EMERGENT_LLM_KEY=supersecret\\nerror")
    assert "supersecret" not in text
    assert "[REDACTED]" in text
    assert len(redact_failure_details("x" * 3000)) == 1200
