# Prewise Digital – Agentic AI Lead Automation

An AI-assisted lead automation prototype that captures, normalizes, qualifies, scores, and routes leads from Instagram-style and website-style submissions.

The project demonstrates a structured lead-processing workflow with schema-validated extraction, deterministic scoring, confidence checks, human-review routing, duplicate protection, follow-up controls, consultation booking requests, audit history, and offline evaluation.

---

## 1. Project Overview

Businesses receive potential customer enquiries through different channels, such as Instagram and website forms. Processing these enquiries manually can be time-consuming and inconsistent.

This project provides a common workflow to:

1. Capture leads from Instagram-style and website-style webhooks.
2. Normalize incoming payloads into a common lead schema.
3. Extract qualification information using an AI-assisted extraction component with a deterministic fallback.
4. Calculate a lead score and confidence value.
5. Classify leads as Hot, Warm, or Cold.
6. Route leads to the appropriate next action or human review.
7. Detect duplicate submissions and repeated webhook events.
8. Generate personalized follow-up drafts and queue follow-up records.
9. Create consultation booking requests for eligible Hot leads.
10. Maintain activity history and enforce opt-out rules.
11. Evaluate the workflow using labelled synthetic lead data.

## 2. Assumptions and Design Decisions

- Instagram and website submissions are represented using sample webhook payloads.
- Customer messages are treated as untrusted input.
- Lead scores are calculated using deterministic business rules.
- Confidence is based on the completeness of qualification fields.
- Low-confidence or sensitive cases are routed for human review.
- Synthetic labelled data is used for offline evaluation.
- External email delivery and calendar booking are outside the current prototype scope.

## 3. Key Features

### Lead Capture and Normalization

- Instagram-style and website-style webhook endpoints.
- Separate Pydantic request schemas.
- Common internal `LeadInput` schema.
- Normalization of email addresses and phone numbers.
- Optional-field cleanup and whitespace handling.
- Validation of email format and field lengths.
- Support for additional provider-specific webhook fields.

### AI-Assisted Information Extraction

- Structured extraction using a Pydantic output schema.
- OpenAI integration using structured response parsing.
- Prompt version tracking.
- Retry and timeout configuration.
- Deterministic fallback when the AI provider is unavailable.
- Extraction metadata records the provider, model, prompt version, extraction method, and fallback status.

The active extraction prompt is `prompts/lead_extraction_v5.md`.

Live LLM extraction performance has not been fully evaluated because available API credits were unavailable.

### Lead Scoring

The current deterministic scoring rubric assigns points based on the availability of qualification information.

| Qualification field | Points |
|---|---:|
| Requirement identified | 25 |
| Budget identified | 25 |
| Timeline identified | 20 |
| Decision-maker confirmed | 20 |
| Email or phone available | 10 |
| **Maximum** | **100** |

Classification:

- **Hot:** 70 points or above
- **Warm:** 40–69 points
- **Cold:** Below 40 points

The system also calculates a confidence value based on the completeness of four qualification fields: requirement, budget, timeline, and decision-maker status.

This confidence value is a completeness heuristic, not a statistically calibrated probability.

### Lead Routing and Human Review

The routing component considers the lead score, confidence value, and escalation conditions.

| Condition | Intended action |
|---|---|
| Hot lead with sufficient confidence | Qualified lead route |
| Warm lead with sufficient confidence | Follow-up route |
| Cold lead with sufficient confidence | Nurture or park |
| Low-confidence lead | Human review |
| Human request or detected sensitive complaint/legal/abuse keyword | Human review |

Sensitive escalation detection currently uses keyword-based rules. It is not a complete semantic or context-aware detection system.

Human Review Queue is represented in the application's routing metadata. The current prototype does not send a real notification to an employee.

### Duplicate and Idempotency Protection

- Duplicate detection using normalized email and phone information.
- Webhook event tracking using source and event ID.
- Protection against processing the same completed event repeatedly.
- Follow-up idempotency using a unique lead and idempotency-key combination.
- Booking idempotency using a unique lead and idempotency-key combination.

### Follow-up and Opt-out Controls

- Deterministic personalized follow-up message generation.
- Follow-up draft retrieval.
- Follow-up records can be queued.
- Supported channel labels: email, SMS, and Instagram.
- Maximum follow-up count enforcement.
- Duplicate follow-up creation prevention.
- Opted-out leads are blocked from follow-up creation.
- Human-review leads are prevented from automated follow-up routing.

The current prototype queues follow-up records but does not deliver messages through an external email, SMS, or social messaging provider.

### Consultation Booking Requests

