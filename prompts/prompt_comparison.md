# Prompt Version Comparison

## Purpose
This document compares Lead Extraction Prompt V3.0 and V4.0 for the Prewise Agentic AI Lead Automation project.

## Comparison

| Evaluation Area | Prompt V3.0 | Prompt V4.0 |
|---|---|---|
| Explicit information extraction | Yes | Yes |
| Missing information handling | Yes | Yes |
| Prompt injection protection | Yes | Yes |
| Budget uncertainty | Yes | More detailed |
| Conflicting values | Basic handling | Explicit handling |
| Ambiguous timelines | Yes | More detailed |
| Decision-maker extraction | Yes | More detailed |
| Output validation | Basic | Explicit validation |
| Separation of extraction and scoring | Yes | Yes |

## Key Improvements in V4.0

1. Defines how to handle conflicting budget and timeline values.
2. Provides clearer rules for hypothetical and uncertain statements.
3. Adds a final output validation checklist.
4. Clarifies how to handle ambiguous decision-making authority.
5. Reinforces the separation between extraction and lead scoring.

## Evaluation Status

- Prompt V3.0: Documented.
- Prompt V4.0: Documented.
- Qualitative prompt review: Completed.
- Live LLM comparison: Not performed because API access and available credits were unavailable.
- Comparative accuracy, latency, and API cost: Not measured.

## Future Evaluation Plan

When an LLM API becomes available:

1. Run V3.0 against the same labelled synthetic dataset.
2. Run V4.0 against the same dataset.
3. Compare extraction accuracy, exact-match accuracy, malformed output rate, latency, and cost.
4. Review incorrect extractions and prompt-injection test cases.
5. Select the better-performing version based on measured results.

## Conclusion

V4.0 provides more explicit instructions for ambiguous and conflicting customer information. However, this is a qualitative design assessment. Its actual performance improvement over V3.0 has not yet been established through live model testing.