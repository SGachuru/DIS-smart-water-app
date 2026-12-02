from datetime import datetime
from math import isfinite

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Meter, Reading
from app.services.time_utils import to_utc_naive


def record_reading(db: Session, meter: Meter, reading_m3: float, recorded_at: datetime, source: str) -> Reading:
    if meter.status != "active":
        raise HTTPException(status_code=400, detail="Meter is not active")
    if not isfinite(reading_m3) or reading_m3 < 0:
        raise HTTPException(status_code=422, detail="Register value must be finite and non-negative")

    recorded_at = to_utc_naive(recorded_at)
    same_time = db.scalar(
        select(Reading)
        .where(Reading.meter_id == meter.id, Reading.recorded_at == recorded_at)
        .order_by(Reading.id.desc())
        .limit(1)
    )
    if same_time is not None:
        if same_time.reading_m3 == reading_m3:
            return same_time
        raise HTTPException(status_code=409, detail="A reading already exists for this meter and timestamp")

    previous = db.scalar(
        select(Reading)
        .where(Reading.meter_id == meter.id, Reading.recorded_at < recorded_at)
        .order_by(Reading.recorded_at.desc(), Reading.id.desc())
        .limit(1)
    )
    following = db.scalar(
        select(Reading)
        .where(Reading.meter_id == meter.id, Reading.recorded_at > recorded_at)
        .order_by(Reading.recorded_at.asc(), Reading.id.asc())
        .limit(1)
    )
    if previous is not None and reading_m3 < previous.reading_m3:
        raise HTTPException(status_code=422, detail="Meter register cannot decrease from the previous reading")
    if following is not None and reading_m3 > following.reading_m3:
        raise HTTPException(status_code=422, detail="Meter register cannot exceed a later reading")

    reading = Reading(meter_id=meter.id, reading_m3=reading_m3, recorded_at=recorded_at, source=source)
    db.add(reading)
    db.commit()
    db.refresh(reading)
    return reading
