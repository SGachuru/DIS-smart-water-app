from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Account, Customer, Meter, Reading, Tariff
from app.services.time_utils import utc_now


def seed_demo_data(db: Session) -> None:
    if db.scalar(select(Customer.id).limit(1)) is not None:
        return

    customer = Customer(full_name="Demo Customer", email="demo@example.com", phone="+1 555 0100")
    db.add(customer)
    db.flush()
    account = Account(account_number="AC-1001", customer_id=customer.id)
    db.add(account)
    db.flush()
    meter = Meter(serial_number="WM-1001", account_id=account.id)
    db.add(meter)
    db.flush()
    db.add(
        Reading(
            meter_id=meter.id,
            reading_m3=100.0,
            recorded_at=utc_now() - timedelta(days=30),
            source="seed",
        )
    )
    db.add(Tariff(name="Standard", rate_per_m3=1.5, fixed_charge=5.0))
    db.commit()
