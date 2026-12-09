"""Machine and machine-scoped telemetry/alert endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_accessible_machine_ids, get_current_user, require_machine_access
from app.core.database import get_db
from app.models.identity import User
from app.models.telemetry import AlertState, Machine
from app.schemas.telemetry import (
    AlertItem,
    MachineDetail,
    MachineSummary,
    TelemetryHistoryResponse,
    TelemetryReadingItem,
)
from app.services.telemetry_service import (
    get_alerts,
    get_history,
    get_latest,
    get_machine_status,
    list_accessible_machines,
)

router = APIRouter(prefix="/machines", tags=["machines"])


@router.get("", response_model=list[MachineSummary])
def list_machines(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> list[MachineSummary]:
    allowed_ids = get_accessible_machine_ids(db, current_user)
    machines = list_accessible_machines(db, allowed_ids)
    return [
        MachineSummary(
            machine_id=m.machine_id,
            display_name=m.display_name,
            machine_type=m.machine_type,
            department=m.department,
            current_scenario=m.current_scenario,
            scenario_start_tick=m.scenario_start_tick,
            current_status=get_machine_status(db, m.machine_id),
        )
        for m in machines
    ]


@router.get("/{machine_id}", response_model=MachineDetail)
def get_machine(
    machine: Annotated[Machine, Depends(require_machine_access("{machine_id}"))],
    db: Annotated[Session, Depends(get_db)],
) -> MachineDetail:
    latest = get_latest(db, machine.machine_id)
    return MachineDetail(
        machine_id=machine.machine_id,
        display_name=machine.display_name,
        machine_type=machine.machine_type,
        department=machine.department,
        current_scenario=machine.current_scenario,
        scenario_start_tick=machine.scenario_start_tick,
        current_status=get_machine_status(db, machine.machine_id),
        created_at=machine.created_at,
        latest_tick=latest.tick if latest else None,
        latest_timestamp=latest.timestamp if latest else None,
    )


@router.get("/{machine_id}/telemetry/latest", response_model=TelemetryReadingItem)
def get_machine_latest_telemetry(
    machine: Annotated[Machine, Depends(require_machine_access("{machine_id}"))],
    db: Annotated[Session, Depends(get_db)],
) -> TelemetryReadingItem:
    latest = get_latest(db, machine.machine_id)
    if latest is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No telemetry readings found for {machine.machine_id}",
        )
    return TelemetryReadingItem.model_validate(latest)


@router.get("/{machine_id}/telemetry/history", response_model=TelemetryHistoryResponse)
def get_machine_telemetry_history(
    machine: Annotated[Machine, Depends(require_machine_access("{machine_id}"))],
    db: Annotated[Session, Depends(get_db)],
    from_tick: int | None = Query(default=None, ge=0),
    to_tick: int | None = Query(default=None, ge=0),
    limit: int = Query(default=200, ge=1),
) -> TelemetryHistoryResponse:
    if limit > 1000:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="limit must not exceed 1000",
        )
    rows = get_history(
        db=db,
        machine_id=machine.machine_id,
        from_tick=from_tick,
        to_tick=to_tick,
        limit=limit,
    )
    items = [TelemetryReadingItem.model_validate(row) for row in rows]
    return TelemetryHistoryResponse(
        machine_id=machine.machine_id,
        from_tick=from_tick,
        to_tick=to_tick,
        limit=limit,
        count=len(items),
        items=items,
    )


@router.get("/{machine_id}/alerts", response_model=list[AlertItem])
def get_machine_alerts(
    machine: Annotated[Machine, Depends(require_machine_access("{machine_id}"))],
    db: Annotated[Session, Depends(get_db)],
    state: AlertState | None = Query(default=None),
) -> list[AlertItem]:
    rows = get_alerts(db=db, machine_id=machine.machine_id, state=state)
    return [AlertItem.model_validate(row) for row in rows]
