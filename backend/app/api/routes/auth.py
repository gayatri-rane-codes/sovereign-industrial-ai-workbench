from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_client_ip, get_current_user
from app.core.database import get_db
from app.core.security import create_access_token, verify_password
from app.models.identity import AuditEventType, User
from app.schemas.identity import LoginRequest, TokenResponse, UserSummary
from app.services.audit import append_audit_log
from app.services.rate_limit import login_rate_limiter

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
def login(
    payload: LoginRequest,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
) -> TokenResponse:
    client_ip = get_client_ip(request)
    if login_rate_limiter.is_locked(payload.username, client_ip):
        append_audit_log(
            db,
            AuditEventType.LOGIN_FAILURE,
            username=payload.username,
            resource="/api/v1/auth/login",
            details={"reason": "rate_limited"},
            client_ip=client_ip,
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many failed login attempts. Try again later.",
        )

    user = db.execute(select(User).where(User.username == payload.username)).scalar_one_or_none()
    if user is None or not verify_password(payload.password, user.password_hash):
        login_rate_limiter.record_failure(payload.username, client_ip)
        append_audit_log(
            db,
            AuditEventType.LOGIN_FAILURE,
            user_id=user.id if user else None,
            username=payload.username,
            role=user.role.value if user else None,
            resource="/api/v1/auth/login",
            details={"reason": "invalid_credentials"},
            client_ip=client_ip,
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )

    if not user.is_active:
        append_audit_log(
            db,
            AuditEventType.LOGIN_FAILURE,
            user_id=user.id,
            username=user.username,
            role=user.role.value,
            resource="/api/v1/auth/login",
            details={"reason": "inactive_user"},
            client_ip=client_ip,
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive",
        )

    login_rate_limiter.clear(user.username, client_ip)
    user.last_login_at = datetime.now(timezone.utc)
    append_audit_log(
        db,
        AuditEventType.LOGIN_SUCCESS,
        user_id=user.id,
        username=user.username,
        role=user.role.value,
        resource="/api/v1/auth/login",
        client_ip=client_ip,
    )
    db.commit()
    db.refresh(user)

    token = create_access_token(subject=str(user.id), role=user.role.value)
    return TokenResponse(access_token=token, user=UserSummary.model_validate(user))


@router.get("/me", response_model=UserSummary)
def me(current_user: Annotated[User, Depends(get_current_user)]) -> UserSummary:
    return UserSummary.model_validate(current_user)
