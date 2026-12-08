import hashlib
import hmac
import os
import secrets
from datetime import timedelta

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AdminSession
from app.services.time_utils import utc_now

SESSION_HOURS = 12
bearer_scheme = HTTPBearer(auto_error=False)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def configured_admin_credentials() -> tuple[str, str]:
    username = os.getenv("ADMIN_USERNAME", "").strip()
    password = os.getenv("ADMIN_PASSWORD", "")
    allow_weak_demo_password = (
        os.getenv("APP_ENV", "").lower() == "development"
        and os.getenv("ALLOW_WEAK_DEMO_PASSWORDS", "").lower() in {"1", "true"}
    )
    minimum_length = 1 if allow_weak_demo_password else 12
    if not username or len(password) < minimum_length:
        raise HTTPException(
            status_code=503,
            detail=f"Admin login is not configured. Set ADMIN_USERNAME and an ADMIN_PASSWORD of at least {minimum_length} characters.",
        )
    return username, password


def authenticate_admin(username: str, password: str) -> str:
    expected_username, expected_password = configured_admin_credentials()
    valid_username = hmac.compare_digest(username.encode("utf-8"), expected_username.encode("utf-8"))
    valid_password = hmac.compare_digest(password.encode("utf-8"), expected_password.encode("utf-8"))
    if not (valid_username and valid_password):
        raise HTTPException(status_code=401, detail="Username or password is incorrect")
    return expected_username


def create_admin_session(db: Session, username: str) -> tuple[str, AdminSession]:
    token = secrets.token_urlsafe(32)
    session = AdminSession(
        token_hash=hash_token(token),
        username=username,
        expires_at=utc_now() + timedelta(hours=SESSION_HOURS),
    )
    db.add(session)
    db.commit()
    return token, session


def require_admin(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> AdminSession:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Admin sign-in required")
    session = db.get(AdminSession, hash_token(credentials.credentials))
    if session is None or session.expires_at <= utc_now():
        raise HTTPException(status_code=401, detail="Admin session expired or invalid")
    return session
