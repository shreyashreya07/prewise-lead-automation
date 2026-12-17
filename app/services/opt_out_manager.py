
from sqlalchemy.orm import Session

from app.database.models import Lead, ActivityLog


def opt_out_lead(db: Session, lead_id: int):
    lead = db.query(Lead).filter(
        Lead.id == lead_id
    ).first()

    if not lead:
        raise LookupError("Lead not found")

    if lead.opted_out:
        return {
            "message": "Lead has already opted out",
            "lead_id": lead.id,
            "opted_out": True,
        }

    lead.opted_out = True

    db.add(ActivityLog(
        lead_id=lead.id,
        action="Lead Opted Out",
        details="Lead opted out of future follow-up communication",
    ))

    db.commit()

    return {
        "message": "Lead successfully opted out",
        "lead_id": lead.id,
        "opted_out": True,
    }
