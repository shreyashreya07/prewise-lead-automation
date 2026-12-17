# Prewise Digital – Lead Automation Workflow

## 1. Architecture Overview

The system follows an end-to-end lead automation workflow:

**Capture → Normalize → Deduplicate → Qualify → Score → Route → Store → Track**

It supports two incoming lead sources:

- Instagram-style webhook submissions.
- Website-style webhook submissions.

Both sources are converted into a common lead representation before qualification.

The prototype also provides separate APIs for follow-up drafting and queueing, opt-out management, lead status updates, and consultation booking requests.

## 2. Workflow Diagram

```mermaid
flowchart TD
    A[Incoming Lead] --> B{Lead Source}

    B --> C[Instagram Webhook]
    B --> D[Website Webhook]

    C --> E[Payload Normalization]
    D --> E

    E --> F[Webhook Event Idempotency]

    F -->|Repeated Event| G[Return Cached Response]
    F -->|New Event| H[Duplicate Lead Detection]

    H -->|Existing Lead| I[Return Existing Lead]
    H -->|New Lead| J[AI-Assisted Qualification]

    J --> K{Structured Extraction Successful?}

    K -->|Yes| L[Pydantic Validated Output]
    K -->|No| M[Deterministic Fallback]

    L --> N[Confidence Calculation]
    M --> N

    N --> O[Lead Scoring]
    O --> P[Lead Router]

    P --> Q{Priority-Based Decision}

    Q -->|Sensitive or Human Request| R[Human Review]
    Q -->|Confidence Below 0.70| R
    Q -->|Hot| S[Qualified]
    Q -->|Warm| T[Follow-up]
    Q -->|Cold| U[Nurture]

    R --> V[(SQLite Database)]
    S --> V
    T --> V
    U --> V

    V --> W[Activity Logging]
    V --> X[Lead Status and History]

    T --> Y[Generate Follow-up Draft]
    Y --> Z[Queue Follow-up Request]

    S --> AA[Booking Eligibility Check]
    AA --> AB[Create Booking Request]
    AB --> V
```

The booking and follow-up operations are separate API operations. Routing recommends the next action; it does not automatically execute external communication or calendar operations.

## 3. Component Responsibilities

| Component | Responsibility |
|---|---|
| Instagram API | Receives Instagram-style lead payloads |
| Website API | Receives website-style lead payloads |
| Normalizer | Converts incoming data into a common schema |
| Webhook Processor | Coordinates event idempotency and lead processing |
| Duplicate Checker | Checks existing normalized contact information |
| AI Lead Qualifier | Attempts structured extraction using the configured model |
| Deterministic Qualifier | Provides the rule-based extraction fallback |
| Pydantic Schema | Validates structured extraction fields |
| Confidence Checker | Measures qualification completeness |
| Lead Scorer | Calculates Hot, Warm, or Cold scores |
| Lead Router | Determines the recommended next action |
| Status Manager | Validates and updates lead status transitions |
| Follow-up Generator | Creates personalized deterministic follow-up drafts |
| Follow-up Manager | Queues follow-up attempts with idempotency and limits |
| Opt-out Manager | Blocks new follow-up requests for opted-out leads |
| Booking Manager | Validates and records consultation booking requests |
| SQLite Database | Stores leads, webhook events, follow-up attempts, booking requests, and activity records |
| Activity Logger | Records important workflow actions |

## 4. Lead Capture and Normalization

The workflow begins when an incoming lead reaches one of the supported webhook endpoints.

**Instagram-style source:**

`POST /webhook/instagram`

**Website-style source:**

`POST /webhook/website`

The normalizer converts source-specific fields into a common lead structure.

The common information can include:

- Source
- Name
- Email
- Phone
- Company
- Message

This allows the same qualification and scoring pipeline to process leads from either source.

## 5. Idempotency and Duplicate Detection

Before a new lead is processed, the webhook processor checks whether the incoming event has already been handled.

- Repeated webhook events return the stored response.
- New events proceed to contact-based duplicate detection.
- Matching normalized email or phone information can identify an existing lead.
- Existing leads are returned instead of creating another record.

