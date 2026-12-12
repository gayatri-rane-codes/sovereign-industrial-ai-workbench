"""Integration tests for Phase 1, Day 4 telemetry persistence, alerts, machine access, and read API."""

from collections.abc import Generator
import os
import uuid

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine, delete, select, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings
from app.core.database import Base
from app.core.security import create_access_token, hash_password
from app.main import app
from app.models.identity import AuditEventType, AuditLog, User, UserRole
from app.models.telemetry import (
    Alert,
    AlertSeverity,
    AlertState,
    Machine,
    SimulatorState,
    TelemetryReading,
    UserMachineAccess,
)
from app.services.simulator_runner import advance
from app.services.telemetry_service import get_alerts, get_history, get_latest, get_machine_status
from app.simulator.scenarios import ScenarioMode
from app.simulator.status import SensorHealthStatus

engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def _reset_machines_and_state(db: Session) -> None:
    db.execute(delete(TelemetryReading))
    db.execute(delete(Alert))
    db.execute(delete(UserMachineAccess))
    db.execute(delete(SimulatorState))
    db.execute(delete(Machine))

    seed_rows = [
        ("CNC-001", "CNC Machining Center 01", "CNC machine", "Machining Line A"),
        ("CNC-002", "CNC Machining Center 02", "CNC machine", "Machining Line A"),
        ("PRESS-001", "Hydraulic Press 01", "hydraulic press", "Stamping Bay"),
        ("PUMP-001", "Centrifugal Pump 01", "centrifugal pump", "Coolant Utility"),
        ("MOTOR-001", "Induction Motor 01", "induction motor", "Drive Utility"),
    ]
    for mid, dname, mtype, dept in seed_rows:
        db.add(
            Machine(
                machine_id=mid,
                display_name=dname,
                machine_type=mtype,
                department=dept,
                current_scenario=ScenarioMode.NORMAL,
                scenario_start_tick=0,
            )
        )
    db.add(SimulatorState(id=1, global_tick=0))
    db.commit()


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    try:
        _reset_machines_and_state(session)
        yield session
    finally:
        session.rollback()
        _reset_machines_and_state(session)
        session.close()


def _create_user_with_token(
    db: Session,
    username: str,
    role: UserRole,
    machine_ids: list[str] | None = None,
) -> tuple[User, str]:
    existing = db.execute(select(User).where(User.username == username)).scalar_one_or_none()
    if existing is not None:
        db.execute(delete(UserMachineAccess).where(UserMachineAccess.user_id == existing.id))
        db.delete(existing)
        db.commit()

    user = User(
        id=uuid.uuid4(),
        username=username,
        full_name=f"User {username}",
        role=role,
        password_hash=hash_password("TestPassword!1234"),
        is_active=True,
    )
    db.add(user)
    db.flush()
    for mid in machine_ids or []:
        db.add(UserMachineAccess(user_id=user.id, machine_id=mid))
    db.commit()
    db.refresh(user)
    token = create_access_token(subject=str(user.id), role=user.role.value)
    return user, token


def test_persistence_advance_30_unique_and_determinism(db_session: Session) -> None:
    summary = advance(db_session, 30, seed="day4-det-seed")
    db_session.commit()
    assert summary["global_tick"] == 30
    assert summary["readings_persisted"] == 30 * 5

    all_readings = db_session.execute(select(TelemetryReading)).scalars().all()
    assert len(all_readings) == 150

    cnc_hist = get_history(db_session, "CNC-001", limit=200)
    assert len(cnc_hist) == 30
    assert [r.tick for r in cnc_hist] == list(range(1, 31))

    _reset_machines_and_state(db_session)
    advance(db_session, 30, seed="day4-det-seed")
    db_session.commit()
    cnc_hist_second = get_history(db_session, "CNC-001", limit=200)
    assert [r.temperature for r in cnc_hist] == [r.temperature for r in cnc_hist_second]
    assert [r.vibration for r in cnc_hist] == [r.vibration for r in cnc_hist_second]


