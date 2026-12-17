
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.database.models import Lead
from app.services.followup_manager import queue_followup
from app.services.followup_generator import generate_followup_message


router = APIRouter()


class FollowUpRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    message: str = Field(min_length=1, max_length=2000)
    channel: Literal["email", "sms", "instagram"] = "email"
    idempotency_key: str = Field(min_length=1, max_length=200)

    @field_validator("message", "idempotency_key")
    @classmethod
    def reject_blank_values(cls, value):
        if not value.strip():
            raise ValueError("Value cannot be empty")
        return value


@router.get("/leads/{lead_id}/followups/draft")
def get_followup_draft(
    lead_id: int,
    db: Session = Depends(get_db),
):
    lead = db.query(Lead).filter(
        Lead.id == lead_id
    ).first()

    if not lead:
        raise HTTPException(
            status_code=404,
            detail="Lead not found",
        )

    if lead.opted_out:
        raise HTTPException(
            status_code=403,
            detail="Follow-up blocked because the lead opted out",
        )

    return {
        "lead_id": lead_id,
        "message": generate_followup_message(lead),
        "status": "DRAFT",
        "delivery_status": "NOT_SENT",
    }


@router.post("/leads/{lead_id}/followups")
def create_followup(
    lead_id: int,
    request: FollowUpRequest,
    db: Session = Depends(get_db),
):
    try:
        return queue_followup(
            db=db,
            lead_id=lead_id,
            message=request.message,
            channel=request.channel,
            idempotency_key=request.idempotency_key,
        )

    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error))

    except PermissionError as error:
        raise HTTPException(status_code=403, detail=str(error))

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to queue follow-up",
        )
