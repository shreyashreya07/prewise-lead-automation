
from sqlalchemy.orm import Session

from app.database.models import Lead, ActivityLog
from app.agents.lead_router import validate_status_transition


def update_lead_status(
    db: Session,
    lead_id: int,
    new_status: str,
):
    lead = db.query(Lead).filter(
        Lead.id == lead_id
    ).first()

    if not lead:
        raise LookupError("Lead not found")

    old_status = lead.status

    # Enforce the transition rules
    validate_status_transition(
        old_status,
        new_status,
    )

    lead.status = new_status

    db.add(ActivityLog(
        lead_id=lead.id,
        action="Lead Status Updated",
        details=f"Status changed from {old_status} to {new_status}",
    ))

    db.commit()
    db.refresh(lead)

    return {
        "message": "Lead status updated successfully",
        "lead_id": lead.id,
        "previous_status": old_status,
        "new_status": lead.status,
    }