The application includes a consultation booking request workflow for eligible Hot leads.

Features include:

- Hot-lead eligibility validation.
- Confidence threshold validation.
- Opt-out checks.
- Future date and timezone validation.
- UTC normalization for stored booking times.
- Booking idempotency.
- Booking request retrieval.
- Activity logging.

The booking endpoint records a consultation request. It does not create an external calendar event or automatically generate a Teams or Google Meet link.

Microsoft Teams meeting creation is not connected. The personal Microsoft account used for testing does not support the required delegated online-meeting creation API workflow.

Calendar confirmation and meeting-link generation remain pending.

### Activity History

The database maintains activity records for lead-processing actions, including qualification, scoring, routing, duplicate detection, follow-up queueing, booking requests, and status changes.

### Input Validation

Webhook inputs use Pydantic validation, including:

- Email format validation.
- Maximum lengths for fields such as name, email, phone, company, message, and event ID.
- Required message validation.
- Rejection of invalid field types.
- Support for additional provider-specific fields.

A total HTTP request-body size limit has not yet been implemented.

---

## 4. Technology Stack

| Area | Technology |
|---|---|
| Programming language | Python |
| Backend framework | FastAPI |
| Data validation | Pydantic |
| Database | SQLite |
| ORM | SQLAlchemy |
| AI integration | OpenAI API |
| Testing | Pytest |
| API documentation | FastAPI Swagger UI |
| Configuration | Python dotenv |
| Development environment | VS Code |

---

## 5. Project Structure

```text
prewise_lead_automation/
│
├── app/
│   ├── api/
│   │   ├── instagram.py
│   │   ├── website.py
│   │   ├── leads.py
│   │   ├── followups.py
│   │   ├── opt_out.py
│   │   └── bookings.py
│   │
│   ├── agents/
│   │   ├── lead_qualifier.py
│   │   ├── lead_scorer.py
│   │   ├── confidence_checker.py
│   │   ├── lead_router.py
│   │   └── ai_lead_qualifier.py
│   │
│   ├── schemas/
│   │   ├── lead_schema.py
│   │   └── ai_lead_schema.py
│   │
│   ├── services/
│   │   ├── normalizer.py
│   │   ├── webhook_processor.py
│   │   ├── status_manager.py
│   │   ├── followup_manager.py
│   │   ├── followup_generator.py
│   │   ├── opt_out_manager.py
│   │   └── booking_manager.py
│   │
│   ├── database/
│   │   ├── connection.py
│   │   └── models.py
│   │
│   ├── config.py
│   └── main.py
│
├── data/
│   └── synthetic_leads.json
│
├── evaluation/
│   ├── run_evaluation.py
│   ├── routing_evaluation.py
│   ├── evaluation_results.csv
│   ├── confusion_matrix.csv
│   ├── evaluation_report.json
│   ├── evaluation_report.txt
│   ├── category_summary.csv
│   ├── error_analysis.csv
│   ├── routing_evaluation_results.csv
│   ├── routing_evaluation_report.json
│   ├── routing_evaluation_report.txt
│   ├── routing_error_analysis.csv
│   ├── routing_category_summary.csv
│   ├── extraction_accuracy.csv
│   ├── extraction_error_analysis.csv
│   └── README.md
│
├── prompts/
│   ├── lead_extraction_v1.txt
│   ├── lead_extraction_v2.txt
│   ├── lead_extraction_v3.md
│   ├── lead_extraction_v4.md
│   ├── lead_extraction_v5.md
│   └── prompt_comparison.md
│
├── docs/
│   ├── mini_prd.md
│   ├── reflection.md
│   ├── scoring_rubric.md
│   └── workflow.md
│
├── tests/
│   ├── test_ai_lead_qualifier.py
│   ├── test_confidence_checker.py
│   ├── test_followup_manager.py
│   ├── test_human_handover.py
│   ├── test_lead_qualifier.py
│   ├── test_lead_router.py
│   ├── test_lead_scorer.py
│   ├── test_status_transitions.py
│   ├── test_webhook_api.py
│   ├── test_webhook_processor.py
│   └── test_booking_manager.py
│
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

The project structure lists the main tracked source and documentation files. Local environment files, databases, virtual environments, and generated caches are excluded from version control.

---

## 6. Setup and Installation

### Prerequisites

- Python 3.10 or later.
- Git.
- VS Code or another Python-compatible editor.

### Step 1: Clone the repository

```bash
git clone https://github.com/shreyashreya07/prewise-lead-automation.git
cd prewise-lead-automation
```

Replace the placeholder with the actual repository URL after publishing the project.

### Step 2: Create a virtual environment

Windows:

```bash
python -m venv .venv
.venv\Scripts\activate
```

### Step 3: Install dependencies

```bash
python -m pip install -r requirements.txt
```

### Step 4: Configure environment variables

Create a local `.env` file using `.env.example` as a reference.

```env
DATABASE_URL=sqlite:///./leads.db
OPENAI_API_KEY=your_openai_api_key_here
```

Keep real credentials private. Never commit `.env` or API keys to GitHub.

### Step 5: Start the application

```bash
python -m uvicorn app.main:app --reload
```

### Step 6: Open the API documentation

Swagger UI:

```text
http://127.0.0.1:8000/docs
```

Health check:

```text
http://127.0.0.1:8000/health
```

Use Swagger UI to inspect the registered endpoints and submit test payloads.

---

## 7. Workflow

The application follows this general processing sequence:

```text
Instagram-style Webhook       Website-style Webhook
           │                            │
           └────────────┬───────────────┘
                        │
                 Input Validation
                        │
                 Data Normalization
                        │
                 Duplicate Checking
                        │
              Structured Information
                    Extraction
                        │
                Confidence Checking
                        │
                  Lead Scoring
                        │
                  Lead Routing
                        │
       ┌────────────────┼─────────────────┐
       │                │                 │
      Hot              Warm              Cold
       │                │                 │
   Qualified         Follow-up          Nurture
       │                │                 │
 Consultation       Draft and Queue    Nurture/Park
   Request          Follow-up Record     Decision
       │                │                 │
       └────────────────┴─────────────────┘
                        │
              Database and Activity
                     History

       Low confidence or escalation condition
                        │
                   Human Review
