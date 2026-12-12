"""Integration tests for Phase 1, Day 5 fault injection, events, error logs, maintenance, and health."""

from collections.abc import Generator
import uuid

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import delete, select, text
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy import create_engine

from app.cli import seed_maintenance_in_session
from app.core.config import settings
from app.core.database import Base
from app.core.security import create_access_token, hash_password
from app.main import app
from app.models.identity import AuditLog, User, UserRole
from app.models.telemetry import (
    Alert,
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
from app.services.simulator_runner import advance
from app.simulator.scenarios import ScenarioMode

engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def _reset_day5_state(db: Session) -> None:
    db.execute(delete(ErrorLog))
    db.execute(delete(MachineEvent))
    db.execute(delete(TelemetryReading))
    db.execute(delete(Alert))
    db.execute(delete(MaintenanceHistory))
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
    db.flush()
    seed_maintenance_in_session(db)
    db.commit()


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    try:
        _reset_day5_state(session)
        yield session
    finally:
        session.rollback()
        _reset_day5_state(session)
        session.close()


def _mk_user(db: Session, username: str, role: UserRole, machine_ids: list[str] | None = None) -> tuple[User, str]:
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


def _cleanup_users(db: Session, usernames: list[str]) -> None:
    from app.models.identity import disable_audit_immutability_triggers

    disable_audit_immutability_triggers(db.connection())
    db.execute(delete(AuditLog).where(AuditLog.username.in_(usernames)))
    from app.models.identity import enable_audit_immutability_triggers

    enable_audit_immutability_triggers(db.connection())
    db.execute(delete(User).where(User.username.in_(usernames)))
    db.commit()


def test_scenario_injection_reset_rbac_events_logs_maintenance_and_health(db_session: Session) -> None:
    _, v_tok = _mk_user(db_session, "d5_viewer", UserRole.VIEWER, ["CNC-001", "PUMP-001"])
    _, e_tok = _mk_user(db_session, "d5_eng", UserRole.ENGINEER, ["CNC-001", "CNC-002", "PRESS-001", "PUMP-001", "MOTOR-001"])
    _, a_tok = _mk_user(db_session, "d5_admin", UserRole.ADMIN)
    vh = {"Authorization": f"Bearer {v_tok}"}
    eh = {"Authorization": f"Bearer {e_tok}"}
    ah = {"Authorization": f"Bearer {a_tok}"}

    with TestClient(app) as client:
        assert client.post("/api/v1/machines/CNC-001/scenario", json={"scenario": "OVERHEATING"}, headers=vh).status_code == 403
        assert client.post("/api/v1/machines/CNC-001/scenario/reset", headers=vh).status_code == 403
        assert client.post("/api/v1/machines/MOTOR-001/scenario", json={"scenario": "OVERHEATING"}, headers=vh).status_code == 403

        inj = client.post("/api/v1/machines/CNC-001/scenario", json={"scenario": "OVERHEATING"}, headers=eh)
        assert inj.status_code == 200
        assert inj.json()["current_scenario"] == "OVERHEATING"
        assert inj.json()["event_type"] == "SCENARIO_INJECTED"

        advance(db_session, 22, seed="day5-seed")
        db_session.commit()

        ev_count_before = len(db_session.execute(select(MachineEvent).where(MachineEvent.machine_id == "CNC-001")).scalars().all())
        log_count_before = len(db_session.execute(select(ErrorLog).where(ErrorLog.machine_id == "CNC-001")).scalars().all())
        assert ev_count_before > 0
        assert log_count_before > 0

        rst = client.post("/api/v1/machines/CNC-001/scenario/reset", headers=ah)
        assert rst.status_code == 200
        assert rst.json()["current_scenario"] == "NORMAL"
        assert rst.json()["event_type"] == "SCENARIO_CLEARED"

        advance(db_session, 5, seed="day5-seed")
        db_session.commit()

        events_resp = client.get("/api/v1/machines/CNC-001/events", headers=vh)
        assert events_resp.status_code == 200
        event_types = {e["event_type"] for e in events_resp.json()}
        assert "SCENARIO_INJECTED" in event_types
        assert "SCENARIO_CLEARED" in event_types
        assert "ALERT_OPENED" in event_types

        logs_all = client.get("/api/v1/machines/CNC-001/error-logs", headers=vh)
        assert logs_all.status_code == 200
        assert len(logs_all.json()) > 0
        logs_err = client.get("/api/v1/machines/CNC-001/error-logs", params={"level": "ERROR"}, headers=vh)
        assert logs_err.status_code == 200
        assert all(row["level"] == "ERROR" for row in logs_err.json())

        assert client.get("/api/v1/machines/CNC-001/events", params={"limit": 501}, headers=vh).status_code == 422
        assert client.get("/api/v1/machines/CNC-001/error-logs", params={"limit": 501}, headers=vh).status_code == 422
        assert client.get("/api/v1/machines/CNC-001/maintenance", params={"limit": 501}, headers=vh).status_code == 422

        maint_resp = client.get("/api/v1/machines/CNC-001/maintenance", headers=vh)
        assert maint_resp.status_code == 200
        assert 4 <= len(maint_resp.json()) <= 6

        health_resp = client.get("/api/v1/machines/CNC-001/health", headers=vh)
        assert health_resp.status_code == 200
        h_body = health_resp.json()
        assert 0 <= h_body["health_score"] <= 100
        assert h_body["health_status"] in {"HEALTHY", "DEGRADED", "CRITICAL"}
        assert isinstance(h_body["factors"], list) and len(h_body["factors"]) >= 1

    _cleanup_users(db_session, ["d5_viewer", "d5_eng", "d5_admin"])


def test_day5_cross_machine_isolation_invalid_scenario_idempotency_and_health_recovery(db_session: Session) -> None:
    _, v_tok = _mk_user(db_session, "d5_iso_viewer", UserRole.VIEWER, ["CNC-001"])
    _, e_tok = _mk_user(db_session, "d5_iso_eng", UserRole.ENGINEER, ["CNC-001"])
    vh = {"Authorization": f"Bearer {v_tok}"}
    eh = {"Authorization": f"Bearer {e_tok}"}

    with TestClient(app) as client:
        for path in [
            "/api/v1/machines/MOTOR-001/events",
            "/api/v1/machines/MOTOR-001/error-logs",
            "/api/v1/machines/MOTOR-001/maintenance",
            "/api/v1/machines/MOTOR-001/health",
        ]:
            res = client.get(path, headers=vh)
            assert res.status_code == 403

        assert client.post("/api/v1/machines/MOTOR-001/scenario", json={"scenario": "OVERHEATING"}, headers=eh).status_code == 403
        assert client.post("/api/v1/machines/CNC-001/scenario", json={"scenario": "NOT_A_REAL_SCENARIO"}, headers=eh).status_code == 422

        denied_logs = db_session.execute(
            select(AuditLog).where(AuditLog.username == "d5_iso_viewer")
        ).scalars().all()
        assert len(denied_logs) >= 4

        inj = client.post("/api/v1/machines/CNC-001/scenario", json={"scenario": "OVERHEATING"}, headers=eh)
        assert inj.status_code == 200
        advance(db_session, 25, seed="day5-idempotency")
        db_session.commit()

        events_before = len(db_session.execute(select(MachineEvent).where(MachineEvent.machine_id == "CNC-001")).scalars().all())
        logs_before = len(db_session.execute(select(ErrorLog).where(ErrorLog.machine_id == "CNC-001")).scalars().all())

        # Re-running advance() on already-processed ticks must not duplicate events or error logs
        advance(db_session, 1, seed="day5-idempotency")
        # Roll back global_tick to replay tick 25 deterministically
        sim_state = db_session.execute(select(SimulatorState).where(SimulatorState.id == 1)).scalar_one()
        sim_state.global_tick = 24
        advance(db_session, 1, seed="day5-idempotency")
        db_session.commit()

        events_after = len(db_session.execute(select(MachineEvent).where(MachineEvent.machine_id == "CNC-001")).scalars().all())
        logs_after = len(db_session.execute(select(ErrorLog).where(ErrorLog.machine_id == "CNC-001")).scalars().all())
        assert events_after == events_before
        assert logs_after == logs_before

        rst = client.post("/api/v1/machines/CNC-001/scenario/reset", headers=eh)
        assert rst.status_code == 200
        advance(db_session, 15, seed="day5-idempotency")
        db_session.commit()

        ev_types = {
            e.event_type.value if hasattr(e.event_type, "value") else str(e.event_type)
            for e in db_session.execute(select(MachineEvent).where(MachineEvent.machine_id == "CNC-001")).scalars().all()
        }
        assert "ALERT_OPENED" in ev_types
        assert "ALERT_CLEARED" in ev_types

        h_post_reset = client.get("/api/v1/machines/CNC-001/health", headers=vh)
        assert h_post_reset.status_code == 200
        assert h_post_reset.json()["health_score"] >= 80
        assert h_post_reset.json()["health_status"] == "HEALTHY"

    _cleanup_users(db_session, ["d5_iso_viewer", "d5_iso_eng"])


def test_health_monotonicity_event_idempotency_and_route_isolation(db_session: Session) -> None:
    _, v_tok = _mk_user(db_session, "d5_gap_viewer", UserRole.VIEWER, ["CNC-001"])
    _, e_tok = _mk_user(db_session, "d5_gap_eng", UserRole.ENGINEER, ["CNC-001"])
    vh = {"Authorization": f"Bearer {v_tok}"}
    eh = {"Authorization": f"Bearer {e_tok}"}
    client = TestClient(app)

    assert client.post("/api/v1/machines/CNC-001/scenario", json={"scenario": "OVERHEATING"}, headers=vh).status_code == 403
    assert client.post("/api/v1/machines/CNC-001/scenario/reset", headers=vh).status_code == 403

    unassigned_reads = [
        "/api/v1/machines/PUMP-001/events",
        "/api/v1/machines/PUMP-001/error-logs",
        "/api/v1/machines/PUMP-001/maintenance",
        "/api/v1/machines/PUMP-001/health",
    ]
    for path in unassigned_reads:
        assert client.get(path, headers=eh).status_code == 403

    assert client.post("/api/v1/machines/PUMP-001/scenario", json={"scenario": "OVERHEATING"}, headers=eh).status_code == 403
    assert client.post("/api/v1/machines/PUMP-001/scenario/reset", headers=eh).status_code == 403

    denied_audits = db_session.execute(
        select(AuditLog).where(AuditLog.username == "d5_gap_eng")
    ).scalars().all()
    denied_types = {
        a.event_type.value if hasattr(a.event_type, "value") else str(a.event_type)
        for a in denied_audits
    }
    assert "ACCESS_DENIED" in denied_types
    assert len(denied_audits) >= len(unassigned_reads) + 2

    h0 = client.get("/api/v1/machines/CNC-001/health", headers=eh)
    assert h0.status_code == 200
    s0 = h0.json()["health_score"]

    assert client.post("/api/v1/machines/CNC-001/scenario", json={"scenario": "OVERHEATING"}, headers=eh).status_code == 200
    advance(db_session, 15, seed="d5-gap-mono")
    db_session.commit()
    s1 = client.get("/api/v1/machines/CNC-001/health", headers=eh).json()["health_score"]

    assert client.post("/api/v1/machines/CNC-001/scenario", json={"scenario": "COMBINED_OVERHEATING_VIBRATION"}, headers=eh).status_code == 200
    advance(db_session, 20, seed="d5-gap-mono")
    db_session.commit()
    s2 = client.get("/api/v1/machines/CNC-001/health", headers=eh).json()["health_score"]

    assert s1 < s0
    assert s2 < s1

    ev_before = len(db_session.execute(select(MachineEvent).where(MachineEvent.machine_id == "CNC-001")).scalars().all())
    log_before = len(db_session.execute(select(ErrorLog).where(ErrorLog.machine_id == "CNC-001")).scalars().all())
    sim_state = db_session.execute(select(SimulatorState).where(SimulatorState.id == 1)).scalar_one()
    prev_tick = sim_state.global_tick
    sim_state.global_tick = max(0, prev_tick - 1)
    advance(db_session, 1, seed="d5-gap-mono")
    db_session.commit()
    ev_after = len(db_session.execute(select(MachineEvent).where(MachineEvent.machine_id == "CNC-001")).scalars().all())
    log_after = len(db_session.execute(select(ErrorLog).where(ErrorLog.machine_id == "CNC-001")).scalars().all())
    assert ev_after == ev_before
    assert log_after == log_before

    _cleanup_users(db_session, ["d5_gap_viewer", "d5_gap_eng"])
