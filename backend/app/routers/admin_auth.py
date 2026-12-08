from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AdminSession
from app.schemas import AdminLogin, AdminSessionResponse
from app.services.admin_auth import authenticate_admin, create_admin_session, require_admin

router = APIRouter(prefix="/admin-auth", tags=["admin authentication"])


@router.post("/login", response_model=AdminSessionResponse)
def login_admin(payload: AdminLogin, db: Session = Depends(get_db)):
    username = authenticate_admin(payload.username, payload.password)
    token, session = create_admin_session(db, username)
    return AdminSessionResponse(access_token=token, expires_at=session.expires_at)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout_admin(
    session: AdminSession = Depends(require_admin),
    db: Session = Depends(get_db),
):
    db.delete(session)
    db.commit()
    return None
