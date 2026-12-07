import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_client_ip, require_role
from app.core.database import get_db
from app.core.security import hash_password
from app.models.identity import AuditEventType, User, UserRole
from app.schemas.identity import UserCreateRequest, UserSummary, UserUpdateRequest
from app.services.audit import append_audit_log

router = APIRouter(prefix="/users", tags=["users"])
admin_only = Depends(require_role(UserRole.ADMIN))


@router.post("", response_model=UserSummary, status_code=status.HTTP_201_CREATED, dependencies=[admin_only])
def create_user(
    payload: UserCreateRequest,
    request: Request,
    actor: Annotated[User, Depends(require_role(UserRole.ADMIN))],
    db: Annotated[Session, Depends(get_db)],
) -> UserSummary:
    existing = db.execute(select(User).where(User.username == payload.username)).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Username already exists",
        )

    try:
        pw_hash = hash_password(payload.password)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc

    new_user = User(
        username=payload.username,
        full_name=payload.full_name,
        role=payload.role,
        password_hash=pw_hash,
        is_active=True,
    )
    db.add(new_user)
    db.flush()

    append_audit_log(
        db,
        AuditEventType.USER_CREATED,
        user_id=actor.id,
        username=actor.username,
        role=actor.role.value,
        resource=f"/api/v1/users/{new_user.id}",
        details={
            "target_user_id": str(new_user.id),
            "target_username": new_user.username,
            "role": new_user.role.value,
        },
        client_ip=get_client_ip(request),
    )
    db.commit()
    db.refresh(new_user)
    return UserSummary.model_validate(new_user)


@router.get("", response_model=list[UserSummary], dependencies=[admin_only])
def list_users(db: Annotated[Session, Depends(get_db)]) -> list[UserSummary]:
    users = db.execute(select(User).order_by(User.created_at.asc())).scalars().all()
    return [UserSummary.model_validate(u) for u in users]


@router.patch("/{user_id}", response_model=UserSummary, dependencies=[admin_only])
def update_user(
    user_id: uuid.UUID,
    payload: UserUpdateRequest,
    request: Request,
    actor: Annotated[User, Depends(require_role(UserRole.ADMIN))],
    db: Annotated[Session, Depends(get_db)],
) -> UserSummary:
    target = db.execute(select(User).where(User.id == user_id)).scalar_one_or_none()
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    changes: dict[str, dict[str, object]] = {}
    if payload.role is not None and payload.role != target.role:
        changes["role"] = {"from": target.role.value, "to": payload.role.value}
        target.role = payload.role
    if payload.is_active is not None and payload.is_active != target.is_active:
        changes["is_active"] = {"from": target.is_active, "to": payload.is_active}
        target.is_active = payload.is_active

    if changes:
        append_audit_log(
            db,
            AuditEventType.USER_UPDATED,
            user_id=actor.id,
            username=actor.username,
            role=actor.role.value,
            resource=f"/api/v1/users/{target.id}",
            details={
                "target_user_id": str(target.id),
                "target_username": target.username,
                "changes": changes,
            },
            client_ip=get_client_ip(request),
        )

    db.commit()
    db.refresh(target)
    return UserSummary.model_validate(target)
