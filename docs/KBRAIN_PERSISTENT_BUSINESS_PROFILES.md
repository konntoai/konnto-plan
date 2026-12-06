# Persistent Business Profiles

This phase introduces a validated profile-document policy for K-BRAIN's future live discovery and workflow engine. Profiles are tenant-scoped and industry-neutral: business description, departments, open-ended partner roles, systems, communication channels and custom fields can evolve as a company changes.

Profile records carry schema version, update actor/time, deleted flag, source references and a draft/unreviewed versus owner-reviewed status. Review status is not a blanket action permission. A profile can describe a partner or connector need without claiming the partner is contacted or a system is connected.

The module includes a mandatory org-scoped query helper and rejects cross-tenant updates and unknown profile fields. It is currently a persistence-policy layer only; no Mongo routes or live profile storage are added in this PR. API integration must use existing authenticated `get_ctx`, owner/team-work authorization, org filters and audit patterns, and needs database/auth integration tests before merge/release.
