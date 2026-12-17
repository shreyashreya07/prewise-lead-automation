# Prewise Digital – Agentic AI Lead Automation

An AI-assisted lead automation prototype developed for the **Prewise Digital AI Engineer Evaluation**.

The application captures leads from Instagram-style and website-style submissions, normalizes incoming data, extracts qualification information, calculates lead scores, checks confidence, and routes leads to the appropriate next action or human review.

It also demonstrates duplicate detection, idempotency, follow-up controls, consultation booking requests, activity tracking, and offline evaluation using synthetic lead data.

---

## 1. Project Overview

Businesses receive potential customer enquiries through multiple channels. Processing these enquiries manually can be time-consuming and inconsistent.

This project demonstrates a structured workflow that helps organize incoming leads and determine the next appropriate action.

### Project objectives

1. Capture leads from different submission channels.
2. Normalize incoming data into a common schema.
3. Extract qualification information using AI-assisted structured extraction.
4. Apply deterministic scoring and confidence checks.
5. Classify leads as Hot, Warm, or Cold.
6. Route leads based on qualification results and escalation conditions.
7. Detect duplicate leads and repeated webhook events.
8. Generate and queue personalized follow-up records.
9. Create consultation booking requests for eligible leads.
10. Maintain activity history and enforce opt-out controls.
11. Evaluate the workflow using labelled synthetic data.

---

## 2. Key Features

### 2.1 Lead Capture and Normalization

- Instagram-style and website-style webhook endpoints.
- Separate Pydantic request schemas.
- Common internal lead input schema.
- Email and phone normalization.
- Optional-field cleanup and whitespace handling.
- Email format and field-length validation.
- Support for additional provider-specific webhook fields.

### 2.2 AI-Assisted Information Extraction

- Structured extraction using a Pydantic output schema.
- OpenAI API integration using structured response parsing.
- Version-controlled extraction prompts.
- Configurable retry and timeout handling.
- Deterministic fallback when AI extraction is unavailable.
- Extraction metadata containing provider, model, prompt version, extraction method, and fallback status.

**Active extraction prompt:** `prompts/lead_extraction_v5.md`

The OpenAI integration is implemented, but live LLM performance has not been fully evaluated because API credits were unavailable during development.

### 2.3 Lead Scoring and Classification

The application uses a deterministic scoring rubric based on the availability of important qualification information.

| Qualification field | Points |
|---|---:|
| Requirement identified | 25 |
| Budget identified | 25 |
| Timeline identified | 20 |
| Decision-maker confirmed | 20 |
| Email or phone available | 10 |
| **Maximum score** | **100** |

Classification rules:

| Lead category | Score |
|---|---:|
| Hot | 70 or above |
| Warm | 40–69 |
| Cold | Below 40 |

The system also calculates a confidence value using the completeness of four qualification fields:

- Requirement
- Budget
- Timeline
- Decision-maker status

**Note:** Confidence is a completeness-based heuristic, not a statistically calibrated probability.

### 2.4 Lead Routing and Human Review

The routing component considers lead score, confidence, and escalation conditions.

| Condition | Intended action |
|---|---|
| Hot lead with sufficient confidence | Qualified lead route |
| Warm lead with sufficient confidence | Follow-up route |
| Cold lead with sufficient confidence | Nurture or park |
| Low-confidence lead | Human review |
| Detected human request or sensitive escalation | Human review |

The escalation checks currently use keyword-based rules. They are not a complete semantic or context-aware detection system.

The Human Review Queue is represented in application routing metadata. Actual employee notifications are not integrated.

### 2.5 Duplicate Detection and Idempotency

- Duplicate detection using normalized email and phone information.
- Webhook event tracking using source and event ID.
- Protection against repeated processing of completed webhook events.
- Follow-up idempotency using a unique lead and idempotency-key combination.
- Booking idempotency using a unique lead and idempotency-key combination.

### 2.6 Follow-up Management and Opt-out Controls

- Deterministic personalized follow-up message generation.
- Follow-up draft retrieval.
- Follow-up record queueing.
- Supported channel labels: email, SMS, and Instagram.
- Maximum follow-up count enforcement.
- Duplicate follow-up prevention.
- Opt-out enforcement during follow-up creation.

**Implementation boundary:** Follow-up records are queued internally. Actual message delivery through external email, SMS, or social messaging providers is not integrated.

### 2.7 Consultation Booking Requests

The application supports consultation booking requests for eligible Hot leads.

Implemented checks include:

