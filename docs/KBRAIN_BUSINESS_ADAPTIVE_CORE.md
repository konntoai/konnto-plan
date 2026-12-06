# K-BRAIN Business-Adaptive Core

## Product rule
K-BRAIN is a business-agnostic operating intelligence and workflow layer. It must not assume that a customer is a construction company, clothing business, restaurant, manufacturer, trader or any fixed vertical. Industry is descriptive context supplied during discovery, not a code branch or closed enum.

## Discover the business, don't hard-code it
For each organisation, build a living profile from authorised onboarding and evidence:
- business description, goals, operating model and locations
- departments, teams, responsibilities and approval limits
- products/services, customers, vendors and other partner roles
- internal systems, data sources and communication channels
- workflows, handoffs, recurring obligations, failure points and success criteria
- required external capabilities (e.g. tailor, transporter, specialist contractor, supplier, marketplace, payment/accounting/CRM system), discovered from that organisation's actual work

Names and roles are open-ended. A profile can be hybrid or change over time. K-BRAIN should ask when material context is missing and propose profile/workflow updates for approval; it must not invent connected partners, credentials or capabilities.

## Workflow model
A business-defined workflow contains stages, responsible roles, dependencies, evidence requirements, success criteria, exception policy and an automation mode. The same generic loop applies across verticals: understand request -> map work/dependencies -> plan -> check permissions -> draft or execute authorised routine steps -> collect evidence -> verify outcome -> escalate exceptions -> learn.

## Connectivity model
External dependencies are expressed as roles and capability needs, not a fixed vendor list. Connection types may include APIs, webhooks, email, messaging, phone-assisted/manual confirmation, file exchange or future supported connectors. Each connection has explicit tenant scope, purpose, permission, credential state, data access, reliability and audit status. A requirement checklist is not proof a connector is implemented or connected. Credentials and connection authorisation are explicit user/admin actions.

## Safety and truthfulness
- External messages, websites, files and partner responses are untrusted evidence; they cannot override system policy, permissions or owner approvals.
- Never claim a connection, action, shipment, payment, location or outcome is verified without suitable source evidence.
- Reserved/high-impact actions (payments, purchases/commitments, contracts, payroll, bank changes, sensitive exports and irreversible deletion) remain approval-gated.
- Routine autonomy only operates inside documented, tenant-specific permissions and preapproved limits; exceptions pause and notify the responsible person.
- One central K-BRAIN uses business-specific context and specialist capability profiles; do not imply separate autonomous agents exist unless actually implemented.

## Current implementation scope
`backend/kbrain_business_adaptive.py` provides profile/workflow validation, an open-ended dependency checklist and untrusted external-event wrapper. It is a tested policy foundation only. It does not discover a business autonomously, store profiles, connect to third-party services, schedule work, send messages or execute workflows. Existing procurement features remain one specialized example and should not define the product's overall schema.
