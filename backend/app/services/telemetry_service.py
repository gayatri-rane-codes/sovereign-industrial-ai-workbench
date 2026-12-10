"""Database query and state helpers for machines, telemetry, alerts, scenarios, events, logs, and maintenance."""

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.identity import User, UserRole
from app.models.telemetry import (
    Alert,
    AlertSeverity,
    AlertState,
    ErrorLog,
    ErrorLogLevel,
    Machine,
    MachineEvent,
    MachineEventType,
    MaintenanceHistory,
    SimulatorState,
    TelemetryReading,
    UserMachineAccess,
)
from app.simulator.scenarios import ScenarioMode
from app.simulator.status import SensorHealthStatus


def list_accessible_machines(db: Session, user: User) -> list[Machine]:
    if user.role == UserRole.ADMIN:
        return list(db.execute(select(Machine).order_by(Machine.machine_id.asc())).scalars().all())
    assigned_ids = list(
        db.execute(select(UserMachineAccess.machine_id).where(UserMachineAccess.user_id == user.id)).scalars().all()
    )
    if not assigned_ids:
        return []
    return list(
        db.execute(
            select(Machine).where(Machine.machine_id.in_(assigned_ids)).order_by(Machine.machine_id.asc())
        )
        .scalars()
        .all()
    )


def get_machine_or_none(db: Session, machine_id: str) -> Machine | None:
    return db.execute(select(Machine).where(Machine.machine_id == machine_id)).scalar_one_or_none()


def user_can_access_machine(db: Session, user: User, machine_id: str) -> bool:
    if user.role == UserRole.ADMIN:
        return True
    row = db.execute(
        select(UserMachineAccess.id).where(
            UserMachineAccess.user_id == user.id,
            UserMachineAccess.machine_id == machine_id,
        )
    ).scalar_one_or_none()
    return row is not None


def get_latest(db: Session, machine_id: str) -> TelemetryReading | None:
    return db.execute(
        select(TelemetryReading)
        .where(TelemetryReading.machine_id == machine_id)
        .order_by(TelemetryReading.tick.desc(), TelemetryReading.id.desc())
        .limit(1)
    ).scalar_one_or_none()


def get_history(
    db: Session,
    machine_id: str,
    *,
    from_tick: int | None = None,
    to_tick: int | None = None,
    limit: int = 100,
) -> list[TelemetryReading]:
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
    *,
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
    latest = get_latest(db, machine_id)
    if latest is None:
        return SensorHealthStatus.NORMAL
    return latest.overall_status


def get_simulator_state(db: Session) -> SimulatorState:
    state = db.execute(select(SimulatorState).where(SimulatorState.id == 1)).scalar_one_or_none()
    if state is None:
        state = SimulatorState(id=1, global_tick=0)
        db.add(state)
        db.flush()
    return state


def inject_scenario(db: Session, machine_id: str, scenario: ScenarioMode, actor: str) -> tuple[Machine, MachineEvent]:
    machine = get_machine_or_none(db, machine_id)
    if machine is None:
        raise ValueError(f"Unknown machine_id: {machine_id}")
    sim_state = get_simulator_state(db)
    prev = machine.current_scenario.value if hasattr(machine.current_scenario, "value") else str(machine.current_scenario)
    machine.current_scenario = scenario
    machine.scenario_start_tick = sim_state.global_tick
    event = MachineEvent(
        machine_id=machine_id,
        tick=sim_state.global_tick,
        timestamp=datetime.now(timezone.utc),
        event_type=MachineEventType.SCENARIO_INJECTED,
        details={"scenario": scenario.value, "previous_scenario": prev, "scenario_start_tick": sim_state.global_tick},
        actor=actor,
    )
    db.add(event)
    db.flush()
    return machine, event


def reset_scenario(db: Session, machine_id: str, actor: str) -> tuple[Machine, MachineEvent]:
    machine = get_machine_or_none(db, machine_id)
    if machine is None:
        raise ValueError(f"Unknown machine_id: {machine_id}")
    sim_state = get_simulator_state(db)
    prev = machine.current_scenario.value if hasattr(machine.current_scenario, "value") else str(machine.current_scenario)
    machine.current_scenario = ScenarioMode.NORMAL
    machine.scenario_start_tick = sim_state.global_tick
    event = MachineEvent(
        machine_id=machine_id,
        tick=sim_state.global_tick,
        timestamp=datetime.now(timezone.utc),
        event_type=MachineEventType.SCENARIO_CLEARED,
        details={"scenario": ScenarioMode.NORMAL.value, "previous_scenario": prev, "scenario_start_tick": sim_state.global_tick},
        actor=actor,
    )
    db.add(event)
    db.flush()
    return machine, event


def list_machine_events(db: Session, machine_id: str, *, offset: int = 0, limit: int = 100) -> list[MachineEvent]:
    stmt = select(MachineEvent).where(MachineEvent.machine_id == machine_id).order_by(MachineEvent.tick.desc(), MachineEvent.id.desc()).offset(offset).limit(limit)
    return list(db.execute(stmt).scalars().all())


def list_machine_error_logs(db: Session, machine_id: str, *, level: ErrorLogLevel | None = None, offset: int = 0, limit: int = 100) -> list[ErrorLog]:
    stmt = select(ErrorLog).where(ErrorLog.machine_id == machine_id)
    if level is not None:
        stmt = stmt.where(ErrorLog.level == level)
    stmt = stmt.order_by(ErrorLog.tick.desc(), ErrorLog.id.desc()).offset(offset).limit(limit)
    return list(db.execute(stmt).scalars().all())


def list_machine_maintenance(db: Session, machine_id: str, *, offset: int = 0, limit: int = 100) -> list[MaintenanceHistory]:
    stmt = select(MaintenanceHistory).where(MaintenanceHistory.machine_id == machine_id).order_by(MaintenanceHistory.performed_on.desc(), MaintenanceHistory.id.desc()).offset(offset).limit(limit)
    return list(db.execute(stmt).scalars().all())
