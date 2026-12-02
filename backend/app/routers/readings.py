from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Meter, Reading
from app.schemas import ReadingCreate, ReadingRead
from app.services.mdm import record_reading
from app.services.time_utils import utc_now

router = APIRouter(prefix="/readings", tags=["readings"])


@router.get("", response_model=list[ReadingRead])
def list_readings(
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    statement = select(Reading).order_by(Reading.recorded_at.desc(), Reading.id.desc()).offset(offset).limit(limit)
    return list(db.scalars(statement))


@router.post("", response_model=ReadingRead, status_code=status.HTTP_201_CREATED, include_in_schema=False)
@router.post("/manual", response_model=ReadingRead, status_code=status.HTTP_201_CREATED)
def create_reading(payload: ReadingCreate, db: Session = Depends(get_db)):
    meter = db.get(Meter, payload.meter_id)
    if meter is None:
        raise HTTPException(status_code=404, detail="Meter not found")
    return record_reading(
        db,
        meter,
        payload.reading_m3,
        payload.recorded_at or utc_now(),
        payload.source,
    )
