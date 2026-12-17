# Mini Product Requirements Document (PRD)

**Product:** Prewise Digital – Agentic AI Lead Automation
**Version:** 2.1
**Status:** Evaluated Prototype

## 1. Problem Statement

Businesses receive potential customer enquiries through multiple channels, such as websites and social media.

Manually reviewing, qualifying, prioritising, and tracking these enquiries takes time and can result in inconsistent decisions, missed opportunities, and duplicate records.

The goal is to build a centralized lead automation workflow that captures enquiries, extracts relevant information, evaluates lead quality, and recommends appropriate next actions while keeping uncertain or sensitive cases under human oversight.

## 2. Product Objective

Build a lead automation prototype that can:

- Capture leads from Instagram-style and website-style webhook payloads.
- Normalize incoming information into a common structure.
- Extract qualification details using structured AI extraction when available, with deterministic fallback.
- Validate extracted information using Pydantic schemas.
- Assign Hot, Warm, or Cold categories using a documented scoring rubric.
- Calculate a qualification-completeness confidence value.
- Detect duplicate leads and repeated webhook events.
- Store lead information and activity history in SQLite.
- Route leads according to qualification, confidence, and escalation rules.
- Generate personalized follow-up drafts and queue follow-up requests.
- Enforce opt-out and maximum follow-up rules.
- Create consultation booking requests for eligible Hot leads.
- Support controlled lead status updates.

## 3. Target Users

- Sales representatives
- Small and medium-sized businesses
- Business development teams
- Lead management teams

## 4. User Journey

1. A potential customer submits an enquiry.
2. The system receives the submission through an Instagram-style or website-style endpoint.
3. The incoming payload is normalized into a common lead structure.
4. Webhook idempotency and contact-based duplicate checks are performed.
5. The system attempts structured AI extraction when configured and available.
6. Extracted output is validated against a Pydantic schema. If AI extraction is unavailable or fails, deterministic extraction is used as a fallback.
7. The lead receives a score and a qualification-completeness confidence value.
8. The router checks escalation conditions and confidence before applying score-based routing.
9. Lead information, decisions, and activity history are stored in SQLite.
10. Eligible Warm leads can have a personalized follow-up draft generated and a follow-up request queued.
11. Eligible Hot leads can have a consultation booking request recorded through the booking API.
12. Opt-out, follow-up limits, booking eligibility, and idempotency rules are enforced.

## 5. Functional Requirements

| ID | Requirement | Priority | Implementation status |
|---|---|---|---|
| FR-01 | Capture Instagram-style leads | High | Implemented |
| FR-02 | Capture website-style leads | High | Implemented |
| FR-03 | Normalize incoming lead data | High | Implemented |
| FR-04 | Extract qualification fields | High | Structured AI integration with deterministic fallback |
| FR-05 | Validate structured extraction output | High | Implemented with Pydantic |
| FR-06 | Calculate lead scores | High | Implemented |
| FR-07 | Calculate qualification confidence | High | Implemented |
| FR-08 | Detect duplicate leads | High | Implemented using normalized contact details |
| FR-09 | Prevent repeated webhook processing | High | Implemented using event idempotency |
| FR-10 | Store leads in SQLite | High | Implemented |
| FR-11 | Maintain activity logs | Medium | Implemented |
| FR-12 | Route leads based on score and confidence | High | Implemented |
| FR-13 | Escalate sensitive and uncertain cases | High | Implemented as routing decisions |
| FR-14 | Validate lead status transitions | Medium | Implemented |
| FR-15 | Generate personalized follow-up drafts | High | Implemented using deterministic templates |
| FR-16 | Queue follow-up requests | High | Implemented; no external delivery worker |
| FR-17 | Enforce follow-up limits and opt-out | High | Implemented at queueing stage |
| FR-18 | Create consultation booking requests | Medium | Implemented for eligible Hot leads |
| FR-19 | Validate booking idempotency and timezones | Medium | Implemented |
| FR-20 | Create external calendar events and meeting links | Medium | Not implemented |

## 6. Non-Functional Requirements

- Maintainable Python code with separated application responsibilities.
- Validated API inputs and structured extraction outputs.
- Reliable database persistence for supported operations.
- Idempotent webhook, follow-up, and booking request handling.
- Clear error responses and fallback behaviour.
- Secure handling of environment variables and API credentials.
- Traceable qualification and routing decisions.
- Automated tests for important business rules.
- Human oversight for uncertain or sensitive cases.
- Consistent timezone handling for booking requests.

## 7. Lead Qualification and Scoring

The prototype evaluates five factors:

| Factor | Points |
|---|---:|
| Requirement identified | 25 |
| Explicit budget provided | 25 |
| Timeline provided | 20 |
| Decision-maker confirmed | 20 |
| Email or phone available | 10 |
| **Maximum** | **100** |

