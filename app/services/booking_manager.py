
from datetime import datetime, timezone

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database.models import (
    Lead,
    ActivityLog,
    BookingRequest,
)

CONFIDENCE_THRESHOLD = 0.70
BOOKING_DURATION_MINUTES = 30


def create_booking_request(
    db: Session,
    lead_id: int,
    preferred_datetime: datetime,
    idempotency_key: str,
):
    if not idempotency_key or not idempotency_key.strip():
        raise ValueError("Idempotency key is required.")

    lead = db.query(Lead).filter(Lead.id == lead_id).first()

    if not lead:
        raise LookupError("Lead not found.")

    if lead.opted_out:
        raise PermissionError("This lead has opted out.")

    if lead.score != "Hot":
        raise ValueError(
            "Consultation booking is only available for Hot leads."
        )

    if lead.confidence is None or lead.confidence < CONFIDENCE_THRESHOLD:
        raise ValueError("Lead requires human review before booking.")

    if (
        preferred_datetime.tzinfo is None
        or preferred_datetime.utcoffset() is None
    ):
        raise ValueError(
            "Preferred date and time must include a valid timezone."
        )

    now_utc = datetime.now(timezone.utc)

    if preferred_datetime <= now_utc:
        raise ValueError("Preferred date and time must be in the future.")

    # SQLite does not preserve timezone information.
    # Store the equivalent UTC time as a naive datetime.
    preferred_datetime_utc = (
        preferred_datetime
        .astimezone(timezone.utc)
        .replace(tzinfo=None)
    )

    existing = (
        db.query(BookingRequest)
        .filter(
            BookingRequest.lead_id == lead_id,
            BookingRequest.idempotency_key == idempotency_key,
        )
        .first()
    )

    if existing:
        return existing

    booking = BookingRequest(
        lead_id=lead_id,
        idempotency_key=idempotency_key,
        preferred_datetime=preferred_datetime_utc,
        duration_minutes=BOOKING_DURATION_MINUTES,
        status="REQUESTED",
    )

    try:
        db.add(booking)
        db.flush()

        db.add(
            ActivityLog(
                lead_id=lead_id,
                action="CONSULTATION_REQUESTED",
                details=(
                    f"Consultation requested for "
                    f"{preferred_datetime.isoformat()}. "
                    "Stored internally in UTC. "
                    "Calendar confirmation is pending."
                ),
            )
        )

        db.commit()
        db.refresh(booking)

        return booking

    except IntegrityError:
        db.rollback()

        existing = (
            db.query(BookingRequest)
            .filter(
                BookingRequest.lead_id == lead_id,
                BookingRequest.idempotency_key == idempotency_key,
            )
            .first()
        )

        if existing:
            return existing

        raise
