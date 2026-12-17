
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.services.opt_out_manager import opt_out_lead

router = APIRouter()


@router.post("/leads/{lead_id}/opt-out")
def opt_out(
    lead_id: int,
    db: Session = Depends(get_db),
):
    try:
        return opt_out_lead(db, lead_id)

    except LookupError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error),
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to process opt-out request",
        )
