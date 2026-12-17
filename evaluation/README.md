# Prewise Digital – Lead Automation Evaluation Report

## 1. Overview

This report evaluates the Prewise Digital Agentic AI Lead Automation prototype.

The workflow captures leads from Instagram-style and website-style webhook payloads, normalizes incoming data, extracts qualification details, calculates lead scores and confidence, and determines the next workflow action.

The implementation includes:

- Structured AI-assisted extraction using Pydantic validation.
- Versioned extraction prompts (V1.0–V5.0).
- Deterministic regex fallback.
- Lead scoring and confidence calculation.
- Automated routing and human handover decisions.
- Duplicate detection and webhook idempotency.
- Follow-up message drafting and queue management.
- Follow-up limits and opt-out enforcement.
- Consultation booking request management.
- Timezone validation and UTC normalization.
- Activity history and status transition validation.

The latest offline classification and extraction evaluation uses the deterministic qualification pipeline.

All reported evaluation results are based on synthetic data and controlled automated tests.

## 2. Evaluation Dataset

The evaluation dataset contains 30 synthetic lead records.

| Category | Number of Leads |
|---|---:|
| Hot | 5 |
| Warm | 5 |
| Cold | 5 |
| Ambiguous | 5 |
| Duplicate | 3 |
| Adversarial | 1 |
| Sensitive | 3 |
| Noisy | 3 |
| **Total** | **30** |

Each record includes an expected Hot, Warm, or Cold classification and manually labelled expected extraction fields.

Special categories are mapped to the three expected score classes.

The dataset is designed for repeatable prototype evaluation. It is not a representative sample of real customer enquiries.

## 3. Lead Classification Results

The latest deterministic classification evaluation achieved **93.33% accuracy**.

- Total test cases: 30
- Correct predictions: 28
- Incorrect predictions: 2
- Classification accuracy: 93.33%

### Classification report

| Class | Precision | Recall | F1-score | Support |
|---|---:|---:|---:|---:|
| Hot | 0.91 | 1.00 | 0.95 | 10 |
| Warm | 1.00 | 0.78 | 0.88 | 9 |
| Cold | 0.92 | 1.00 | 0.96 | 11 |
| **Macro average** | **0.94** | **0.93** | **0.93** | **30** |
| **Weighted average** | **0.94** | **0.93** | **0.93** | **30** |

### Confusion matrix

| Actual / Predicted | Hot | Warm | Cold |
|---|---:|---:|---:|
| Hot | 10 | 0 | 0 |
| Warm | 1 | 7 | 1 |
| Cold | 0 | 0 | 11 |

Two Warm examples were incorrectly classified.

These results represent performance on the current synthetic dataset, not guaranteed generalization to real customer leads.

## 4. Extraction Evaluation

The evaluation compares the deterministic extractor's output against manually labelled expected extraction values.

| Field | Correct | Total | Accuracy |
|---|---:|---:|---:|
| Requirement | 30 | 30 | 100% |
| Budget | 30 | 30 | 100% |
| Timeline | 30 | 30 | 100% |
| Decision-maker | 30 | 30 | 100% |
| Location | 30 | 30 | 100% |
| **Overall** | **150** | **150** | **100%** |

Additional results:

- Exact-match agreement: 100%.
- Field-value agreement: 100%.
- Extraction mismatches: 0.

### Interpretation and limitations

Expected extraction labels were manually created after reviewing the deterministic extractor's behaviour. This is not an independent benchmark of general extraction capability.

All 30 expected location values are null. Therefore, the location result does not demonstrate positive location extraction capability.

A stronger evaluation requires independently labelled examples, including positive location examples and varied natural-language expressions.

## 5. Routing Evaluation

The routing evaluation contains 34 test cases.

| Test group | Total | Correct routes | Correct actions | Accuracy |
|---|---:|---:|---:|---:|
| Dataset integration | 30 | 30 | 30 | 100% |
| Independent policy | 4 | 4 | 4 | 100% |
| **Total** | **34** | **34** | **34** | **100%** |

### Independent router policy tests

| Scenario | Expected route | Result |
|---|---|---|
| High-confidence Hot | Qualified | Passed |
| High-confidence Warm | Follow-up | Passed |
| High-confidence Cold | Nurture | Passed |
| Sensitive Hot lead | Human Review | Passed |

These results measure agreement with the designed routing policy. They do not demonstrate actual employee notification, appointment booking, or message delivery.

Confidence is based on qualification field completeness, not calibrated probability.

The current scoring and confidence design also makes naturally generated high-confidence Cold leads difficult to produce. The independent policy test isolates this routing condition.

## 6. Duplicate Detection Evaluation

Duplicate detection was evaluated using synthetic duplicate records and separate API scenarios.

Tested scenarios included:

1. First Instagram submission creates a lead.
2. Repeated Instagram submission returns the existing result.
3. Website submission with matching contact details returns the existing lead.
4. Repeated webhook events are handled using event idempotency.
5. Repeated follow-up requests with the same idempotency key do not create another follow-up attempt.
6. Repeated consultation booking requests with the same idempotency key do not create another booking.

The tested duplicate detection and idempotency scenarios passed.

The current matching uses normalized contact information, including email and phone. Advanced fuzzy matching has not been evaluated.

## 7. Follow-up and Consultation Booking Evaluation

### Follow-up workflow

The implementation supports:

- Personalized deterministic follow-up message drafting.
- Draft retrieval through the follow-up draft endpoint.
- Follow-up queue creation.
- Email, SMS and Instagram channel labels.
- Follow-up idempotency.
- Maximum follow-up count enforcement.
- Opt-out enforcement.
- Activity logging.

