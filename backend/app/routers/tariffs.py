from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Tariff, TariffBlock
from app.schemas import TariffCreate, TariffRead

router = APIRouter(prefix="/tariffs", tags=["tariffs"])


@router.get("", response_model=list[TariffRead])
def list_tariffs(
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    statement = select(Tariff).order_by(Tariff.id).offset(offset).limit(limit)
    return list(db.scalars(statement))


@router.post("", response_model=TariffRead, status_code=status.HTTP_201_CREATED)
def create_tariff(payload: TariffCreate, db: Session = Depends(get_db)):
    tariff_data = payload.model_dump(exclude={"blocks"})
    tariff = Tariff(**tariff_data)
    tariff.blocks = [
        TariffBlock(position=position, **block.model_dump())
        for position, block in enumerate(payload.blocks)
    ]
    db.add(tariff)
    db.commit()
    db.refresh(tariff)
    return tariff
