from datetime import timedelta

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Account, Bill, Reading, Tariff
from app.services.tariff_engine import calculate_charge
from app.services.time_utils import utc_now


def generate_bill(db: Session, account_id: int, due_days: int = 14) -> Bill:
    account = db.get(Account, account_id)
    if account is None:
        raise HTTPException(status_code=404, detail="Account not found")
    if account.meter is None:
        raise HTTPException(status_code=400, detail="Account has no registered meter")

    latest_reading = db.scalar(
        select(Reading)
        .where(Reading.meter_id == account.meter.id)
        .order_by(Reading.recorded_at.desc(), Reading.id.desc())
        .limit(1)
    )
    if latest_reading is None:
        raise HTTPException(status_code=400, detail="No meter readings are available")

    previous_bill = db.scalar(
        select(Bill)
        .where(Bill.account_id == account_id)
        .order_by(Bill.issued_at.desc(), Bill.id.desc())
        .limit(1)
    )
    if previous_bill is None:
        first_reading = db.scalar(
            select(Reading)
            .where(Reading.meter_id == account.meter.id)
            .order_by(Reading.recorded_at.asc(), Reading.id.asc())
            .limit(1)
        )
        if first_reading is None or first_reading.id == latest_reading.id:
            raise HTTPException(status_code=400, detail="At least two readings are required for the first bill")
        previous_value = first_reading.reading_m3
    else:
        previous_value = previous_bill.current_reading_m3

    usage = latest_reading.reading_m3 - previous_value
    if usage <= 0:
        raise HTTPException(status_code=400, detail="A newer meter reading is required before billing")

    tariff = db.scalar(
        select(Tariff)
        .where(Tariff.status == "active")
        .order_by(Tariff.id.desc())
        .limit(1)
    )
    if tariff is None:
        raise HTTPException(status_code=400, detail="No active tariff is configured")

    amount = calculate_charge(usage, tariff)
    issued_at = utc_now()
    bill = Bill(
        account_id=account_id,
        previous_reading_m3=previous_value,
        current_reading_m3=latest_reading.reading_m3,
        usage_m3=usage,
        amount=float(amount),
        issued_at=issued_at,
        due_date=issued_at + timedelta(days=due_days),
        status="unpaid",
    )
    db.add(bill)
    db.commit()
    db.refresh(bill)
    return bill
