import hashlib
import hmac
import secrets
from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Customer, CustomerCredential, CustomerInvite, CustomerSession
from app.services.time_utils import utc_now

PASSWORD_ITERATIONS = 310_000
SESSION_HOURS = 12


def normalize_email(email: str) -> str:
    return email.strip().lower()


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PASSWORD_ITERATIONS)
    return f"pbkdf2_sha256${PASSWORD_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algorithm, iterations, salt_hex, digest_hex = stored_hash.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        digest = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), int(iterations)
        )
        return hmac.compare_digest(digest.hex(), digest_hex)
    except (ValueError, TypeError):
        return False


def issue_customer_invite(db: Session, email: str, expires_in_days: int = 7) -> str:
    normalized_email = normalize_email(email)
    customer = db.scalar(
        select(Customer).where(func.lower(Customer.email) == normalized_email)
    )
    if customer is None:
        raise ValueError("No customer exists with that email address")
    if db.get(CustomerCredential, customer.id) is not None:
        raise ValueError("Customer already has portal access")

    token = secrets.token_urlsafe(32)
    db.add(
        CustomerInvite(
            email=normalized_email,
            token_hash=hash_token(token),
            expires_at=utc_now() + timedelta(days=expires_in_days),
        )
    )
    db.commit()
    return token


def issue_session(db: Session, customer_id: int) -> tuple[str, CustomerSession]:
    token = secrets.token_urlsafe(32)
    session = CustomerSession(
        token_hash=hash_token(token),
        customer_id=customer_id,
        expires_at=utc_now() + timedelta(hours=SESSION_HOURS),
    )
    db.add(session)
    db.commit()
    return token, session
