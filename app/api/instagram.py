
from fastapi import APIRouter, Depends, Header
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.schemas.lead_schema import InstagramWebhookPayload
from app.services.normalizer import normalize_instagram
from app.services.webhook_processor import process_webhook

router = APIRouter()


@router.post("/webhook/instagram")
def receive_instagram_lead(
    data: InstagramWebhookPayload,
    db: Session = Depends(get_db),
    idempotency_key: str | None = Header(
        default=None,
        alias="Idempotency-Key",
        max_length=200,
    ),
):
    payload = data.model_dump()

    lead_data = normalize_instagram(payload)
    lead_dict = lead_data.model_dump()

    event_id = idempotency_key or data.event_id

    return process_webhook(
        db=db,
        lead_dict=lead_dict,
        source="instagram",
        event_id=event_id,
    )
