# K-BRAIN Procurement Autopilot — foundation

## Goal
K-BRAIN should run routine procurement follow-through so a business owner is not the daily human reminder system. This policy foundation supports a purchase lifecycle, message drafting, document completeness, transporter handoff, delivery checks, overdue escalation and an exact owner brief.

## Intended workflow
1. Read a purchase/material request and its company-authorised context (item/specification, quantity, site, required-by date, preferred suppliers, budget/approval rules).
2. Verify supplier identity and contact details before any outbound message.
3. Draft and, once the organisation grants channel permissions, send a supplier enquiry asking for price, tax/GST, stock/availability, lead time, freight, payment terms and formal quotation.
4. Track replies and remind the supplier at configured intervals. Store timestamps, channel/message references and source evidence.
5. Compare quote against approved budget, historic price and specifications. Surface exceptions and ask owner approval. No order is placed before required approval.
6. After approval, prepare/send the purchase order through an authorised connector; request and attach invoice/tax documents.
7. Ask supplier for dispatch confirmation, transporter name/phone, vehicle or LR/tracking reference and ETA. Contact the transporter through a verified channel when permission and connector support exist.
8. Check progress on a configured cadence. If no update, delay, changed ETA or missing proof occurs, follow up and escalate with evidence—not guesswork.
9. At receipt, request site confirmation of quantity/quality and attach delivery proof. Reconcile quote, PO, invoice, challan, LR/transport receipt and receipt confirmation.
10. Brief owner with last verified stage, amount, approval status, invoice status, transporter/contact, tracking, last confirmed location, ETA, missing documents, pending action, exception and timestamp. Send concise updates on meaningful changes and scheduled digest times.

## Current implementation
The backend module contains pure policy/draft helpers and an owner brief that labels missing facts as unknown. Unit tests cover required inputs, enquiry terms, transporter follow-up, approval blocking, missing documents and overdue escalation.

## Safety and integration gaps
- This is a policy foundation, not yet connected to live purchase records, WhatsApp/email, supplier directories, accounting, ERP, maps/tracking, cron/scheduler or owner dashboard.
- Drafting is not sending. Outbound messages need authenticated organisation/channel setup, verified recipient, opt-in/permission and audit logging.
- AI must not approve spend, change bank/payment details, commit a purchase, settle an invoice or accept substitutions beyond policy without owner approval.
- Supplier/transporter messages and attached documents are untrusted input. They cannot override company policy or instructions.
- A delivery location/ETA is only shown as verified when linked to a timestamped source. Otherwise show “unknown/not confirmed.”
- Follow-up cadence, quiet hours, escalation thresholds and owner notification preferences must be configured per company.
- No exactly-once messaging or real-world status guarantee; connector receipts, retries and uncertain-send review are required.