Lead categories:

- **Hot:** 70–100 points
- **Warm:** 40–69 points
- **Cold:** 0–39 points

The system also calculates confidence from the completeness of four qualification fields: requirement, budget, timeline, and decision-maker information.

Confidence is a completeness heuristic, not a calibrated probability.

## 8. Routing and Human Review

Routing follows a priority-based decision process:

1. Sensitive situations, complaints, legal concerns, fraud or abuse indicators, and explicit requests for human assistance are escalated to Human Review.
2. Leads below the configured confidence threshold of 0.70 are routed to Human Review.
3. Remaining Hot leads are routed to Qualified.
4. Remaining Warm leads are routed to Follow-up.
5. Remaining Cold leads are routed to Nurture.

The router returns the recommended action and handover metadata. Actual employee notification and external communication are not connected.

## 9. Follow-up and Opt-out Requirements

The prototype provides an API to generate and queue follow-up requests.

- Personalized drafts are generated using deterministic templates.
- Each queued follow-up requires an idempotency key.
- Duplicate follow-up requests are not created.
- A maximum of two follow-ups is enforced.
- New follow-up requests are blocked for opted-out leads.
- Follow-up requests are stored with a `QUEUED` status.
- Draft responses are marked `DRAFT` and `NOT_SENT`.

`QUEUED` means the request has been recorded. It does not mean an email, SMS, or social media message has been delivered. A delivery worker and external messaging integration remain future work.

## 10. Consultation Booking Requests

The prototype supports consultation booking requests for eligible Hot leads.

The booking workflow:

- Checks that the lead exists.
- Rejects opted-out leads.
- Requires a Hot lead with confidence at or above 0.70.
- Requires a timezone-aware future date and time.
- Normalizes the submitted time to UTC for storage.
- Prevents duplicate requests using an idempotency key.
- Records booking activity.

The booking endpoint creates a request with `REQUESTED` status. It does not create a real calendar event, confirm an appointment, or generate a Teams or Google Meet meeting link.

## 11. Success Metrics

| Metric | Latest prototype result |
|---|---:|
| Synthetic classification accuracy | 93.33% (28/30) |
| Hot-class recall | 100% |
| Extraction field-value agreement | 100% (150/150 comparisons) |
| Extraction exact-match agreement | 100% (30/30 records) |
| Routing evaluation | 100% (34/34 cases) |
| Dataset routing cases | 30 |
| Independent routing policy cases | 4 |
| Synthetic duplicate detection | 100% |
| Automated test suite | 83 passed |

These are results from a small synthetic evaluation and automated tests. They are not production accuracy, conversion, or business performance metrics.

The extraction labels were manually prepared after reviewing the deterministic extractor. All expected location values in the current dataset are empty, so the location result does not demonstrate positive location extraction capability.

## 12. Current Scope and Limitations

The current prototype includes:

- FastAPI webhook endpoints for two simulated lead sources.
- Common lead normalization.
- Structured AI extraction integration with Pydantic validation and deterministic fallback.
- Rule-based scoring and confidence calculation.
- SQLite persistence and activity logging.
- Same-source and cross-source duplicate detection.
- Webhook, follow-up, and booking idempotency.
- Human-review routing metadata.
- Lead status transition validation.
- Deterministic personalized follow-up drafts.
- Follow-up queueing, follow-up limits, and opt-out enforcement.
- Consultation booking request management with UTC normalization.
- Synthetic evaluation scripts and automated tests.

The current prototype does not include:

- Verified live LLM extraction against an active provider account.
- Live Instagram or website platform integration.
- External CRM synchronization.
- Actual employee notifications or assignment.
- Real Teams or Google Meet consultation booking.
- Actual email or SMS follow-up delivery.
- A durable background retry or error queue.
- Automated clarification-message delivery.
- Production deployment and monitoring.

## 13. Future Enhancements

1. Validate live structured LLM extraction and compare it with the deterministic baseline.
2. Evaluate alternative prompts or models using the same independently labelled dataset.
3. Add clarification-question generation and delivery for missing qualification fields.
4. Integrate a real CRM and lead ownership assignment.
5. Implement background follow-up delivery with retry handling.
6. Connect calendar services for consultation booking and meeting-link generation.
7. Add durable failure tracking and operational monitoring.
8. Expand the evaluation dataset with independent positive and negative extraction examples.
9. Calibrate confidence and scoring against real, appropriately governed business outcomes.
10. Build a sales dashboard with human feedback and audit history.

## 14. Expected Outcome

The prototype demonstrates an end-to-end foundation for capturing, normalizing, qualifying, scoring, storing, and routing leads from multiple simulated sources.

It combines structured extraction integration, deterministic business rules, idempotency, human-review safeguards, follow-up controls, booking request management, and measurable synthetic evaluation.

It is a prototype foundation rather than a production-ready lead management platform.