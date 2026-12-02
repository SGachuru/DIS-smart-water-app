from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Account, Bill, Customer, Payment
from app.schemas import AccountBalanceRead, AccountCreate, AccountRead

router = APIRouter(prefix="/accounts", tags=["accounts"])


@router.get("", response_model=list[AccountRead])
def list_accounts(
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    statement = select(Account).order_by(Account.id).offset(offset).limit(limit)
    return list(db.scalars(statement))


@router.post("", response_model=AccountRead, status_code=status.HTTP_201_CREATED)
def create_account(payload: AccountCreate, db: Session = Depends(get_db)):
    if db.get(Customer, payload.customer_id) is None:
        raise HTTPException(status_code=404, detail="Customer not found")
    account = Account(**payload.model_dump())
    db.add(account)
    db.commit()
    db.refresh(account)
    return account


@router.get("/{account_id}/balance", response_model=AccountBalanceRead)
def get_account_balance(account_id: int, db: Session = Depends(get_db)):
    if db.get(Account, account_id) is None:
        raise HTTPException(status_code=404, detail="Account not found")

    billed = db.scalar(
        select(func.coalesce(func.sum(Bill.amount), 0)).where(Bill.account_id == account_id)
    )
    paid = db.scalar(
        select(func.coalesce(func.sum(Payment.amount), 0))
        .join(Bill, Payment.bill_id == Bill.id)
        .where(Bill.account_id == account_id)
    )
    return AccountBalanceRead(account_id=account_id, balance=round(max(float(billed) - float(paid), 0), 2))
