from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Account, Meter
from app.schemas import MeterCreate, MeterRead

router = APIRouter(prefix="/meters", tags=["meters"])


@router.get("", response_model=list[MeterRead])
def list_meters(db: Session = Depends(get_db)):
    return list(db.scalars(select(Meter).order_by(Meter.id)))


@router.post("", response_model=MeterRead, status_code=status.HTTP_201_CREATED)
def create_meter(payload: MeterCreate, db: Session = Depends(get_db)):
    if db.get(Account, payload.account_id) is None:
        raise HTTPException(status_code=404, detail="Account not found")
    meter = Meter(**payload.model_dump())
    db.add(meter)
    db.commit()
    db.refresh(meter)
    return meter
