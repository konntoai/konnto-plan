# K-BRAIN Business Discovery & Adaptive Planning

This phase moves beyond a fixed industry playbook by adding discovery-question generation, a generic workflow planning scaffold and connector capability matching.

## Discovery
Questions are selected from missing business-profile fields: description, goals, recurring workflow, roles, partner dependencies, systems/channels, approval boundaries and success criteria. The business can use its own terminology and partner types; there is no closed vertical list.

## Planning
A request is converted into a draft sequence: clarify goal, map roles/dependencies, inspect systems/permissions/evidence, prepare tasks and communication drafts, execute only authorised work, then gather evidence and brief the owner. The current deterministic helper is scaffolding only; it does not infer a complete process or use an LLM to conduct discovery.

## Connectivity matching
A requested role/purpose is compared against declared connector capability metadata. Matching means only a candidate connector exists; it does not mean the service is configured, authenticated, consented or reachable. Missing capabilities are surfaced as connector gaps, not hidden or invented.

## Next production steps
Persist discovery/profile state per tenant; add a controlled LLM discovery-and-planning layer with evidence refs and confidence; expose authenticated APIs; implement connector registry and OAuth/credential vault; add permission scopes and owner approval; then queue durable workflow jobs and verify results through source evidence. Add Mongo/auth integration tests and connector sandbox tests before release. No production deployment is performed in this change.
