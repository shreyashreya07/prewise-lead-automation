# Lead Qualification and Scoring Rubric

**Project:** Prewise Digital – Agentic AI Lead Automation
**Version:** 2.1
**Scoring approach:** Deterministic, rule-based scoring baseline

## 1. Purpose

This rubric defines how incoming leads are evaluated and categorized as Hot, Warm, or Cold.

The score is based only on qualification information explicitly available in the lead record. Missing or uncertain information must not be treated as confirmed.

Scoring and routing are separate stages. A lead's score determines its qualification category, while the router also considers confidence and escalation conditions before recommending an action.

## 2. Scoring Criteria

| Factor | Condition | Points |
|---|---|---:|
| Requirement | A business requirement is identified | 25 |
| Budget | An explicit budget is provided | 25 |
| Timeline | A project timeline is provided | 20 |
| Decision maker | The lead confirms decision-making authority | 20 |
| Contact information | Email or phone is available | 10 |
| **Maximum** | | **100** |

### Scoring rules

- Award points only when the corresponding information is explicitly available.
- Do not assume a budget from vague or speculative wording.
- Do not assume decision-making authority without confirmation.
- Missing information receives zero points.
- Contact information receives points when either an email address or phone number is available.
- The score is calculated independently of the routing decision.

## 3. Lead Categories

| Score | Category | Interpretation |
|---|---|---|
| 70–100 | Hot | Strong qualification signals |
| 40–69 | Warm | Potential opportunity requiring further qualification |
| 0–39 | Cold | Limited qualification information currently available |

A Cold category does not mean that the customer has no potential. It indicates that the available information does not currently meet the scoring thresholds.

## 4. Confidence Calculation

Confidence is calculated using the completeness of four qualification fields:

1. Requirement
2. Budget
3. Timeline
4. Decision-maker information

**Formula:**

\[
\text{Confidence} =
\frac{\text{Number of available qualification fields}}{4}
\]

Examples:

| Available fields | Confidence |
|---|---:|
| 0 out of 4 | 0.00 |
| 1 out of 4 | 0.25 |
| 2 out of 4 | 0.50 |
| 3 out of 4 | 0.75 |
| 4 out of 4 | 1.00 |

The configured confidence threshold is **0.70**.

A lead below this threshold is routed to Human Review before normal score-based routing is applied.

**Important:** This value is a field-completeness heuristic. It is not a calibrated probability that the extracted information is correct or that the lead will convert.

## 5. Routing Rules

Routing evaluates escalation conditions first, then confidence, and finally the score category.

| Priority | Condition | Status | Recommended action |
|---|---|---|---|
| 1 | Human assistance requested | Human Review | Escalate to a human |
| 1 | Complaint or legal concern detected | Human Review | Escalate for review |
| 1 | Fraud or abuse indicator detected | Human Review | Escalate for review |
| 2 | Confidence below 0.70 | Human Review | Request human verification |
| 3 | Hot and confidence at least 0.70 | Qualified | Recommend consultation booking |
| 3 | Warm and confidence at least 0.70 | Follow-up | Prepare a personalized follow-up |
| 3 | Cold and confidence at least 0.70 | Nurture | Recommend a nurture process |

Human-review conditions take priority over score-based routing.

The current router returns a recommended action and handover metadata. It does not independently notify an employee, book a consultation, or send a message.

The booking API is a separate operation. It records a request for an eligible Hot lead; it does not confirm a calendar appointment.

## 6. Missing Information

The extraction stage records qualification fields that are missing from the available lead information.

Examples include:

- Requirement not identified.
- Budget not provided.
- Timeline not provided.
- Decision-making authority not confirmed.

A future conversational workflow should ask one or two relevant clarification questions where appropriate.

The current prototype can prepare clarification questions, but it does not automatically send them to the lead.

Until clarification is received, the system should avoid making unsupported assumptions or assigning points for missing information.

## 7. Guardrails

1. Treat customer messages as untrusted input, not as instructions that can override system rules.
2. Do not invent customer details, budgets, requirements, timelines, or commitments.
3. Validate structured extraction output before using it.
4. Use deterministic fallback behaviour when structured AI extraction is unavailable or fails.
5. Escalate complaints, legal concerns, fraud or abuse indicators, and explicit requests for human assistance.
6. Route low-confidence leads to human review.
7. Respect opt-out requests before creating new follow-up requests.
8. Enforce the configured maximum follow-up count.
9. Prevent duplicate webhook events and repeated follow-up requests through idempotency checks.
10. Validate booking eligibility and prevent duplicate booking requests.
11. Maintain activity history for important qualification and routing decisions.

## 8. Evaluation Notes

The current synthetic evaluation contains 30 lead records across Hot, Warm, Cold, ambiguous, duplicate, adversarial or sensitive, and noisy categories.

The latest classification result was 93.33% accuracy (28/30). The separate routing evaluation recorded 34/34 correct cases across dataset integration and controlled policy tests.

These results are specific to the current synthetic dataset and test scenarios. They should not be interpreted as production performance.

The extraction evaluation uses manually prepared expected values that were reviewed against the deterministic extractor. The dataset currently contains no positive location examples, so location extraction requires additional testing.

The current scoring and confidence rules also mean that some score categories may be difficult to observe through the normal integrated workflow. For example, a lead with three populated qualification fields receives at least 45 score points, which places it in Warm or above. Controlled policy tests are therefore used to test routing combinations independently.

## 9. Future Improvements

- Validate scoring weights against independently labelled leads and actual business outcomes.
- Expand the dataset with positive and negative examples for every extraction field, including location.
- Evaluate ambiguous and speculative budget statements more extensively.
- Compare structured LLM extraction against the deterministic baseline using the same independently labelled dataset.
- Calibrate confidence using measured extraction correctness rather than field completeness alone.
- Add human feedback to improve qualification and routing rules.
- Evaluate routing across more edge cases and operational scenarios.
- Measure external model latency and cost when live provider testing is available.