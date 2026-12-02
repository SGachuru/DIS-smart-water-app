from datetime import datetime

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Meter, Reading
from app.services.time_utils import to_utc_naive


def record_reading(db: Session, meter: Meter, reading_m3: float, recorded_at: datetime, source: str) -> Reading:
    if meter.status != "active":
        raise HTTPException(status_code=400, detail="Meter is not active")

    recorded_at = to_utc_naive(recorded_at)
    latest = db.scalar(
        select(Reading)
        .where(Reading.meter_id == meter.id)
        .order_by(Reading.recorded_at.desc(), Reading.id.desc())
        .limit(1)
    )
    if latest is not None and recorded_at < latest.recorded_at:
        raise HTTPException(status_code=422, detail="Reading timestamp cannot be earlier than the latest reading")
    if latest is not None and reading_m3 < latest.reading_m3:
        raise HTTPException(status_code=422, detail="Meter readings cannot be lower than the latest reading")

    reading = Reading(meter_id=meter.id, reading_m3=reading_m3, recorded_at=recorded_at, source=source)
    db.add(reading)
    db.commit()
    db.refresh(reading)
    return reading
