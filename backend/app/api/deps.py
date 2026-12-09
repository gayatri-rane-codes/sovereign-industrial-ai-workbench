from collections.abc import Callable
from typing import Annotated
import uuid

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decode_access_token
from app.models.identity import AuditEventType, User, UserRole
from app.models.telemetry import Machine, UserMachineAccess
from app.services.audit import append_audit_log

bearer_scheme = HTTPBearer(auto_error=False)

ROLE_RANK: dict[UserRole, int] = {
    UserRole.VIEWER: 1,
    UserRole.ENGINEER: 2,
    UserRole.ADMIN: 3,
}


def get_client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


def get_current_user(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: Annotated[Session, Depends(get_db)],
) -> User:
    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing bearer token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = decode_access_token(credentials.credentials)
    try:
        user_id = uuid.UUID(str(payload["sub"]))
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token subject",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    user = db.execute(select(User).where(User.id == user_id)).scalar_one_or_none()
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User is inactive or not found",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def require_role(*allowed_roles: UserRole) -> Callable[[Request, User, Session], User]:
    if not allowed_roles:
        raise ValueError("require_role requires at least one role")

    min_required_rank = min(ROLE_RANK[role] for role in allowed_roles)

    def _dependency(
        request: Request,
        current_user: Annotated[User, Depends(get_current_user)],
        db: Annotated[Session, Depends(get_db)],
    ) -> User:
        user_rank = ROLE_RANK[current_user.role]
        if user_rank < min_required_rank:
            append_audit_log(
                db,
                AuditEventType.ACCESS_DENIED,
                user_id=current_user.id,
                username=current_user.username,
                role=current_user.role.value,
                resource=str(request.url.path),
                details={
                    "method": request.method,
                    "required_roles": [r.value for r in allowed_roles],
                },
                client_ip=get_client_ip(request),
            )
            db.commit()
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )
        return current_user

    return _dependency


def get_accessible_machine_ids(db: Session, user: User) -> list[str]:
    if user.role == UserRole.ADMIN:
        rows = db.execute(select(Machine.machine_id).order_by(Machine.machine_id.asc())).scalars().all()
        return list(rows)

    stmt = (
        select(UserMachineAccess.machine_id)
        .where(UserMachineAccess.user_id == user.id)
        .order_by(UserMachineAccess.machine_id.asc())
    )
    return list(db.execute(stmt).scalars().all())


def require_machine_access(machine_id: str) -> Callable[[Request, User, Session], Machine]:
    def _dependency(
        request: Request,
        current_user: Annotated[User, Depends(get_current_user)],
        db: Annotated[Session, Depends(get_db)],
    ) -> Machine:
        machine = db.execute(select(Machine).where(Machine.machine_id == machine_id)).scalar_one_or_none()
        if machine is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Machine {machine_id!r} not found",
            )

        if current_user.role == UserRole.ADMIN:
            return machine

        assigned = db.execute(
            select(UserMachineAccess.id).where(
                UserMachineAccess.user_id == current_user.id,
                UserMachineAccess.machine_id == machine_id,
            )
        ).scalar_one_or_none()
        if assigned is None:
            append_audit_log(
                db,
                AuditEventType.ACCESS_DENIED,
                user_id=current_user.id,
                username=current_user.username,
                role=current_user.role.value,
                resource=str(request.url.path),
                details={
                    "method": request.method,
                    "machine_id": machine_id,
                },
                client_ip=get_client_ip(request),
            )
            db.commit()
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"No access to machine {machine_id!r}",
            )

        return machine

    return _dependency