```

The workflow and supporting explanation are available in `docs/workflow.md`.

---

## 8. Evaluation

The project includes 30 labelled synthetic leads in `data/synthetic_leads.json`.

The dataset includes:

- 5 Hot leads.
- 5 Warm leads.
- 5 Cold leads.
- 5 Ambiguous leads.
- 3 Duplicate or repeated submissions.
- 4 Adversarial or sensitive leads.
- 3 Noisy leads.

### Classification Evaluation

The offline deterministic evaluation produced the following results:

| Metric | Result |
|---|---:|
| Synthetic leads evaluated | 30 |
| Classification accuracy | 93.33% |
| Hot precision | 90.91% |
| Hot recall | 100% |
| Hot F1-score | 95.24% |
| Macro F1-score | 92.80% |
| Weighted F1-score | 93.07% |

### Additional Evaluation

| Evaluation area | Result |
|---|---|
| Extraction field agreement | 100% on the labelled synthetic dataset |
| Extraction exact match | 100% on the labelled synthetic dataset |
| Duplicate evaluation | 3/3 correct |
| Routing/action evaluation | 34/34 correct |
| Automated test suite | 83 tests passed |

### Evaluation Reports

Generated reports are available in the `evaluation/` directory:

- `evaluation_report.json`
- `evaluation_report.txt`
- `confusion_matrix.csv`
- `category_summary.csv`
- `error_analysis.csv`
- `routing_evaluation_report.json`
- `routing_evaluation_report.txt`
- `routing_error_analysis.csv`
- `extraction_accuracy.csv`
- `extraction_error_analysis.csv`

### Run the evaluations

From the project root, with the virtual environment activated:

```bash
python evaluation/run_evaluation.py
```

```bash
python evaluation/routing_evaluation.py
```

The evaluation uses synthetic data and the local deterministic workflow. The extraction labels were tailored to the current expected outputs, so the reported extraction agreement should not be interpreted as proof of general-purpose extraction accuracy.

The routing evaluation includes isolated policy tests in addition to the synthetic lead workflow. It is not a measurement of real-world routing accuracy.

---

## 9. Automated Testing

The project uses Pytest to test its main workflow components.

Test coverage includes:

- AI extraction schema and fallback behaviour.
- Lead qualification.
- Confidence calculation.
- Lead scoring.
- Lead routing and escalation.
- Webhook processing.
- Input validation for webhook endpoints.
- Duplicate handling and idempotency.
- Valid and invalid status transitions.
- Follow-up draft and queue controls.
- Opt-out enforcement.
- Human handover rules.
- Consultation booking validation.
- Booking idempotency and timezone handling.

Run the complete test suite:

```bash
python -m pytest -v
```

Latest verified result:

**83 tests passed.**

---

## 10. Prompt Management and Versioning

The project maintains versioned extraction prompts:

- `lead_extraction_v1.txt`
- `lead_extraction_v2.txt`
- `lead_extraction_v3.md`
- `lead_extraction_v4.md`
- `lead_extraction_v5.md`

The application currently loads **Prompt V5**.

Prompt V5 focuses on:

- Evidence-based extraction.
- Structured output.
- No fabrication of missing information.
- Treating customer messages as untrusted input.
- Ignoring instructions embedded in customer messages that attempt to override the extraction task.
- Avoiding disclosure of internal prompt instructions.
- Keeping extraction separate from sales decisions and external actions.

Prompt versions and their design differences are documented in `prompts/prompt_comparison.md`.

The prompt comparison is qualitative. A live A/B benchmark between multiple prompts or models has not been completed because the current OpenAI API account does not have available credits.

---

## 11. Reliability and Safety Considerations

The prototype includes:

- Pydantic validation for incoming data.
- Structured extraction schema validation.
- Configured retries and timeouts for AI requests.
- Deterministic fallback when AI extraction is unavailable.
- Duplicate webhook protection.
- Follow-up and booking idempotency.
- Follow-up limits.
- Opt-out enforcement.
- Validated lead status transitions.
- Human-review routing for low-confidence or detected escalation cases.
- Environment-based secret configuration.
- Activity history for important workflow decisions.

The system does not treat customer-provided text as trusted system instructions.

These safeguards are implemented at prototype level and require further production testing.

---

## 12. Current Limitations and Future Improvements

This project is a working prototype, not a fully deployed production lead-management platform.

Current limitations:

1. **Live AI evaluation:** The OpenAI integration is implemented, but a complete live-provider evaluation has not been demonstrated because the API account has no available credits.
2. **External follow-up delivery:** Follow-up records are queued internally; actual email, SMS, or Instagram message delivery is not integrated.
3. **Meeting booking:** Automated Microsoft Teams or Google Meet booking is not integrated.
4. **Human notifications:** Human-review routing creates application metadata but does not notify a real employee.
5. **Durable background processing:** A production-grade worker and persistent error queue are not implemented.
6. **CRM integration:** No external CRM provider is connected.
7. **Escalation detection:** Sensitive escalation checks are keyword-based and may produce false positives or miss context-dependent cases.
8. **Request size protection:** Individual fields have validation limits, but a total HTTP request-body size limit is not implemented.
9. **Database scalability:** SQLite is used for the prototype; a production deployment should consider PostgreSQL and appropriate concurrency controls.
10. **Evaluation generalization:** The synthetic dataset is small and does not establish performance on real customer enquiries.
11. **Operational monitoring:** Production-grade monitoring, authentication, authorization, and deployment hardening remain future work.

Potential future improvements:

- Integrate a live LLM provider and conduct repeatable prompt/model comparisons.
- Connect a CRM system.
- Add real email and messaging delivery.
- Integrate calendar availability and meeting booking.
- Implement a durable background job queue.
- Add employee notifications for human-review cases.
- Expand the dataset with independently labelled examples.
- Add request-body limits, authentication, authorization, and production monitoring.
- Evaluate extraction, classification, and routing on a larger independent test set.

---

## 13. Project Documentation

Additional project documentation:

| Document | Description |
|---|---|
| `docs/mini_prd.md` | Product requirements and intended workflow |
| `docs/workflow.md` | Workflow explanation |
| `docs/scoring_rubric.md` | Lead scoring rules |
| `docs/reflection.md` | Project reflection and learning |
| `prompts/prompt_comparison.md` | Prompt version comparison |
| `evaluation/README.md` | Evaluation methodology and report details |

---

## 14. Project Objective

The objective of this project is to demonstrate how an AI-assisted workflow can organize incoming leads, extract useful qualification information, apply consistent scoring rules, identify cases requiring human review, and maintain reliable processing records.

The implementation combines AI-assisted extraction with deterministic business rules so that qualification, scoring, and routing decisions remain structured and testable.

**Project:** Prewise Digital – Agentic AI Lead Automation
**Role:** AI Engineer Evaluation Project
**Primary technologies:** Python, FastAPI, Pydantic, SQLAlchemy, SQLite, OpenAI API, Pytest

## 15. Live Deployment

**Application URL:** https://prewise-lead-automation-5d9x.onrender.com
**API Documentation (Swagger UI):** https://prewise-lead-automation-5d9x.onrender.com/docs

## 16. Demo Video

[Watch Project Demo] https://drive.google.com/file/d/15pOo1NPA1NQrWTBuHsC3Sv71OcOwlOEi/view?usp=sharing