def test_alert_lifecycle_open_escalate_single_active_and_clear(db_session: Session) -> None:
    machine = db_session.execute(select(Machine).where(Machine.machine_id == "CNC-001")).scalar_one()
    machine.current_scenario = ScenarioMode.OVERHEATING
    machine.scenario_start_tick = 1
    db_session.commit()

    severities_seen: set[AlertSeverity] = set()
    for _ in range(25):
        advance(db_session, 1, seed="alert-lifecycle-seed")
        db_session.commit()
        active_now = [
            a
            for a in get_alerts(db_session, machine_id="CNC-001", state=AlertState.ACTIVE)
            if a.sensor == "temperature"
        ]
        assert len(active_now) <= 1
        if active_now:
            severities_seen.add(active_now[0].severity)

    assert AlertSeverity.WARNING in severities_seen
    assert AlertSeverity.CRITICAL in severities_seen

    machine.current_scenario = ScenarioMode.NORMAL
    machine.scenario_start_tick = 26
    db_session.commit()
    advance(db_session, 5, seed="alert-lifecycle-seed")
    db_session.commit()

    active_after_clear = get_alerts(db_session, machine_id="CNC-001", state=AlertState.ACTIVE)
    assert [a for a in active_after_clear if a.sensor == "temperature"] == []
    cleared_temp = [
        a
        for a in get_alerts(db_session, machine_id="CNC-001", state=AlertState.CLEARED)
        if a.sensor == "temperature"
    ]
    assert len(cleared_temp) == 1
    assert cleared_temp[0].cleared_at is not None


def test_retention_pruning_keeps_newest_n(db_session: Session, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "TELEMETRY_RETENTION_PER_MACHINE", 5)
    advance(db_session, 15, seed="retention-seed", retention_limit=5)
    db_session.commit()

    hist = get_history(db_session, "PUMP-001", limit=100)
    assert [r.tick for r in hist] == [11, 12, 13, 14, 15]
    latest = get_latest(db_session, "PUMP-001")
    assert latest is not None and latest.tick == 15
    assert get_machine_status(db_session, "PUMP-001") in {
        SensorHealthStatus.NORMAL,
        SensorHealthStatus.WARNING,
        SensorHealthStatus.CRITICAL,
    }


def test_machine_isolation_rbac_history_limit_and_unauthenticated(db_session: Session) -> None:
    machine = db_session.execute(select(Machine).where(Machine.machine_id == "MOTOR-001")).scalar_one()
    machine.current_scenario = ScenarioMode.HIGH_VIBRATION
    machine.scenario_start_tick = 1
    db_session.commit()

    advance(db_session, 25, seed="rbac-test-seed")
    db_session.commit()

    _, viewer_token = _create_user_with_token(
        db_session, "day4_viewer", UserRole.VIEWER, machine_ids=["CNC-001", "PUMP-001"]
    )
    _, engineer_token = _create_user_with_token(
        db_session,
        "day4_engineer",
        UserRole.ENGINEER,
        machine_ids=["CNC-001", "CNC-002", "PRESS-001", "PUMP-001", "MOTOR-001"],
    )
    _, admin_token = _create_user_with_token(db_session, "day4_admin", UserRole.ADMIN)

    with TestClient(app) as client:
        assert client.get("/api/v1/machines").status_code == 401
        assert client.get("/api/v1/simulator/state").status_code == 401
        assert client.post("/api/v1/simulator/tick", json={"n": 1}).status_code == 401

        v_headers = {"Authorization": f"Bearer {viewer_token}"}
        e_headers = {"Authorization": f"Bearer {engineer_token}"}
        a_headers = {"Authorization": f"Bearer {admin_token}"}

        v_machines = client.get("/api/v1/machines", headers=v_headers)
        assert v_machines.status_code == 200
        assert [m["machine_id"] for m in v_machines.json()] == ["CNC-001", "PUMP-001"]

        a_machines = client.get("/api/v1/machines", headers=a_headers)
        assert a_machines.status_code == 200
        assert len(a_machines.json()) == 5

        v_alerts = client.get("/api/v1/alerts", headers=v_headers)
        assert v_alerts.status_code == 200
        assert all(item["machine_id"] in {"CNC-001", "PUMP-001"} for item in v_alerts.json())

        for path in (
            "/api/v1/machines/MOTOR-001",
            "/api/v1/machines/MOTOR-001/telemetry/latest",
            "/api/v1/machines/MOTOR-001/telemetry/history",
            "/api/v1/machines/MOTOR-001/alerts",
        ):
            resp = client.get(path, headers=v_headers)
            assert resp.status_code == 403

        denied_logs = (
            db_session.execute(
                select(AuditLog).where(
                    AuditLog.username == "day4_viewer",
                    AuditLog.event_type == AuditEventType.ACCESS_DENIED,
                )
            )
            .scalars()
            .all()
        )
        assert len(denied_logs) >= 4

        assert client.get("/api/v1/machines/UNKNOWN-999", headers=a_headers).status_code == 404

        bad_limit = client.get(
            "/api/v1/machines/CNC-001/telemetry/history",
            params={"limit": 1001},
            headers=v_headers,
        )
        assert bad_limit.status_code == 422

        assert client.post("/api/v1/simulator/tick", json={"n": 1}, headers=v_headers).status_code == 403
        tick_ok = client.post("/api/v1/simulator/tick", json={"n": 2}, headers=e_headers)
        assert tick_ok.status_code == 200
        assert tick_ok.json()["advanced_ticks"] == 2

    from app.models.identity import disable_audit_immutability_triggers


    disable_audit_immutability_triggers(db_session.connection())
    db_session.execute(
        delete(AuditLog).where(AuditLog.username.in_(["day4_viewer", "day4_engineer", "day4_admin"]))
    )
    from app.models.identity import enable_audit_immutability_triggers

    enable_audit_immutability_triggers(db_session.connection())
    db_session.execute(delete(User).where(User.username.in_(["day4_viewer", "day4_engineer", "day4_admin"])))
    db_session.commit()
    assert os.environ.get("SIMULATOR_AUTORUN", "false").lower() != "true"