- Hot-lead eligibility.
- Minimum confidence threshold.
- Opt-out validation.
- Future date and timezone validation.
- UTC normalization for stored booking times.
- Booking idempotency.
- Booking request retrieval.
- Activity logging.

The endpoint records a booking request. It does not create an external calendar event or automatically generate a Microsoft Teams or Google Meet link.

### 2.8 Activity History

The database maintains activity records for important workflow operations, including:

- Lead processing.
- Qualification and scoring.
- Routing decisions.
- Duplicate detection.
- Follow-up queueing.
- Booking requests.
- Status changes.

### 2.9 Input Validation

Webhook inputs use Pydantic validation for:

- Email format.
- Field lengths.
- Required message content.
- Invalid field types.
- Additional provider-specific fields.

A total HTTP request-body size limit has not yet been implemented.

---

## 3. Technology Stack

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

## 4. Project Structure

```text
prewise-lead-automation/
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
├── docs/
│   ├── mini_prd.md
│   ├── reflection.md
│   ├── scoring_rubric.md
│   └── workflow.md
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
├── tests/
│   ├── test_ai_lead_qualifier.py
│   ├── test_booking_manager.py
│   ├── test_confidence_checker.py
│   ├── test_followup_manager.py
│   ├── test_human_handover.py
│   ├── test_lead_qualifier.py
│   ├── test_lead_router.py
│   ├── test_lead_scorer.py
│   ├── test_status_transitions.py
│   ├── test_webhook_api.py
│   └── test_webhook_processor.py
│
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

Local environment files, databases, virtual environments, and generated caches are excluded from version control.

---

## 5. Setup and Installation

### Prerequisites

- Python 3.10 or later.
- Git.
- VS Code or another Python-compatible editor.

### Step 1: Clone the repository

```bash
git clone https://github.com/shreyashreya07/prewise-lead-automation.git
cd prewise-lead-automation
```

### Step 2: Create a virtual environment

```bash
python -m venv .venv
```

Activate it on Windows Command Prompt:

```cmd
.venv\Scripts\activate
```

For Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

### Step 3: Install dependencies

```bash
python -m pip install -r requirements.txt
```

### Step 4: Configure environment variables

Create a local `.env` file in the project root using `.env.example` as a reference.

Example:

```env
DATABASE_URL=sqlite:///./leads.db
OPENAI_API_KEY=your_openai_api_key_here
```

Keep real credentials private. Never commit `.env` files or API keys to GitHub.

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

Use Swagger UI to inspect the available endpoints and submit test payloads.

---

## 6. Application Workflow

The application follows this processing sequence:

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

The detailed workflow explanation is available in `docs/workflow.md`.

---

## 7. Evaluation

The project includes **30 labelled synthetic leads** stored in `data/synthetic_leads.json`.

### Dataset composition

| Category | Number of leads |
|---|---:|
| Hot | 5 |
| Warm | 5 |
| Cold | 5 |
| Ambiguous | 5 |
| Duplicate or repeated submissions | 3 |
| Adversarial or sensitive | 4 |
| Noisy | 3 |
| **Total** | **30** |

### 7.1 Classification Results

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

### 7.2 Additional Evaluation Results

| Evaluation area | Result |
|---|---|
| Extraction field agreement | 100% on the labelled synthetic dataset |
| Extraction exact match | 100% on the labelled synthetic dataset |
| Duplicate evaluation | 3/3 correct |
| Routing/action evaluation | 34/34 correct |
| Automated test suite | 83 tests passed |

### 7.3 Evaluation Reports

The generated reports are available in the `evaluation/` directory.

Important files:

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

### 7.4 Run the Evaluations

Run the commands from the project root with the virtual environment activated.

Classification and extraction evaluation:

```bash
python evaluation/run_evaluation.py
```

Routing evaluation:

```bash
python evaluation/routing_evaluation.py
```

**Evaluation notes:**

- The evaluation uses synthetic data and the local deterministic workflow.
- Extraction labels were prepared to match the current expected outputs. Therefore, the reported extraction agreement does not establish general-purpose extraction accuracy.
- The routing evaluation includes isolated policy tests in addition to the synthetic lead workflow. It is not a measurement of real-world routing accuracy.
- Live LLM performance has not been established through this offline evaluation.

---

## 8. Automated Testing

The project uses Pytest to test its main workflow components.

Test coverage includes:

- AI extraction schema validation and fallback behaviour.
- Lead qualification.
- Confidence calculation.
- Lead scoring.
- Lead routing and escalation.
- Webhook processing.
- Webhook input validation.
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

**Latest verified test result: 83 tests passed.**

---

## 9. Prompt Management and Versioning

The project maintains versioned extraction prompts:

| Version | File |
|---|---|
| V1 | `lead_extraction_v1.txt` |
| V2 | `lead_extraction_v2.txt` |
| V3 | `lead_extraction_v3.md` |
| V4 | `lead_extraction_v4.md` |
| V5 | `lead_extraction_v5.md` |

The application currently uses **Prompt V5**.

Prompt V5 focuses on:

- Evidence-based information extraction.
- Structured output.
- Avoiding fabrication of missing information.
- Treating customer messages as untrusted input.
- Ignoring instructions embedded in customer messages that attempt to override the extraction task.
- Avoiding disclosure of internal prompt instructions.
- Keeping information extraction separate from sales decisions and external actions.

Prompt versions and their design differences are documented in `prompts/prompt_comparison.md`.

The prompt comparison is qualitative. A live A/B benchmark between multiple prompts or models has not been completed because OpenAI API credits were unavailable during development.

---

## 10. Reliability and Safety Considerations

The prototype includes the following safeguards:

- Pydantic validation for incoming data.
- Structured extraction schema validation.
- Configurable AI request retries and timeouts.
- Deterministic fallback when AI extraction is unavailable.
- Duplicate webhook protection.
- Follow-up and booking idempotency.
- Follow-up limits.
- Opt-out enforcement.
- Validated lead status transitions.
- Human-review routing for low-confidence or detected escalation cases.
- Environment-based secret configuration.
- Activity history for important workflow decisions.

Customer-provided text is treated as input data rather than trusted system instructions.

These safeguards are implemented at prototype level and require additional production testing.

---

## 11. Current Limitations and Future Improvements

This project is a working prototype, not a fully deployed production lead-management platform.

### Current limitations

1. **Live AI evaluation:** OpenAI integration is implemented, but a complete live-provider evaluation has not been demonstrated because API credits were unavailable.
2. **External follow-up delivery:** Follow-up records are queued internally; actual email, SMS, or Instagram message delivery is not integrated.
3. **Meeting booking:** Automated Microsoft Teams or Google Meet booking is not integrated.
4. **Human notifications:** Human-review routing creates application metadata but does not notify a real employee.
5. **Background processing:** A production-grade worker and persistent error queue are not implemented.
6. **CRM integration:** No external CRM provider is connected.
7. **Escalation detection:** Sensitive escalation checks are keyword-based and may produce false positives or miss context-dependent cases.
8. **Request size protection:** Individual fields have validation limits, but a total HTTP request-body size limit is not implemented.
9. **Database scalability:** SQLite is used for the prototype. A production deployment should consider PostgreSQL and suitable concurrency controls.
10. **Evaluation generalization:** The synthetic dataset is small and does not establish performance on real customer enquiries.
11. **Operational monitoring:** Production-grade monitoring, authentication, authorization, and deployment hardening remain future work.

### Potential future improvements

- Integrate a live LLM provider and conduct repeatable prompt/model comparisons.
- Connect an external CRM system.
- Add real email and messaging delivery.
- Integrate calendar availability and meeting booking.
- Implement a durable background job queue.
- Add employee notifications for human-review cases.
- Expand the dataset with independently labelled examples.
- Add request-body limits, authentication, authorization, and production monitoring.
- Evaluate extraction, classification, and routing on a larger independent test set.

---

## 12. Project Documentation

| Document | Description |
|---|---|
| `docs/mini_prd.md` | Product requirements and intended workflow |
| `docs/workflow.md` | Workflow explanation |
| `docs/scoring_rubric.md` | Lead scoring rules |
| `docs/reflection.md` | Project reflection and learning |
| `prompts/prompt_comparison.md` | Prompt version comparison |
| `evaluation/README.md` | Evaluation methodology and report details |

---

## 13. Project Objective

The objective of this project is to demonstrate how an AI-assisted workflow can organize incoming leads, extract useful qualification information, apply consistent scoring rules, identify cases requiring human review, and maintain reliable processing records.

The implementation combines AI-assisted extraction with deterministic business rules so that qualification, scoring, and routing decisions remain structured, explainable, and testable.

---

## Project Information

| Field | Details |
|---|---|
| Project | Prewise Digital – Agentic AI Lead Automation |
| Role | AI Engineer Evaluation Project |
| Primary language | Python |
| Framework | FastAPI |
| Data validation | Pydantic |
| Database | SQLite |
| ORM | SQLAlchemy |
| AI integration | OpenAI API |
| Testing | Pytest |
| Repository | [GitHub – Prewise Lead Automation](https://github.com/shreyashreya07/prewise-lead-automation) |