This helps prevent repeated submissions from creating duplicate lead records.

The current implementation uses contact-based matching and does not include advanced fuzzy matching.

## 6. Qualification and Extraction

The qualification stage attempts to extract:

- Business requirement.
- Budget.
- Timeline.
- Decision-maker information.
- Location, when available.

### Structured AI extraction

The AI extraction component attempts structured output using the configured model and the `AILeadExtraction` Pydantic schema.

The schema validates the expected fields and rejects unexpected additional fields.

The extraction integration includes limited retry handling for supported transient failures.

### Deterministic fallback

If AI extraction is unavailable or fails, the deterministic Python qualifier provides a fallback.

This allows the offline workflow and automated tests to run without depending on a live LLM request.

The active extraction prompt is `prompts/lead_extraction_v5.md`.

**Evaluation note:** The latest offline evaluation uses the deterministic qualification pipeline. Live provider extraction has not been validated in the latest evaluation because API credits were unavailable.

## 7. Lead Scoring

The scoring component calculates a score independently of routing.

| Qualification factor | Points |
|---|---:|
| Requirement identified | 25 |
| Explicit budget provided | 25 |
| Timeline provided | 20 |
| Decision-maker confirmed | 20 |
| Email or phone provided | 10 |
| **Maximum** | **100** |

### Lead categories

| Score | Category |
|---|---|
| 70–100 | Hot |
| 40–69 | Warm |
| 0–39 | Cold |

The scoring component also records a reason explaining the factors contributing to the score.

## 8. Confidence Calculation

The confidence checker measures completeness across four qualification fields:

1. Requirement
2. Budget
3. Timeline
4. Decision-maker information

Formula:

```text
Confidence = Number of populated qualification fields / 4
```

The configured threshold is `0.70`.

This is a completeness heuristic, not a calibrated probability of extraction correctness or lead conversion.

## 9. Routing Policy

The router applies priority-based decision rules.

| Priority | Condition | Routing decision |
|---|---|---|
| 1 | Request for human assistance | Human Review |
| 1 | Complaint or legal concern | Human Review |
| 1 | Fraud or abuse indicator | Human Review |
| 2 | Confidence below 0.70 | Human Review |
| 3 | Hot with sufficient confidence | Qualified |
| 3 | Warm with sufficient confidence | Follow-up |
| 3 | Cold with sufficient confidence | Nurture |

Sensitive escalation and low-confidence review take priority over ordinary score-based decisions.

The router returns:

- Recommended status.
- Recommended action.
- Decision reason.
- Handover information when applicable.
- Whether automated follow-up is allowed.

The current escalation checks use keywords and can produce false positives or miss context-dependent cases. The Human Review Queue is routing metadata; it does not notify an employee.

## 10. Database and Activity History

The application uses SQLite and SQLAlchemy to maintain lead and workflow records.

The database models include:

- `Lead`: lead details, extracted information, score, confidence, status, ownership, and follow-up controls.
- `ActivityLog`: records important workflow actions.
- `WebhookEvent`: stores webhook event processing information and cached responses.
- `FollowUpAttempt`: stores queued follow-up requests and idempotency information.
- `BookingRequest`: stores consultation booking requests, preferred date and time, duration, status, and optional meeting-link field.

Activity records help maintain a traceable history of important operations.

## 11. Lead Status Management

Lead status changes are handled through the status manager.

The API validates requested transitions against the configured allowed transition rules before updating the database.

Endpoint:

`PATCH /leads/{lead_id}/status`

Invalid transitions are rejected rather than silently accepted.

## 12. Follow-up and Opt-out Workflow

### Generate a follow-up draft

`GET /leads/{lead_id}/followups/draft`

The follow-up generator creates a personalized message using deterministic templates and available lead information, such as the lead's name, requirement, and timeline.

The response is marked:

- `DRAFT`
- `NOT_SENT`

### Queue a follow-up

`POST /leads/{lead_id}/followups`

The follow-up manager:

- Validates the lead and request.
- Requires a non-empty message.
- Requires an idempotency key.
- Prevents duplicate follow-up attempts.
- Enforces the configured maximum of two follow-ups.
- Blocks new follow-up requests for opted-out leads.
- Records activity history.

