from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Tariff
from app.schemas import TariffCreate, TariffRead

router = APIRouter(prefix="/tariffs", tags=["tariffs"])


@router.get("", response_model=list[TariffRead])
def list_tariffs(db: Session = Depends(get_db)):
    return list(db.scalars(select(Tariff).order_by(Tariff.id)))


@router.post("", response_model=TariffRead, status_code=status.HTTP_201_CREATED)
def create_tariff(payload: TariffCreate, db: Session = Depends(get_db)):
    tariff = Tariff(**payload.model_dump())
    db.add(tariff)
    db.commit()
    db.refresh(tariff)
    return tariff
