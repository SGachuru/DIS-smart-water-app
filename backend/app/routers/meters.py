from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Account, Meter, Reading
from app.schemas import MeterCreate, MeterRead, ReadingRead
from app.services.time_utils import to_utc_naive

router = APIRouter(prefix="/meters", tags=["meters"])


@router.get("", response_model=list[MeterRead])
def list_meters(
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    statement = select(Meter).order_by(Meter.id).offset(offset).limit(limit)
    return list(db.scalars(statement))


@router.get("/{meter_id}/readings", response_model=list[ReadingRead])
def list_meter_readings(
    meter_id: int,
    start: datetime | None = Query(default=None, alias="from"),
    end: datetime | None = Query(default=None, alias="to"),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    if db.get(Meter, meter_id) is None:
        raise HTTPException(status_code=404, detail="Meter not found")
    statement = select(Reading).where(Reading.meter_id == meter_id)
    if start is not None:
        statement = statement.where(Reading.recorded_at >= to_utc_naive(start))
    if end is not None:
        statement = statement.where(Reading.recorded_at <= to_utc_naive(end))
    statement = statement.order_by(Reading.recorded_at.desc(), Reading.id.desc()).offset(offset).limit(limit)
    return list(db.scalars(statement))


@router.post("", response_model=MeterRead, status_code=status.HTTP_201_CREATED)
def create_meter(payload: MeterCreate, db: Session = Depends(get_db)):
    if db.get(Account, payload.account_id) is None:
        raise HTTPException(status_code=404, detail="Account not found")
    meter = Meter(**payload.model_dump())
    db.add(meter)
    db.commit()
    db.refresh(meter)
    return meter