### Opt out

`POST /leads/{lead_id}/opt-out`

An opted-out lead cannot receive a newly queued follow-up through this API.

**Important:** Follow-up requests are stored with `QUEUED` status. No real email or messaging delivery worker is connected. A future delivery worker must also recheck opt-out status immediately before sending.

## 13. Consultation Booking Request Workflow

The booking API provides a separate workflow for eligible Hot leads.

**Create a booking request:**

`POST /leads/{lead_id}/bookings`

**Retrieve booking requests:**

`GET /leads/{lead_id}/bookings`

The booking manager:

1. Checks that the lead exists.
2. Rejects opted-out leads.
3. Requires the lead to have Hot status.
4. Checks that confidence is at least 0.70.
5. Requires a timezone-aware future date and time.
6. Normalizes the requested time to UTC for storage.
7. Checks the booking idempotency key.
8. Creates the booking request and activity record.

The booking request has a `REQUESTED` status. The API response indicates that calendar confirmation is pending and the meeting link is not yet available.

**Implementation boundary:** This feature records a consultation request. It does not check external calendar availability, create a calendar event, confirm a meeting, or generate a Teams or Google Meet link.

## 14. Reliability and Guardrails

The prototype includes:

- Pydantic validation for structured extraction.
- Limited AI extraction retry handling.
- Deterministic fallback behaviour.
- Prompt instructions to treat lead messages as untrusted input.
- Webhook event idempotency.
- Contact-based duplicate detection.
- Activity logging.
- Explicit status transition validation.
- Follow-up idempotency.
- Maximum follow-up limits.
- Opt-out enforcement.
- Booking eligibility validation.
- Booking idempotency.
- Timezone-aware booking input and UTC normalization.
- Human-review routing for sensitive and uncertain cases.

The current implementation does not provide a durable error queue or production-grade background delivery retries.

SQLite is used for prototype persistence. Stronger concurrency guarantees and production scaling require additional validation.

## 15. Current Implementation Boundaries

The current workflow determines the next action and supports internal request records, but does not execute every external business operation.

Specifically:

- Human handover returns metadata; it does not notify an employee.
- Hot lead routing recommends a consultation booking action; the separate booking API records a request but does not confirm a meeting.
- Warm follow-up drafts can be generated and follow-up requests queued; they are not sent through a real email or messaging provider.
- Cold routing returns a nurture action; a complete automated nurture campaign is not connected.
- Instagram-style and website-style endpoints are prototypes, not live platform integrations.
- Live structured LLM extraction has not been validated in the latest evaluation.
- There is no durable background worker or persistent error queue.

## 16. Evaluation

The current prototype has been evaluated using 30 synthetic lead records and four independent router policy tests.

| Evaluation | Result |
|---|---:|
| Classification accuracy | 93.33% (28/30) |
| Extraction field-value agreement | 100% (150/150) |
| Dataset routing accuracy | 100% (30/30) |
| Independent routing policy accuracy | 100% (4/4) |
| Automated test suite | 83 passed |

The extraction comparison uses manually labelled expected values and has the limitations described in `evaluation/README.md`.

All evaluation results are based on synthetic data and controlled tests.

## 17. Design Principles

- Modular components with separate responsibilities.
- Consistent lead data across multiple sources.
- Explainable scoring decisions.
- Structured data validation.
- Deterministic fallback behaviour.
- Human review for uncertain or sensitive cases.
- Database-backed lead history.
- Idempotent processing.
- Explicit opt-out enforcement.
- Traceable booking and follow-up request records.
- Evaluation using repeatable synthetic test cases.

## 18. Future Improvements

- Independently labelled extraction benchmark.
- Live LLM prompt and model comparison.
- Real CRM integration.
- Actual employee handover notifications.
- Automated email and messaging delivery.
- Teams or Google Meet appointment booking.
- Calendar availability checks.
- Clarification-question delivery.
- Durable error queues and background workers.
- Production database and concurrency improvements.
- Expanded evaluation with diverse real-world-style examples.