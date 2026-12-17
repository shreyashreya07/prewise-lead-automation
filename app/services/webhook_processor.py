
import json
import logging
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database.models import Lead, ActivityLog, WebhookEvent

from app.agents.ai_lead_qualifier import qualify_lead_with_ai
from app.agents.lead_qualifier import generate_clarification_questions
from app.agents.lead_scorer import score_lead
from app.agents.confidence_checker import calculate_confidence
from app.agents.lead_router import route_lead


logger = logging.getLogger(__name__)


def _find_existing_lead(db: Session, lead_dict: dict):
    email = (lead_dict.get("email") or "").strip().lower()
    phone = (lead_dict.get("phone") or "").strip()

    existing_lead = None

    if email:
        existing_lead = db.query(Lead).filter(
            Lead.email == email
        ).first()

    if not existing_lead and phone:
        existing_lead = db.query(Lead).filter(
            Lead.phone == phone
        ).first()

    return existing_lead


def _build_lead_response(
    db: Session,
    lead_dict: dict,
    source: str,
):
    existing_lead = _find_existing_lead(db, lead_dict)

    if existing_lead:
        db.add(ActivityLog(
            lead_id=existing_lead.id,
            action="Duplicate Lead Detected",
            details=f"Matching lead received from {source}"
        ))

        return {
            "message": "Duplicate lead detected",
            "lead_id": existing_lead.id,
            "source": existing_lead.source,
        }

    qualification, extraction_metadata = qualify_lead_with_ai(
        lead_dict["message"]
    )

    confidence = calculate_confidence(qualification)

    scoring = score_lead(
        qualification,
        email=lead_dict.get("email"),
        phone=lead_dict.get("phone"),
    )

    routing = route_lead(
        score=scoring["score"],
        confidence=confidence,
        message=lead_dict["message"],
    )

    # Generate clarification questions from missing fields.
    clarification_questions = generate_clarification_questions(
        qualification
    )

    # Questions are suggestions only, not automatically delivered.
    clarification_status = (
        "MANUAL_REVIEW_REQUIRED"
        if routing.get("handover")
        else "DRAFTED_NOT_SENT"
    )

    lead = Lead(
        **lead_dict,
        requirement=qualification.requirement,
        budget=qualification.budget,
        timeline=qualification.timeline,
        decision_maker=qualification.decision_maker,
        location=qualification.location,
        score=scoring["score"],
        score_points=scoring["score_points"],
        reason=scoring["reason"],
        confidence=confidence,
        status=routing["status"],
    )

    db.add(lead)
    db.flush()

    activity_details = (
        f"{scoring['reason']}; "
        f"Confidence: {confidence}; "
        f"Status: {routing['status']}; "
        f"Next Action: {routing['action']}; "
        f"Routing Reason: {routing['reason']}; "
        f"Extraction Provider: {extraction_metadata['provider']}; "
        f"Model: {extraction_metadata['model']}; "
        f"Prompt Version: {extraction_metadata['prompt_version']}; "
        f"Extraction Method: {extraction_metadata['extraction_method']}; "
        f"Fallback Used: {extraction_metadata['fallback_used']}; "
        f"Clarification Questions: "
        f"{json.dumps(clarification_questions)}; "
        f"Clarification Status: {clarification_status}"
    )

    db.add(ActivityLog(
        lead_id=lead.id,
        action="Lead Qualified, Scored and Routed",
        details=activity_details,
    ))

    return {
        "message": (
            f"{source.capitalize()} lead captured, qualified, "
            "scored and routed"
        ),
        "lead_id": lead.id,
        "source": lead.source,
        "qualification": qualification.model_dump(),
        "clarification_questions": clarification_questions,
        "clarification_status": clarification_status,
        "extraction_metadata": extraction_metadata,
        "scoring": scoring,
        "confidence": confidence,
        "status": routing["status"],
        "routing": routing,
    }


def process_webhook(
    db: Session,
    lead_dict: dict,
    source: str,
    event_id: str | None = None,
):
    """
    Process a webhook.

    Source + event_id provides webhook idempotency.
    Contact-based duplicate detection remains active.
    """

    event_id = event_id.strip() if event_id else None

    if event_id:
        existing_event = db.query(WebhookEvent).filter(
            WebhookEvent.source == source,
            WebhookEvent.event_id == event_id,
        ).first()

        if existing_event:
            if existing_event.status == "COMPLETED":
                return json.loads(existing_event.response_json)

            raise HTTPException(
                status_code=409,
                detail="This webhook event is already being processed."
            )

    try:
        if event_id:
            event = WebhookEvent(
                source=source,
                event_id=event_id,
                status="PROCESSING",
            )
            db.add(event)
            db.flush()

        response = _build_lead_response(
            db=db,
            lead_dict=lead_dict,
            source=source,
        )

        if event_id:
            event.status = "COMPLETED"
            event.response_json = json.dumps(response)
            event.completed_at = datetime.now(timezone.utc)

        db.commit()

        return response

    except IntegrityError:
        db.rollback()

        if event_id:
            existing_event = db.query(WebhookEvent).filter(
                WebhookEvent.source == source,
                WebhookEvent.event_id == event_id,
            ).first()

            if existing_event and existing_event.status == "COMPLETED":
                return json.loads(existing_event.response_json)

        raise HTTPException(
            status_code=409,
            detail="Duplicate webhook event or database conflict."
        )

    except HTTPException:
        db.rollback()
        raise

    except Exception:
        db.rollback()
        logger.exception(
            "Webhook processing failed for source %s",
            source
        )

        raise HTTPException(
            status_code=500,
            detail="Webhook processing failed."
        )
