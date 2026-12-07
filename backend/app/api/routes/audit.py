from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import require_role
from app.core.database import get_db
from app.models.identity import AuditEventType, AuditLog, UserRole
from app.schemas.identity import AuditLogItem, AuditLogPage, AuditVerifyResponse
from app.services.audit import verify_audit_chain

router = APIRouter(prefix="/audit", tags=["audit"])
admin_only = Depends(require_role(UserRole.ADMIN))


@router.get("", response_model=AuditLogPage, dependencies=[admin_only])
def list_audit_logs(
    db: Annotated[Session, Depends(get_db)],
    user: str | None = Query(default=None),
    event_type: AuditEventType | None = Query(default=None),
    start_date: datetime | None = Query(default=None),
    end_date: datetime | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> AuditLogPage:
    conditions = []
    if user:
        conditions.append(AuditLog.username == user)
    if event_type is not None:
        conditions.append(AuditLog.event_type == event_type)
    if start_date is not None:
        conditions.append(AuditLog.timestamp >= start_date)
    if end_date is not None:
        conditions.append(AuditLog.timestamp <= end_date)

    count_stmt = select(func.count()).select_from(AuditLog)
    data_stmt = select(AuditLog).order_by(AuditLog.id.desc())
    if conditions:
        count_stmt = count_stmt.where(*conditions)
        data_stmt = data_stmt.where(*conditions)

    total = db.execute(count_stmt).scalar_one()
    rows = db.execute(data_stmt.limit(limit).offset(offset)).scalars().all()
    return AuditLogPage(
        items=[AuditLogItem.model_validate(r) for r in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/verify", response_model=AuditVerifyResponse, dependencies=[admin_only])
def verify_audit(db: Annotated[Session, Depends(get_db)]) -> AuditVerifyResponse:
    valid, checked_count, first_invalid_id, reason = verify_audit_chain(db)
    return AuditVerifyResponse(
        valid=valid,
        checked_count=checked_count,
        first_invalid_id=first_invalid_id,
        reason=reason,
    )
