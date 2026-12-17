
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database.models import (
    Lead,
    ActivityLog,
    FollowUpAttempt,
)

from app.config import MAX_FOLLOWUPS


ALLOWED_CHANNELS = {"email", "sms", "instagram"}
MAX_MESSAGE_LENGTH = 2000
MAX_IDEMPOTENCY_KEY_LENGTH = 200


def queue_followup(
    db: Session,
    lead_id: int,
    message: str,
    channel: str = "email",
    idempotency_key: str = "",
):
    """
    Queue a follow-up while enforcing opt-out,
    maximum follow-up count and duplicate prevention.

    This function does not send an actual message.
    """

    if not isinstance(idempotency_key, str):
        raise ValueError("Invalid idempotency key")

    if not idempotency_key.strip():
        raise ValueError("Idempotency key is required")

    idempotency_key = idempotency_key.strip()

    if len(idempotency_key) > MAX_IDEMPOTENCY_KEY_LENGTH:
        raise ValueError("Idempotency key is too long")

    if not isinstance(message, str) or not message.strip():
        raise ValueError("Follow-up message cannot be empty")

    message = message.strip()

    if len(message) > MAX_MESSAGE_LENGTH:
        raise ValueError("Follow-up message is too long")

    if not isinstance(channel, str):
        raise ValueError("Invalid follow-up channel")

    channel = channel.strip().lower()

    if channel not in ALLOWED_CHANNELS:
        raise ValueError("Unsupported follow-up channel")

    try:
        lead = (
            db.query(Lead)
            .filter(Lead.id == lead_id)
            .with_for_update()
            .first()
        )

        if not lead:
            raise LookupError("Lead not found")

        existing_attempt = db.query(FollowUpAttempt).filter_by(
            lead_id=lead_id,
            idempotency_key=idempotency_key,
        ).first()

        if existing_attempt:
            return {
                "message": "Duplicate follow-up request",
                "lead_id": lead_id,
                "followup_id": existing_attempt.id,
                "status": existing_attempt.status,
            }

        if lead.opted_out:
            raise PermissionError(
                "Follow-up blocked because the lead opted out"
            )

        current_count = lead.followup_count or 0

        if current_count >= MAX_FOLLOWUPS:
            raise ValueError(
                f"Maximum of {MAX_FOLLOWUPS} follow-ups reached"
            )

        attempt = FollowUpAttempt(
            lead_id=lead_id,
            idempotency_key=idempotency_key,
            channel=channel,
            message=message,
            status="QUEUED",
        )

        db.add(attempt)

        lead.followup_count = current_count + 1

        db.add(
            ActivityLog(
                lead_id=lead_id,
                action="Follow-up Queued",
                details=(
                    f"Follow-up {lead.followup_count} queued "
                    f"through {channel}"
                ),
            )
        )

        db.commit()
        db.refresh(attempt)

        return {
            "message": "Follow-up queued successfully",
            "lead_id": lead_id,
            "followup_id": attempt.id,
            "followup_count": lead.followup_count,
            "status": attempt.status,
        }

    except IntegrityError:
        db.rollback()

        existing_attempt = db.query(FollowUpAttempt).filter_by(
            lead_id=lead_id,
            idempotency_key=idempotency_key,
        ).first()

        if existing_attempt:
            return {
                "message": "Duplicate follow-up request",
                "lead_id": lead_id,
                "followup_id": existing_attempt.id,
                "status": existing_attempt.status,
            }

        raise

    except Exception:
        db.rollback()
        raise
