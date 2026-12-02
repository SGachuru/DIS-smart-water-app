from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Bill
from app.schemas import BillGenerate, BillRead
from app.services.billing import generate_bill

router = APIRouter(prefix="/bills", tags=["bills"])


@router.get("", response_model=list[BillRead])
def list_bills(db: Session = Depends(get_db)):
    return list(db.scalars(select(Bill).order_by(Bill.issued_at.desc(), Bill.id.desc())))


@router.post("/generate", response_model=BillRead, status_code=status.HTTP_201_CREATED)
def create_bill(payload: BillGenerate, db: Session = Depends(get_db)):
    return generate_bill(db, payload.account_id, payload.due_days)
