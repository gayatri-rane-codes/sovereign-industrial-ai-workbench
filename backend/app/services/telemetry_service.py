"""Request-free telemetry, machine, simulator state, and alert read service functions."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.telemetry import (
    Alert,
    AlertSeverity,
    AlertState,
    Machine,
    SimulatorState,
    TelemetryReading,
)
from app.simulator.status import SensorHealthStatus


def get_simulator_state(db: Session) -> SimulatorState:
    state = db.execute(select(SimulatorState).where(SimulatorState.id == 1)).scalar_one_or_none()
    if state is None:
        state = SimulatorState(id=1, global_tick=0)
        db.add(state)
        db.flush()
    return state


def get_latest(db: Session, machine_id: str) -> TelemetryReading | None:
    stmt = (
        select(TelemetryReading)
        .where(TelemetryReading.machine_id == machine_id)
        .order_by(TelemetryReading.tick.desc(), TelemetryReading.id.desc())
        .limit(1)
    )
    return db.execute(stmt).scalar_one_or_none()


def get_history(
    db: Session,
    machine_id: str,
    from_tick: int | None = None,
    to_tick: int | None = None,
    limit: int = 200,
) -> list[TelemetryReading]:
    if limit < 1 or limit > 1000:
        raise ValueError("limit must be between 1 and 1000")

    stmt = select(TelemetryReading).where(TelemetryReading.machine_id == machine_id)
    if from_tick is not None:
        stmt = stmt.where(TelemetryReading.tick >= from_tick)
    if to_tick is not None:
        stmt = stmt.where(TelemetryReading.tick <= to_tick)

    stmt = stmt.order_by(TelemetryReading.tick.asc(), TelemetryReading.id.asc()).limit(limit)
    return list(db.execute(stmt).scalars().all())


def get_alerts(
    db: Session,
    machine_id: str | None = None,
    state: AlertState | None = None,
    severity: AlertSeverity | None = None,
    allowed_machine_ids: list[str] | None = None,
) -> list[Alert]:
    stmt = select(Alert)
    if machine_id is not None:
        stmt = stmt.where(Alert.machine_id == machine_id)
    elif allowed_machine_ids is not None:
        if not allowed_machine_ids:
            return []
        stmt = stmt.where(Alert.machine_id.in_(allowed_machine_ids))

    if state is not None:
        stmt = stmt.where(Alert.state == state)
    if severity is not None:
        stmt = stmt.where(Alert.severity == severity)

    stmt = stmt.order_by(Alert.opened_tick.desc(), Alert.id.desc())
    return list(db.execute(stmt).scalars().all())


def get_machine_status(db: Session, machine_id: str) -> SensorHealthStatus:
    active_alerts = list(
        db.execute(
            select(Alert).where(
                Alert.machine_id == machine_id,
                Alert.state == AlertState.ACTIVE,
            )
        )
        .scalars()
        .all()
    )
    if any(a.severity == AlertSeverity.CRITICAL for a in active_alerts):
        return SensorHealthStatus.CRITICAL
    if any(a.severity == AlertSeverity.WARNING for a in active_alerts):
        return SensorHealthStatus.WARNING

    latest = get_latest(db, machine_id)
    if latest is not None:
        return latest.overall_status
    return SensorHealthStatus.NORMAL


def list_accessible_machines(db: Session, machine_ids: list[str]) -> list[Machine]:
    if not machine_ids:
        return []
    stmt = (
        select(Machine)
        .where(Machine.machine_id.in_(machine_ids))
        .order_by(Machine.machine_id.asc())
    )
    return list(db.execute(stmt).scalars().all())
