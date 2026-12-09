"""Simulator tick and state endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.deps import get_client_ip, get_current_user, require_role
from app.core.config import settings
from app.core.database import get_db
from app.models.identity import AuditEventType, User, UserRole
from app.schemas.telemetry import (
    SimulatorStateResponse,
    SimulatorTickRequest,
    SimulatorTickResponse,
)
from app.services.audit import append_audit_log
from app.services.simulator_runner import advance
from app.services.telemetry_service import get_simulator_state

router = APIRouter(prefix="/simulator", tags=["simulator"])


@router.get("/state", response_model=SimulatorStateResponse)
def read_simulator_state(
    db: Annotated[Session, Depends(get_db)],
    _current_user: Annotated[User, Depends(get_current_user)],
) -> SimulatorStateResponse:
    state = get_simulator_state(db)
    return SimulatorStateResponse(
        global_tick=state.global_tick,
        autorun_enabled=settings.SIMULATOR_AUTORUN,
    )


@router.post("/tick", response_model=SimulatorTickResponse)
def tick_simulator(
    payload: SimulatorTickRequest,
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(require_role(UserRole.ENGINEER, UserRole.ADMIN))],
) -> SimulatorTickResponse:
    summary = advance(db, payload.n)
    append_audit_log(
        db,
        AuditEventType.TOOL_EXECUTED,
        user_id=current_user.id,
        username=current_user.username,
        role=current_user.role.value,
        resource="/api/v1/simulator/tick",
        details={
            "n": payload.n,
            "global_tick": summary["global_tick"],
            "readings_persisted": summary["readings_persisted"],
            "alerts_opened": summary["alerts_opened"],
            "alerts_escalated": summary["alerts_escalated"],
            "alerts_cleared": summary["alerts_cleared"],
        },
        client_ip=get_client_ip(request),
    )
    db.commit()
    return SimulatorTickResponse(
        advanced_ticks=summary["advanced_ticks"],
        global_tick=summary["global_tick"],
        readings_persisted=summary["readings_persisted"],
        alerts_opened=summary["alerts_opened"],
        alerts_escalated=summary["alerts_escalated"],
        alerts_cleared=summary["alerts_cleared"],
    )
