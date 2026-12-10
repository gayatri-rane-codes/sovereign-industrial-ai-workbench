"""Machine-scoped telemetry, alert, scenario, event, log, maintenance, and health endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.core.database import get_db
from app.models.identity import AuditEventType, User, UserRole
from app.models.telemetry import AlertState, ErrorLogLevel
from app.schemas.telemetry import (
    AlertItem,
    ErrorLogItem,
    MachineEventItem,
    MachineHealthResponse,
    MachineItem,
    MaintenanceHistoryItem,
    ScenarioActionResponse,
    ScenarioInjectRequest,
    TelemetryHistoryResponse,
    TelemetryReadingItem,
)
from app.services.audit import append_audit_log
from app.services.health_service import compute_machine_health
from app.services.telemetry_service import (
    get_alerts,
    get_history,
    get_latest,
    get_machine_or_none,
    inject_scenario,
    list_accessible_machines,
    list_machine_error_logs,
    list_machine_events,
    list_machine_maintenance,
    reset_scenario,
    user_can_access_machine,
)

router = APIRouter(prefix="/machines", tags=["machines"])


def _client_ip(request: Request) -> str | None:
    return None if request.client is None else request.client.host


def _authorize_machine(db: Session, user: User, machine_id: str, request: Request):
    machine = get_machine_or_none(db, machine_id)
    if machine is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Machine '{machine_id}' not found")
    if not user_can_access_machine(db, user, machine_id):
        append_audit_log(
            db,
            AuditEventType.ACCESS_DENIED,
            user_id=user.id,
            username=user.username,
            role=user.role.value,
            resource=f"/api/v1/machines/{machine_id}",
            ip_address=_client_ip(request),
            details={"reason": "machine_not_assigned", "machine_id": machine_id},
        )
        db.commit()
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=f"Access denied for machine '{machine_id}'")
    return machine


def _require_operator_role(user: User) -> None:
    if user.role not in {UserRole.ENGINEER, UserRole.ADMIN}:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient role permissions for scenario fault injection")


def _validate_page_bounds(offset: int, limit: int, max_limit: int) -> None:
    if offset < 0:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="offset must be greater than or equal to 0")
    if limit < 1 or limit > max_limit:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=f"limit must be between 1 and {max_limit}")


@router.get("", response_model=list[MachineItem])
def list_machines(db: Annotated[Session, Depends(get_db)], current_user: Annotated[User, Depends(get_current_user)]) -> list[MachineItem]:
    return [MachineItem.model_validate(r) for r in list_accessible_machines(db, current_user)]


@router.get("/{machine_id}", response_model=MachineItem)
def get_machine(machine_id: str, request: Request, db: Annotated[Session, Depends(get_db)], current_user: Annotated[User, Depends(get_current_user)]) -> MachineItem:
    return MachineItem.model_validate(_authorize_machine(db, current_user, machine_id, request))


@router.get("/{machine_id}/telemetry/latest", response_model=TelemetryReadingItem | None)
def get_machine_telemetry_latest(machine_id: str, request: Request, db: Annotated[Session, Depends(get_db)], current_user: Annotated[User, Depends(get_current_user)]) -> TelemetryReadingItem | None:
    machine = _authorize_machine(db, current_user, machine_id, request)
    reading = get_latest(db, machine.machine_id)
    return None if reading is None else TelemetryReadingItem.model_validate(reading)


@router.get("/{machine_id}/telemetry/history", response_model=TelemetryHistoryResponse)
def get_machine_telemetry_history(machine_id: str, request: Request, db: Annotated[Session, Depends(get_db)], current_user: Annotated[User, Depends(get_current_user)], from_tick: int | None = Query(default=None), to_tick: int | None = Query(default=None), limit: int = Query(default=100)) -> TelemetryHistoryResponse:
    machine = _authorize_machine(db, current_user, machine_id, request)
    if limit > 1000:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="limit must not exceed 1000")
    rows = get_history(db=db, machine_id=machine.machine_id, from_tick=from_tick, to_tick=to_tick, limit=limit)
    items = [TelemetryReadingItem.model_validate(row) for row in rows]
    return TelemetryHistoryResponse(machine_id=machine.machine_id, from_tick=from_tick, to_tick=to_tick, limit=limit, count=len(items), items=items)


@router.get("/{machine_id}/alerts", response_model=list[AlertItem])
def get_machine_alerts(machine_id: str, request: Request, db: Annotated[Session, Depends(get_db)], current_user: Annotated[User, Depends(get_current_user)], state: AlertState | None = Query(default=None)) -> list[AlertItem]:
    machine = _authorize_machine(db, current_user, machine_id, request)
    return [AlertItem.model_validate(row) for row in get_alerts(db=db, machine_id=machine.machine_id, state=state)]


@router.post("/{machine_id}/scenario", response_model=ScenarioActionResponse)
def post_machine_scenario(machine_id: str, payload: ScenarioInjectRequest, request: Request, db: Annotated[Session, Depends(get_db)], current_user: Annotated[User, Depends(get_current_user)]) -> ScenarioActionResponse:
    _authorize_machine(db, current_user, machine_id, request)
    _require_operator_role(current_user)
    machine, event = inject_scenario(db, machine_id, payload.scenario, current_user.username)
    append_audit_log(
        db,
        AuditEventType.SYSTEM_CONFIG_CHANGED,
        user_id=current_user.id,
        username=current_user.username,
        role=current_user.role.value,
        resource=f"/api/v1/machines/{machine_id}/scenario",
        ip_address=_client_ip(request),
        details={"action": "scenario_injected", "machine_id": machine_id, "scenario": payload.scenario.value, "scenario_start_tick": machine.scenario_start_tick},
    )
    db.commit()
    return ScenarioActionResponse(machine_id=machine.machine_id, current_scenario=machine.current_scenario, scenario_start_tick=machine.scenario_start_tick, event_id=event.id, event_type=event.event_type)


@router.post("/{machine_id}/scenario/reset", response_model=ScenarioActionResponse)
def post_machine_scenario_reset(machine_id: str, request: Request, db: Annotated[Session, Depends(get_db)], current_user: Annotated[User, Depends(get_current_user)]) -> ScenarioActionResponse:
    _authorize_machine(db, current_user, machine_id, request)
    _require_operator_role(current_user)
    machine, event = reset_scenario(db, machine_id, current_user.username)
    append_audit_log(
        db,
        AuditEventType.SYSTEM_CONFIG_CHANGED,
        user_id=current_user.id,
        username=current_user.username,
        role=current_user.role.value,
        resource=f"/api/v1/machines/{machine_id}/scenario/reset",
        ip_address=_client_ip(request),
        details={"action": "scenario_cleared", "machine_id": machine_id, "scenario": machine.current_scenario.value, "scenario_start_tick": machine.scenario_start_tick},
    )
    db.commit()
    return ScenarioActionResponse(machine_id=machine.machine_id, current_scenario=machine.current_scenario, scenario_start_tick=machine.scenario_start_tick, event_id=event.id, event_type=event.event_type)


@router.get("/{machine_id}/events", response_model=list[MachineEventItem])
def get_machine_events(machine_id: str, request: Request, db: Annotated[Session, Depends(get_db)], current_user: Annotated[User, Depends(get_current_user)], offset: int = Query(default=0), limit: int = Query(default=100)) -> list[MachineEventItem]:
    machine = _authorize_machine(db, current_user, machine_id, request)
    _validate_page_bounds(offset, limit, max_limit=500)
    return [MachineEventItem.model_validate(r) for r in list_machine_events(db, machine.machine_id, offset=offset, limit=limit)]


@router.get("/{machine_id}/error-logs", response_model=list[ErrorLogItem])
def get_machine_error_logs(machine_id: str, request: Request, db: Annotated[Session, Depends(get_db)], current_user: Annotated[User, Depends(get_current_user)], level: ErrorLogLevel | None = Query(default=None), offset: int = Query(default=0), limit: int = Query(default=100)) -> list[ErrorLogItem]:
    machine = _authorize_machine(db, current_user, machine_id, request)
    _validate_page_bounds(offset, limit, max_limit=500)
    return [ErrorLogItem.model_validate(r) for r in list_machine_error_logs(db, machine.machine_id, level=level, offset=offset, limit=limit)]


@router.get("/{machine_id}/maintenance", response_model=list[MaintenanceHistoryItem])
def get_machine_maintenance(machine_id: str, request: Request, db: Annotated[Session, Depends(get_db)], current_user: Annotated[User, Depends(get_current_user)], offset: int = Query(default=0), limit: int = Query(default=100)) -> list[MaintenanceHistoryItem]:
    machine = _authorize_machine(db, current_user, machine_id, request)
    _validate_page_bounds(offset, limit, max_limit=500)
    return [MaintenanceHistoryItem.model_validate(r) for r in list_machine_maintenance(db, machine.machine_id, offset=offset, limit=limit)]


@router.get("/{machine_id}/health", response_model=MachineHealthResponse)
def get_machine_health(machine_id: str, request: Request, db: Annotated[Session, Depends(get_db)], current_user: Annotated[User, Depends(get_current_user)]) -> MachineHealthResponse:
    machine = _authorize_machine(db, current_user, machine_id, request)
    return MachineHealthResponse(**compute_machine_health(db, machine.machine_id))
