"""Release-gate policy helpers for K-BRAIN production readiness.

This module describes checks that CI/release automation can enforce. It does not
claim that a checklist is itself a security audit or production certification.
"""
from typing import Any

REQUIRED_GATES = (
    "unit_tests",
    "integration_tests",
    "tenant_isolation_tests",
    "authorization_negative_tests",
    "prompt_injection_tests",
    "provider_contract_tests",
    "evidence_quality_eval",
    "action_idempotency_tests",
    "notification_failure_tests",
    "migration_and_rollback_review",
    "secrets_and_dependency_scan",
    "observability_and_alerts",
    "backup_restore_drill",
    "staging_smoke_test",
    "release_owner_approval",
)


def evaluate_release_gates(results: dict[str, Any]) -> dict:
    """Fail closed: missing, non-true or non-passing gate entries block release."""
    missing = [gate for gate in REQUIRED_GATES if gate not in results]
    failed = [gate for gate in REQUIRED_GATES if gate in results and results[gate] not in (True, "passed", "PASS")]
    return {
        "release_allowed": not missing and not failed,
        "status": "release_candidate" if not missing and not failed else "blocked",
        "missing_gates": missing,
        "failed_gates": failed,
        "warning": "This gate evaluator checks declared results only; it cannot verify that tests/audits were genuinely performed.",
    }


def redact_failure_details(value: Any, max_chars: int = 1200) -> str:
    """Bound failure text before it is shown in a user-facing release report."""
    if value is None:
        return ""
    text = str(value)
    for marker in ("EMERGENT_LLM_KEY=", "MONGO_URL=", "JWT_SECRET=", "API_KEY="):
        if marker in text:
            prefix, _, rest = text.partition(marker)
            secret, _, suffix = rest.partition("\\n")
            text = prefix + marker + "[REDACTED]" + suffix
    return text[:max_chars]
