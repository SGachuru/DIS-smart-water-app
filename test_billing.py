from datetime import datetime, timedelta, timezone

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.models import Account, Base, Bill, Customer, Meter, Reading, Tariff
from app.services.billing import generate_bill
from app.services.mdm import record_reading


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


def setup_account(db: Session) -> tuple[Account, Meter]:
    customer = Customer(full_name="Test Customer")
    db.add(customer)
    db.flush()
    account = Account(account_number="AC-TEST", customer_id=customer.id)
    db.add(account)
    db.flush()
    meter = Meter(serial_number="WM-TEST", account_id=account.id)
    db.add(meter)
    db.add(Tariff(name="Test tariff", rate_per_m3=1.25, fixed_charge=3))
    db.flush()
    return account, meter


def test_generates_bill_from_first_and_latest_readings(db: Session):
    account, meter = setup_account(db)
    start = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=10)
    db.add_all(
        [
            Reading(meter_id=meter.id, reading_m3=20, recorded_at=start),
            Reading(meter_id=meter.id, reading_m3=24, recorded_at=start + timedelta(days=9)),
        ]
    )
    db.commit()

    bill = generate_bill(db, account.id)

    assert bill.previous_reading_m3 == 20
    assert bill.current_reading_m3 == 24
    assert bill.usage_m3 == 4
    assert bill.amount == 8
    assert bill.status == "unpaid"


def test_requires_a_newer_reading_after_previous_bill(db: Session):
    account, meter = setup_account(db)
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    db.add_all(
        [
            Reading(meter_id=meter.id, reading_m3=20, recorded_at=now - timedelta(days=2)),
            Reading(meter_id=meter.id, reading_m3=24, recorded_at=now - timedelta(days=1)),
        ]
    )
    db.commit()
    generate_bill(db, account.id)

    with pytest.raises(HTTPException) as error:
        generate_bill(db, account.id)
    assert error.value.detail == "A newer meter reading is required before billing"


def test_rejects_out_of_order_reading(db: Session):
    _, meter = setup_account(db)
    latest = datetime.now(timezone.utc).replace(tzinfo=None)
    db.add(Reading(meter_id=meter.id, reading_m3=20, recorded_at=latest))
    db.commit()

    with pytest.raises(HTTPException) as error:
        record_reading(db, meter, 21, latest - timedelta(minutes=1), "manual")

    assert error.value.detail == "Reading timestamp cannot be earlier than the latest reading"
