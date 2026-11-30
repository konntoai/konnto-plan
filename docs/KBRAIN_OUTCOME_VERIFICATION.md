# K-BRAIN outcome verification policy

## Purpose

K-BRAIN must distinguish a commitment being recorded from its expected business
outcome actually being achieved. A model-generated sentence, an action-card
completion, or a person's uncorroborated "done" message is not independent proof.

## States

- `pending`: commitment recorded; work has not yet reached verification.
- `awaiting_evidence`: evidence is absent or one or more required evidence kinds
  have not been supplied.
- `verified`: the required authorised system evidence is present and no dispute
  is recorded.
- `failed`: reserved for a future verifier that has explicit evidence that the
  expected outcome was not achieved.
- `disputed`: conflicting evidence or an explicit dispute requires human review.
- `needs_review`: malformed or unsupported state; fail closed.

## Evidence rules

Each evidence item must carry a source reference and evidence kind. Only evidence
marked `system_evidence` can satisfy a required evidence kind. User attestations
are retained separately and never silently upgraded to independent verification.
The caller must enforce organisation/member permissions, source freshness and
source integrity before passing records to this pure policy module.

## Current scope and limitations

This change adds a tested policy and record builder only. It does not yet create
a database collection, API, UI, cron verifier, notification, or automatic K-Memory
learning. Those integrations must be implemented separately and must preserve
the authority boundary: K-BRAIN checks; the owner decides.
