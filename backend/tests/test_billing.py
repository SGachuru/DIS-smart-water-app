from datetime import datetime, timedelta, timezone

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.models import Account, Base, Bill, Customer, Meter, Reading, Tariff, TariffBlock
from app.services.billing import generate_bill
from app.services.mdm import record_reading
from app.services.tariff_engine import calculate_charge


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


def test_accepts_valid_late_reading_and_deduplicates(db: Session):
    _, meter = setup_account(db)
    latest = datetime.now(timezone.utc).replace(tzinfo=None)
    db.add_all(
        [
            Reading(meter_id=meter.id, reading_m3=10, recorded_at=latest - timedelta(minutes=2)),
            Reading(meter_id=meter.id, reading_m3=20, recorded_at=latest),
        ]
    )
    db.commit()

    recorded_at = latest - timedelta(minutes=1)
    reading = record_reading(db, meter, 15, recorded_at, "mqtt")
    duplicate = record_reading(db, meter, 15, recorded_at, "mqtt")
    assert duplicate.id == reading.id


def test_rejects_late_reading_that_breaks_register_order(db: Session):
    _, meter = setup_account(db)
    latest = datetime.now(timezone.utc).replace(tzinfo=None)
    db.add_all(
        [
            Reading(meter_id=meter.id, reading_m3=10, recorded_at=latest - timedelta(minutes=2)),
            Reading(meter_id=meter.id, reading_m3=20, recorded_at=latest),
        ]
    )
    db.commit()

    with pytest.raises(HTTPException) as error:
        record_reading(db, meter, 21, latest - timedelta(minutes=1), "mqtt")

    assert error.value.detail == "Meter register cannot exceed a later reading"


def test_calculates_progressive_tariff_blocks(db: Session):
    tariff = Tariff(
        name="Progressive",
        rate_per_m3=0,
        fixed_charge=5,
        blocks=[
            TariffBlock(position=0, up_to_m3=6, rate_per_m3=1),
            TariffBlock(position=1, up_to_m3=20, rate_per_m3=2),
            TariffBlock(position=2, up_to_m3=None, rate_per_m3=3),
        ],
    )

    assert calculate_charge(25, tariff) == 54
