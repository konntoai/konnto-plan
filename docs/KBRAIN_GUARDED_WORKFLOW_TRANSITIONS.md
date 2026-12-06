# Guarded Draft-to-Approval Transitions

Pure policy functions define draft submission, approval and cancellation. They enforce tenant matching, expected source state and explicit discovery/connector blockers. Approval does not itself authorize external actions. Reserved/high-impact actions are rejected from this generic transition and must use a separate action-specific approval path. This module does not write to Mongo or run a worker.
