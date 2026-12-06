# K-BRAIN release readiness gates

This fail-closed helper lists the evidence expected before a production release:
unit/integration coverage, tenant isolation, negative authorization, prompt injection,
provider contracts, evidence-quality evaluations, durable action and notification
failure handling, migration/rollback, dependency/secrets scan, observability,
restore drill, staging smoke and release-owner signoff.

It only evaluates supplied gate results. It does not independently prove test execution,
audit quality, live infrastructure, deployment correctness or production readiness.
A release pipeline should collect immutable artifacts/results from each gate and
require designated reviewers to approve security and operational evidence.
