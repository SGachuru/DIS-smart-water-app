from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    Account,
    Bill,
    Customer,
    CustomerCredential,
    CustomerInvite,
    CustomerSession,
    Meter,
    Payment,
    Reading,
)
from app.schemas import (
    CustomerPortalLogin,
    CustomerPortalOverview,
    CustomerPortalSession,
    CustomerPortalSetup,
)
from app.services.customer_auth import (
    hash_password,
    hash_token,
    issue_session,
    normalize_email,
    verify_password,
)
from app.services.time_utils import utc_now

router = APIRouter(prefix="/customer-portal", tags=["customer portal"])
bearer_scheme = HTTPBearer(auto_error=False)


def authenticated_customer(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> tuple[Customer, CustomerSession]:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Customer sign-in required")
    session = db.get(CustomerSession, hash_token(credentials.credentials))
    if session is None or session.expires_at <= utc_now():
        raise HTTPException(status_code=401, detail="Customer session expired or invalid")
    customer = db.get(Customer, session.customer_id)
    if customer is None:
        raise HTTPException(status_code=401, detail="Customer session expired or invalid")
    return customer, session


@router.post("/setup", response_model=CustomerPortalSession)
def setup_customer_portal(payload: CustomerPortalSetup, db: Session = Depends(get_db)):
    invite = db.scalar(
        select(CustomerInvite).where(
            CustomerInvite.token_hash == hash_token(payload.activation_code),
            CustomerInvite.used_at.is_(None),
            CustomerInvite.expires_at > utc_now(),
        )
    )
    if invite is None:
        raise HTTPException(status_code=400, detail="Activation code is invalid or expired")

    customer = db.scalar(
        select(Customer).where(func.lower(Customer.email) == invite.email.lower())
    )
    if customer is None or db.get(CustomerCredential, customer.id) is not None:
        raise HTTPException(status_code=400, detail="Activation code is invalid or expired")

    invite.used_at = utc_now()
    db.add(CustomerCredential(customer_id=customer.id, password_hash=hash_password(payload.password)))
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Portal access has already been activated")

    token, session = issue_session(db, customer.id)
    return CustomerPortalSession(access_token=token, expires_at=session.expires_at)


@router.post("/login", response_model=CustomerPortalSession)
def login_customer(payload: CustomerPortalLogin, db: Session = Depends(get_db)):
    email = normalize_email(payload.email)
    customer = db.scalar(select(Customer).where(func.lower(Customer.email) == email))
    credential = db.get(CustomerCredential, customer.id) if customer else None
    if credential is None or not verify_password(payload.password, credential.password_hash):
        raise HTTPException(status_code=401, detail="Email or password is incorrect")

    token, session = issue_session(db, customer.id)
    return CustomerPortalSession(access_token=token, expires_at=session.expires_at)


@router.post("/logout", status_code=204)
def logout_customer(
    context: tuple[Customer, CustomerSession] = Depends(authenticated_customer),
    db: Session = Depends(get_db),
):
    _, session = context
    db.delete(session)
    db.commit()
    return None


@router.get("/overview", response_model=CustomerPortalOverview)
def get_customer_overview(
    context: tuple[Customer, CustomerSession] = Depends(authenticated_customer),
    db: Session = Depends(get_db),
):
    customer, _ = context
    accounts = list(
        db.scalars(select(Account).where(Account.customer_id == customer.id).order_by(Account.id))
    )
    account_ids = [account.id for account in accounts]
    bills = list(
        db.scalars(
            select(Bill).where(Bill.account_id.in_(account_ids)).order_by(Bill.issued_at.desc(), Bill.id.desc())
        )
    ) if account_ids else []
    bill_ids = [bill.id for bill in bills]
    payments = list(
        db.scalars(
            select(Payment).where(Payment.bill_id.in_(bill_ids)).order_by(Payment.recorded_at.desc())
        )
    ) if bill_ids else []

    paid_by_bill: dict[int, float] = {}
    for payment in payments:
        paid_by_bill[payment.bill_id] = paid_by_bill.get(payment.bill_id, 0) + float(payment.amount)

    meters = list(db.scalars(select(Meter).where(Meter.account_id.in_(account_ids)))) if account_ids else []
    meters_by_account = {meter.account_id: meter for meter in meters}
    readings = (
        list(
            db.scalars(
                select(Reading)
                .where(Reading.meter_id.in_([meter.id for meter in meters]))
                .order_by(Reading.recorded_at.desc(), Reading.id.desc())
                .limit(100)
            )
        )
        if meters else []
    )
    latest_by_meter: dict[int, Reading] = {}
    for reading in readings:
        latest_by_meter.setdefault(reading.meter_id, reading)

    bills_by_account: dict[int, float] = {}
    for bill in bills:
        bills_by_account[bill.account_id] = bills_by_account.get(bill.account_id, 0) + float(bill.amount)
    payments_by_account: dict[int, float] = {}
    if bill_ids:
        payment_totals = db.execute(
            select(Bill.account_id, func.coalesce(func.sum(Payment.amount), 0))
            .join(Payment, Payment.bill_id == Bill.id)
            .where(Bill.account_id.in_(account_ids))
            .group_by(Bill.account_id)
        )
        payments_by_account = {account_id: float(amount) for account_id, amount in payment_totals}
    account_number_by_id = {account.id: account.account_number for account in accounts}
    portal_readings = [
        {
            "account_number": account_number_by_id[meter.account_id],
            "meter_serial_number": meter.serial_number,
            "reading_m3": reading.reading_m3,
            "recorded_at": reading.recorded_at,
            "source": reading.source,
        }
        for meter in meters
        for reading in readings
        if reading.meter_id == meter.id
    ]

    return {
        "customer": {"full_name": customer.full_name, "email": customer.email},
        "accounts": [
            {
                "id": account.id,
                "account_number": account.account_number,
                "status": account.status,
                "balance": round(max(bills_by_account.get(account.id, 0) - payments_by_account.get(account.id, 0), 0), 2),
                "meter_serial_number": meters_by_account[account.id].serial_number
                if account.id in meters_by_account else None,
                "latest_reading_m3": latest_by_meter[meters_by_account[account.id].id].reading_m3
                if account.id in meters_by_account and meters_by_account[account.id].id in latest_by_meter else None,
                "latest_reading_at": latest_by_meter[meters_by_account[account.id].id].recorded_at
                if account.id in meters_by_account and meters_by_account[account.id].id in latest_by_meter else None,
            }
            for account in accounts
        ],
        "bills": [
            {
                "id": bill.id,
                "account_id": bill.account_id,
                "previous_reading_m3": bill.previous_reading_m3,
                "current_reading_m3": bill.current_reading_m3,
                "usage_m3": bill.usage_m3,
                "amount": bill.amount,
                "balance": round(max(float(bill.amount) - paid_by_bill.get(bill.id, 0), 0), 2),
                "issued_at": bill.issued_at,
                "due_date": bill.due_date,
                "status": bill.status,
            }
            for bill in bills
        ],
        "readings": portal_readings,
        "payments": [
            {
                "reference": payment.reference,
                "bill_id": payment.bill_id,
                "amount": payment.amount,
                "channel": payment.channel,
                "recorded_at": payment.recorded_at,
            }
            for payment in payments
        ],
    }
