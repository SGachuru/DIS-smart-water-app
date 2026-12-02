from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Meter, Reading
from app.schemas import ReadingCreate, ReadingRead
from app.services.mdm import record_reading
from app.services.time_utils import utc_now

router = APIRouter(prefix="/readings", tags=["readings"])


@router.get("", response_model=list[ReadingRead])
def list_readings(db: Session = Depends(get_db)):
    return list(db.scalars(select(Reading).order_by(Reading.recorded_at.desc(), Reading.id.desc()).limit(500)))


@router.post("", response_model=ReadingRead, status_code=status.HTTP_201_CREATED)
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
