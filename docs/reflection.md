# Project Reflection – Prewise Digital Agentic AI Lead Automation

Building this lead automation workflow helped me understand how individual components can work together to create an end-to-end automation system.

I started by creating separate Instagram-style and website-style API endpoints and developing a common data normalization process. I then implemented duplicate detection, qualification extraction, lead scoring, confidence checking, routing, SQLite persistence, and activity logging.

One of the main challenges was handling incomplete, ambiguous, and repeated lead information. I addressed this through deterministic extraction rules, structured AI extraction integration with Pydantic validation, and a fallback mechanism. I also implemented webhook idempotency to prevent repeated events from creating duplicate records.

I developed a scoring rubric to categorize leads as Hot, Warm, or Cold. I kept scoring separate from routing so that sensitive cases and low-confidence leads could be sent for human review before normal score-based decisions were applied.

Another important part of the project was reliability. I added controlled status transitions, follow-up request idempotency, a maximum follow-up limit, and opt-out enforcement. I also implemented deterministic personalized follow-up drafts and a queueing API. These features record follow-up requests, but actual external message delivery is not yet connected.

I extended the workflow with consultation booking request management. The booking API validates lead eligibility, checks that the requested date is in the future and timezone-aware, normalizes the date and time to UTC, and prevents duplicate booking requests. This records a request rather than confirming a real calendar appointment or creating a Teams or Google Meet link.

For evaluation, I created 30 synthetic lead records covering Hot, Warm, Cold, ambiguous, duplicate, adversarial or sensitive, and noisy cases. The classification evaluation achieved **93.33% accuracy (28 out of 30)**. Hot-class recall was 100%. The routing evaluation achieved **100% across 34 cases**, consisting of 30 dataset integration cases and four controlled policy cases. Extraction evaluation recorded 150 out of 150 expected field comparisons correctly.

These results need to be interpreted carefully. The dataset is synthetic, and the expected extraction values were manually prepared after reviewing the deterministic extraction behaviour. The dataset also does not contain positive location examples. Therefore, the extraction result is not independent evidence of general extraction performance. Similarly, the routing result measures the implemented policy against designed test cases, not real-world sales outcomes.

I also integrated an optional structured LLM extraction path with schema validation, retry handling, and deterministic fallback. However, I could not validate a live provider call during this evaluation because API credits were unavailable. The AI integration was tested using mocked behaviour, so I would not describe it as a live production-tested feature.

The project helped me identify important areas for improvement. The current confidence value measures field completeness rather than calibrated prediction probability. Actual CRM synchronization, human notifications, calendar integration, message delivery, durable retry handling, and automated clarification conversations are still outside the implemented scope.

The automated test suite currently has **83 passing tests**, covering important areas such as qualification, scoring, routing, validation, webhook processing, follow-up controls, opt-out enforcement, and booking request management.

Overall, this project strengthened my understanding of FastAPI development, structured data validation, workflow orchestration, database integration, idempotency, business-rule design, automated testing, and evaluation. Most importantly, it taught me that an automation system should not only make decisions but also handle uncertainty transparently, preserve traceability, and involve human review when appropriate.