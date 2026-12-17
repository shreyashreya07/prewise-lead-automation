
from datetime import timezone
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.database.models import BookingRequest
from app.services.booking_manager import create_booking_request


router = APIRouter(tags=["Consultation Bookings"])


def format_utc_datetime(value):
    if value is None:
        return None

    # SQLite returns naive datetime values.
    # Our booking service stores these values in UTC.
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)

    return value.astimezone(timezone.utc).isoformat()


class BookingRequestInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    preferred_datetime: datetime = Field()
    idempotency_key: str = Field(min_length=1, max_length=200)


@router.post("/leads/{lead_id}/bookings")
def request_consultation(
    lead_id: int,
    payload: BookingRequestInput,
    db: Session = Depends(get_db),
):
    try:
        booking = create_booking_request(
            db=db,
            lead_id=lead_id,
            preferred_datetime=payload.preferred_datetime,
            idempotency_key=payload.idempotency_key,
        )

        return {
            "message": "Consultation request recorded successfully.",
            "booking_id": booking.id,
            "lead_id": booking.lead_id,
            "preferred_datetime": format_utc_datetime(
                booking.preferred_datetime
            ),
            "duration_minutes": booking.duration_minutes,
            "status": booking.status,
            "meeting_link": booking.meeting_link,
            "calendar_confirmation": "PENDING",
        }

    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))

    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/leads/{lead_id}/bookings")
def get_lead_bookings(
    lead_id: int,
    db: Session = Depends(get_db),
):
    bookings = (
        db.query(BookingRequest)
        .filter(BookingRequest.lead_id == lead_id)
        .order_by(BookingRequest.created_at.desc())
        .all()
    )

    return [
        {
            "booking_id": booking.id,
            "preferred_datetime": format_utc_datetime(
                booking.preferred_datetime
            ),
            "duration_minutes": booking.duration_minutes,
            "status": booking.status,
            "meeting_link": booking.meeting_link,
        }
        for booking in bookings
    ]