Follow-up messages are drafted and queued internally. Actual delivery through email, SMS or Instagram is not connected.

### Consultation booking workflow

The implementation supports:

- Booking requests for eligible Hot leads.
- Confidence threshold validation.
- Opt-out checks.
- Future date and timezone validation.
- UTC normalization for stored booking times.
- Booking idempotency.
- Booking request retrieval.
- Activity logging.

The booking endpoint records a consultation request. It does not create an external calendar event or automatically generate a Teams or Google Meet link.

The Microsoft Teams integration was not completed because the available personal Microsoft account does not support the required delegated online-meeting creation API workflow.

Calendar confirmation and meeting-link generation therefore remain pending.

## 8. Failure Analysis

The latest classification evaluation identifies two incorrect Warm predictions.

Other limitations include:

- Ambiguous messages may not contain enough information for reliable qualification.
- Deterministic extraction depends on recognized phrases and patterns.
- Expected extraction labels were manually prepared after inspecting the extractor.
- Location extraction lacks positive examples in the current dataset.
- Confidence measures field completeness rather than calibrated uncertainty.
- Low-confidence leads are routed to human review.
- Live external LLM extraction has not been validated in the latest offline evaluation.
- Real follow-up delivery and external consultation booking are not integrated.

The generated `error_analysis.csv` and `extraction_error_analysis.csv` files provide detailed classification and extraction error records.

## 9. Guardrails and Reliability

The implementation includes:

- Pydantic validation for structured AI extraction.
- Limited LLM retry handling.
- Deterministic fallback when AI extraction is unavailable.
- Prompt instructions to treat lead messages as untrusted input.
- Human review for low-confidence leads.
- Escalation for complaints, legal-related messages, fraud or abuse reports, and human assistance requests.
- Explainable deterministic scoring.
- Activity logging and activity history API.
- Webhook idempotency.
- Duplicate detection.
- Explicit status transition validation.
- Follow-up idempotency.
- Booking idempotency.
- Maximum follow-up limits.
- Opt-out enforcement for new follow-up requests.

These checks provide a prototype-level reliability baseline. Escalation currently uses keyword-based rules, and the human review queue is represented by routing metadata rather than a connected employee notification system.

Additional operational testing is required before production deployment.

## 10. Prompt Versions and Extraction Approach

The project maintains five documented prompt versions:

| Version | Main focus |
|---|---|
| V1.0 | Basic structured extraction |
| V2.0 | Conservative extraction and safety rules |
| V3.0 | Improved ambiguity and missing-information handling |
| V4.0 | Conflicting information, uncertainty and output validation |
| V5.0 | Enhanced evidence-based extraction and prompt-injection safeguards |

### Prompt comparison

A qualitative review was performed on the documented prompt versions.

The prompt versions progressively improve extraction instructions, ambiguity handling, missing-information identification and security guidance.

This is a prompt-design assessment, not an empirical performance comparison.

### Current integration

The Python AI extraction component loads:

`prompts/lead_extraction_v5.md`

The extraction metadata records:

`lead_extraction_v5`

The implementation uses structured Pydantic output validation, limited retries and deterministic fallback.

The latest offline evaluation uses the deterministic qualification pipeline.

### Live comparison status

No live comparison between prompt versions was performed because available LLM API credits were unavailable.

The following measurements remain pending:

- Comparative extraction accuracy.
- Exact-match accuracy for each prompt.
- Malformed output rate.
- Average and p95 latency.
- API cost per lead.
- Comparative prompt-injection performance.

A future evaluation should run the selected prompt versions against the same independently labelled test dataset using the same model and configuration.

## 11. Automated Test Results

The complete automated test suite was executed using:

```bash
python -m pytest -v
```

Latest reported result:

**83 tests passed.**

The tests cover:

- AI extraction behaviour.
- Deterministic qualification.
- Scoring.
- Confidence calculation.
- Routing.
- Webhook processing.
- Status transitions.
- Follow-up controls.
- Human handover behaviour.
- Consultation booking validation.
- Booking idempotency.
- Booking timezone handling.

The latest test run confirms that the implemented booking and follow-up functionality passes the current automated test suite.

## 12. Performance Measurement and Future Work

The current implementation contains two qualification approaches:

1. Structured AI-assisted extraction using a Pydantic output schema.
2. Deterministic Python extraction as a fallback and offline baseline.

The latest classification and extraction evaluation results are based on the deterministic offline pipeline.

Future evaluation should include:

- Independently labelled extraction examples.
- Positive and negative examples for every extraction field.
- Live prompt comparisons.
- Extraction precision, recall and field-level accuracy.
- Average, median and p95 latency.
- API cost per lead.
- Failure and fallback rates.
- Real CRM integration.
- Actual follow-up delivery.
- External consultation booking integration.
- Employee notification integration.
- Broader reliability and security testing.

## 13. Conclusion

The latest deterministic classification evaluation achieved **93.33% accuracy** across 30 synthetic leads.

The labelled extraction comparison achieved **100% agreement across 150 field comparisons**, subject to the limitations described above.

The expanded routing evaluation achieved **100% agreement across 34 test cases**.

The latest reported automated test suite passed **83 tests**.

The project demonstrates webhook processing, structured extraction, deterministic qualification, lead scoring, confidence checking, routing, duplicate prevention, follow-up controls, opt-out enforcement, consultation booking requests and activity logging.

The project is presented as an evaluated prototype rather than a production-ready deployment.

Live LLM prompt comparison, independent extraction benchmarking, production CRM integration, real message delivery, external meeting creation, durable failure queues and production security hardening remain future work.
