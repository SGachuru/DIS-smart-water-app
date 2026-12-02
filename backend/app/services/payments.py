from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Bill, LedgerEntry, Payment
from app.schemas import PaymentCreate


def record_cash_payment(db: Session, payload: PaymentCreate) -> Payment:
    amount = float(payload.amount)
    existing = db.scalar(select(Payment).where(Payment.idempotency_key == payload.idempotency_key))
    if existing is not None:
        if (
            existing.bill_id == payload.bill_id
            and existing.amount == amount
            and existing.channel == payload.channel
            and existing.reference == payload.reference
        ):
            return existing
        raise HTTPException(status_code=409, detail="Idempotency key was already used for a different payment")

    duplicate_reference = db.scalar(select(Payment.id).where(Payment.reference == payload.reference))
    if duplicate_reference is not None:
        raise HTTPException(status_code=409, detail="Payment reference already exists")

    bill = db.get(Bill, payload.bill_id)
    if bill is None:
        raise HTTPException(status_code=404, detail="Bill not found")

    payments_received = db.scalar(
        select(func.coalesce(func.sum(Payment.amount), 0)).where(Payment.bill_id == bill.id)
    )
    remaining = round(bill.amount - float(payments_received), 2)
    if remaining <= 0:
        raise HTTPException(status_code=409, detail="Bill is already fully paid")
    if amount > remaining:
        raise HTTPException(status_code=422, detail="Payment cannot exceed the remaining bill balance")

    payment = Payment(
        bill_id=bill.id,
        amount=amount,
        channel=payload.channel,
        reference=payload.reference,
        idempotency_key=payload.idempotency_key,
    )
    db.add(payment)
    db.flush()
    db.add(
        LedgerEntry(
            account_id=bill.account_id,
            payment_id=payment.id,
            entry_type="payment",
            amount=payment.amount,
            reference=payment.reference,
        )
    )
    if round(remaining - amount, 2) <= 0:
        bill.status = "paid"
    db.commit()
    db.refresh(payment)
    return payment
