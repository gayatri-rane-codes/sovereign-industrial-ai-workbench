"""Cross-machine alerts endpoint scoped to accessible machines."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_accessible_machine_ids, get_current_user
from app.core.database import get_db
from app.models.identity import User
from app.models.telemetry import AlertSeverity, AlertState
from app.schemas.telemetry import AlertItem
from app.services.telemetry_service import get_alerts

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("", response_model=list[AlertItem])
def list_alerts(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    state: AlertState | None = Query(default=None),
    severity: AlertSeverity | None = Query(default=None),
) -> list[AlertItem]:
    allowed_ids = get_accessible_machine_ids(db, current_user)
    rows = get_alerts(
        db=db,
        state=state,
        severity=severity,
        allowed_machine_ids=allowed_ids,
    )
    return [AlertItem.model_validate(row) for row in rows]
