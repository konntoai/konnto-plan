# K-BRAIN evidence-aware analysis policy

This module normalizes model-proposed analysis into a bounded structured brief.
It is a deterministic policy helper; it does not itself establish truth or
replace organisation/member authorization.

## Claim discipline
- Supported facts require source references present in the authorised evidence set.
- A purported fact without an allowed source is downgraded to a hypothesis.
- Hypothesis, inference, estimate and unknown remain distinct categories.
- Confidence is constrained; unsupported high confidence is reduced.

## Recommendation discipline
Every recommendation has an action, rationale, expected impact, impact level,
risks, dependencies, owner, due date, source references, approval boundary and
a recommendation-only lifecycle status.
High/critical impact sets approval_required. This does not perform the approval
or execute the action; backend approval/action policy remains authoritative.

## Limits
The helper does not verify that evidence is current, sufficient, non-conflicting,
or independently correct. Callers must pass only authorised source references,
present relevant evidence and check stale/conflicting records. Production integration,
UI rendering, monitoring and end-to-end tests are separate release gates.
