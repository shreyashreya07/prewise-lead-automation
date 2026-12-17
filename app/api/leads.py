from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.database.models import Lead, ActivityLog
from app.services.status_manager import update_lead_status


router = APIRouter()


class StatusUpdateRequest(BaseModel):
    status: str


@router.get("/leads")
def get_all_leads(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Retrieve leads with pagination."""

    query = db.query(Lead).order_by(Lead.created_at.desc(), Lead.id.desc())

    total = query.count()

    leads = query.offset(skip).limit(limit).all()

    return {
        "total_leads": total,
        "skip": skip,
        "limit": limit,
        "leads": [
            {
                "lead_id": lead.id,
                "source": lead.source,
                "name": lead.name,
                "email": lead.email,
                "phone": lead.phone,
                "company": lead.company,
                "requirement": lead.requirement,
                "budget": lead.budget,
                "timeline": lead.timeline,
                "decision_maker": lead.decision_maker,
                "location": lead.location,
                "score": lead.score,
                "score_points": lead.score_points,
                "reason": lead.reason,
                "confidence": lead.confidence,
                "status": lead.status,
                "owner": lead.owner,
                "opted_out": lead.opted_out,
                "followup_count": lead.followup_count,
                "created_at": (
                    lead.created_at.isoformat()
                    if lead.created_at else None
                ),
                "updated_at": (
                    lead.updated_at.isoformat()
                    if lead.updated_at else None
                ),
            }
            for lead in leads
        ],
    }


@router.get("/leads/{lead_id}")
def get_lead_by_id(
    lead_id: int,
    db: Session = Depends(get_db),
):
    """Retrieve one lead by ID."""

    lead = db.query(Lead).filter(
        Lead.id == lead_id
    ).first()

    if not lead:
        raise HTTPException(
            status_code=404,
            detail="Lead not found",
        )

    return {
        "lead_id": lead.id,
        "source": lead.source,
        "name": lead.name,
        "email": lead.email,
        "phone": lead.phone,
        "company": lead.company,
        "message": lead.message,
        "requirement": lead.requirement,
        "budget": lead.budget,
        "timeline": lead.timeline,
        "decision_maker": lead.decision_maker,
        "location": lead.location,
        "score": lead.score,
        "score_points": lead.score_points,
        "reason": lead.reason,
        "confidence": lead.confidence,
        "status": lead.status,
        "owner": lead.owner,
        "opted_out": lead.opted_out,
        "followup_count": lead.followup_count,
        "created_at": (
            lead.created_at.isoformat()
            if lead.created_at else None
        ),
        "updated_at": (
            lead.updated_at.isoformat()
            if lead.updated_at else None
        ),
    }


@router.patch("/leads/{lead_id}/status")
def change_lead_status(
    lead_id: int,
    request: StatusUpdateRequest,
    db: Session = Depends(get_db),
):
    try:
        return update_lead_status(
            db=db,
            lead_id=lead_id,
            new_status=request.status,
        )

    except LookupError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error),
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error),
        )


@router.get("/leads/{lead_id}/activities")
def get_lead_activities(
    lead_id: int,
    db: Session = Depends(get_db),
):
    """Retrieve the activity history for a lead."""

    lead = db.query(Lead).filter(
        Lead.id == lead_id
    ).first()

    if not lead:
        raise HTTPException(
            status_code=404,
            detail="Lead not found",
        )

    activities = (
        db.query(ActivityLog)
        .filter(ActivityLog.lead_id == lead_id)
        .order_by(ActivityLog.created_at.asc(), ActivityLog.id.asc())
        .all()
    )

    return {
        "lead_id": lead_id,
        "total_activities": len(activities),
        "activities": [
            {
                "activity_id": activity.id,
                "action": activity.action,
                "details": activity.details,
                "created_at": (
                    activity.created_at.isoformat()
                    if activity.created_at
                    else None
                ),
            }
            for activity in activities
        ],
    }