def test_unique_machine_tick_and_full_unauthenticated_and_alert_isolation(db_session: Session) -> None:
    db_session.add(
        TelemetryReading(
            machine_id="CNC-001",
            tick=1,
            timestamp=db_session.execute(select(Machine).where(Machine.machine_id == "CNC-001")).scalar_one().created_at,
            temperature=50.0,
            vibration=1.0,
            pressure=100.0,
            rpm=1500.0,
            motor_current=10.0,
            overall_status=SensorHealthStatus.NORMAL,
            sensor_statuses={},
        )
    )
    db_session.commit()
    with pytest.raises(Exception):
        db_session.add(
            TelemetryReading(
                machine_id="CNC-001",
                tick=1,
                timestamp=db_session.execute(select(Machine).where(Machine.machine_id == "CNC-001")).scalar_one().created_at,
                temperature=51.0,
                vibration=1.1,
                pressure=101.0,
                rpm=1510.0,
                motor_current=10.5,
                overall_status=SensorHealthStatus.NORMAL,
                sensor_statuses={},
            )
        )
        db_session.commit()
    db_session.rollback()

    motor = db_session.execute(select(Machine).where(Machine.machine_id == "MOTOR-001")).scalar_one()
    motor.current_scenario = ScenarioMode.MOTOR_OVERCURRENT
    motor.scenario_start_tick = 1
    db_session.commit()
    advance(db_session, 15, seed="day4-extra-seed")
    db_session.commit()

    _, viewer_token = _create_user_with_token(
        db_session, "day4_extra_viewer", UserRole.VIEWER, machine_ids=["CNC-001", "PUMP-001"]
    )
    v_headers = {"Authorization": f"Bearer {viewer_token}"}

    with TestClient(app) as client:
        for unauth_path in (
            "/api/v1/machines/CNC-001",
            "/api/v1/alerts",
        ):
            assert client.get(unauth_path).status_code == 401

        alerts_resp = client.get("/api/v1/alerts", headers=v_headers)
        assert alerts_resp.status_code == 200
        assert all(row["machine_id"] != "MOTOR-001" for row in alerts_resp.json())

    from app.models.identity import disable_audit_immutability_triggers


    disable_audit_immutability_triggers(db_session.connection())
    db_session.execute(delete(AuditLog).where(AuditLog.username == "day4_extra_viewer"))
    from app.models.identity import enable_audit_immutability_triggers

    enable_audit_immutability_triggers(db_session.connection())
    db_session.execute(delete(User).where(User.username == "day4_extra_viewer"))
    db_session.commit()
