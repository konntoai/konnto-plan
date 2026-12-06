# Live K-BRAIN analysis prompt integration

This change adds a structured analysis standard to the system prompt used by
K-BRAIN's understanding and response pipeline. It guides diagnosis, evidence
classification, competing causes, confidence, data gaps, recommendations,
risk, dependencies, accountable owner, due date, success criteria and verification.

The prompt is behavioral guidance only. It does not supply evidence, create source
references, verify truth, grant authority or execute actions. Existing backend
permissions, action lifecycle and approval checks remain authoritative.

The deterministic analysis policy helper is available separately; this prompt
does not claim to produce a machine-validated structured diagnosis in every
response. Live model behavior requires integration tests against the configured
provider and real authorised evidence packets.
