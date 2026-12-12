import time
import uuid
from collections.abc import Generator

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings
from app.core.database import get_db
from app.core.security import create_access_token, hash_password, verify_password
from app.main import app
from app.models.identity import AuditEventType, AuditLog, User, UserRole
from app.services.rate_limit import login_rate_limiter


@pytest.fixture
def db_session() -> Generator[Session, None, None]:
    from app.models.identity import disable_audit_immutability_triggers, enable_audit_immutability_triggers

    connect_args = {"timeout": 30} if settings.DATABASE_URL.startswith("sqlite") else {}
    engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True, connect_args=connect_args)
    SessionTesting = sessionmaker(bind=engine, autoflush=False, autocommit=False, class_=Session)
    login_rate_limiter._by_username.clear()
    login_rate_limiter._by_ip.clear()

    session = SessionTesting()
    try:
        disable_audit_immutability_triggers(session.connection())
        if session.bind.dialect.name == "postgresql":
            session.execute(text("TRUNCATE TABLE audit_logs, users RESTART IDENTITY CASCADE"))
        else:
            session.execute(text("DELETE FROM audit_logs"))
            session.execute(text("DELETE FROM users"))
        enable_audit_immutability_triggers(session.connection())
        session.commit()
        yield session
    finally:
        try:
            session.rollback()
            disable_audit_immutability_triggers(session.connection())
            if session.bind.dialect.name == "postgresql":
                session.execute(text("TRUNCATE TABLE audit_logs, users RESTART IDENTITY CASCADE"))
            else:
                session.execute(text("DELETE FROM audit_logs"))
                session.execute(text("DELETE FROM users"))
            enable_audit_immutability_triggers(session.connection())
            session.commit()
        finally:
            session.close()
            engine.dispose()


@pytest.fixture
def client(db_session: Session) -> Generator[TestClient, None, None]:
    def _override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def _create_user(
    db: Session,
    username: str,
    password: str,
    role: UserRole,
    is_active: bool = True,
) -> User:
    user = User(
        username=username,
        full_name=f"{username} name",
        role=role,
        password_hash=hash_password(password),
        is_active=is_active,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def _auth_header(user: User) -> dict[str, str]:
    token = create_access_token(subject=str(user.id), role=user.role.value)
    return {"Authorization": f"Bearer {token}"}


def test_password_hashing_and_short_password_rejection() -> None:
    with pytest.raises(ValueError):
        hash_password("short11char")

    hashed = hash_password("StrongPass#2026")
    assert hashed != "StrongPass#2026"
    assert verify_password("StrongPass#2026", hashed) is True
    assert verify_password("WrongPass#2026", hashed) is False


def test_login_success_failure_and_inactive_user(client: TestClient, db_session: Session) -> None:
    _create_user(db_session, "active_eng", "EngineerPass#2026", UserRole.ENGINEER, is_active=True)
    _create_user(db_session, "disabled_usr", "DisabledPass#2026", UserRole.VIEWER, is_active=False)

    bad_resp = client.post("/api/v1/auth/login", json={"username": "active_eng", "password": "BadPassword#123"})
    assert bad_resp.status_code == 401

    inactive_resp = client.post("/api/v1/auth/login", json={"username": "disabled_usr", "password": "DisabledPass#2026"})
    assert inactive_resp.status_code == 403

    ok_resp = client.post("/api/v1/auth/login", json={"username": "active_eng", "password": "EngineerPass#2026"})
    assert ok_resp.status_code == 200
    body = ok_resp.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["user"]["username"] == "active_eng"
    assert body["user"]["role"] == "ENGINEER"

    events = db_session.execute(select(AuditLog).order_by(AuditLog.id.asc())).scalars().all()
    assert [e.event_type for e in events] == [
        AuditEventType.LOGIN_FAILURE,
        AuditEventType.LOGIN_FAILURE,
        AuditEventType.LOGIN_SUCCESS,
    ]
    for e in events:
        serialized = str(e.details)
        assert "EngineerPass#2026" not in serialized
        assert "DisabledPass#2026" not in serialized
        assert body["access_token"] not in serialized


def test_token_missing_expired_and_tampered_rejected_401(client: TestClient, db_session: Session) -> None:
    user = _create_user(db_session, "tok_user", "TokenPass#2026", UserRole.VIEWER, is_active=True)

    missing_resp = client.get("/api/v1/auth/me")
    assert missing_resp.status_code == 401

    expired_token = jwt.encode(
        {
            "sub": str(user.id),
            "role": user.role.value,
            "exp": int(time.time()) - 60,
            "jti": str(uuid.uuid4()),
        },
        settings.JWT_SECRET_KEY,
        algorithm="HS256",
    )
    expired_resp = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {expired_token}"})
    assert expired_resp.status_code == 401

    valid_token = create_access_token(subject=str(user.id), role=user.role.value)
    tampered_token = valid_token[:-4] + ("AAAA" if not valid_token.endswith("AAAA") else "BBBB")
    tampered_resp = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {tampered_token}"})
    assert tampered_resp.status_code == 401


def test_rbac_matrix_and_user_audit_events(client: TestClient, db_session: Session) -> None:
    admin = _create_user(db_session, "admin_u", "AdminPass#2026", UserRole.ADMIN)
    engineer = _create_user(db_session, "eng_u", "EngPass#2026", UserRole.ENGINEER)
    viewer = _create_user(db_session, "view_u", "ViewPass#2026", UserRole.VIEWER)

    for u in (admin, engineer, viewer):
        r = client.get("/api/v1/auth/me", headers=_auth_header(u))
        assert r.status_code == 200

    admin_routes = [
        ("GET", "/api/v1/users", None),
        ("POST", "/api/v1/users", {
            "username": "created_by_test",
            "full_name": "Created User",
            "password": "NewUserPass#2026",
            "role": "VIEWER",
        }),
        ("PATCH", f"/api/v1/users/{viewer.id}", {"role": "ENGINEER"}),
        ("GET", "/api/v1/audit", None),
        ("GET", "/api/v1/audit/verify", None),
    ]
    for restricted_user in (engineer, viewer):
        for method, path, json_body in admin_routes:
            resp = client.request(method, path, headers=_auth_header(restricted_user), json=json_body)
            assert resp.status_code == 403

    list_users_resp = client.get("/api/v1/users", headers=_auth_header(admin))
    assert list_users_resp.status_code == 200

    create_resp = client.post(
        "/api/v1/users",
        headers=_auth_header(admin),
        json={
            "username": "created_by_test",
            "full_name": "Created User",
            "password": "NewUserPass#2026",
            "role": "VIEWER",
        },
    )
    assert create_resp.status_code == 201
    created_id = create_resp.json()["id"]

    patch_resp = client.patch(
        f"/api/v1/users/{created_id}",
        headers=_auth_header(admin),
        json={"role": "ENGINEER", "is_active": False},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["role"] == "ENGINEER"
    assert patch_resp.json()["is_active"] is False

    audit_resp = client.get("/api/v1/audit", headers=_auth_header(admin))
    assert audit_resp.status_code == 200
    assert audit_resp.json()["total"] >= 12


def test_login_rate_limit_lockout(client: TestClient, db_session: Session) -> None:
    _create_user(db_session, "lock_u", "LockPass#2026", UserRole.VIEWER)
    max_attempts = login_rate_limiter.max_attempts

    for _ in range(max_attempts):
        resp = client.post("/api/v1/auth/login", json={"username": "lock_u", "password": "WrongPassword#123"})
        assert resp.status_code == 401

    locked_resp = client.post("/api/v1/auth/login", json={"username": "lock_u", "password": "WrongPassword#123"})
    assert locked_resp.status_code == 429


@pytest.mark.integration
def test_audit_trigger_blocks_mutation_and_tamper_detected_on_separate_connection(
    client: TestClient,
    db_session: Session,
) -> None:
    from app.models.identity import disable_audit_immutability_triggers, enable_audit_immutability_triggers

    admin = _create_user(db_session, "audit_admin", "AuditAdmin#2026", UserRole.ADMIN)
    client.post("/api/v1/auth/login", json={"username": "audit_admin", "password": "AuditAdmin#2026"})

    verify_ok = client.get("/api/v1/audit/verify", headers=_auth_header(admin))
    assert verify_ok.status_code == 200
    assert verify_ok.json()["valid"] is True
    assert verify_ok.json()["checked_count"] >= 1

    db_session.commit()

    connect_args = {"timeout": 30} if settings.DATABASE_URL.startswith("sqlite") else {}
    priv_engine = create_engine(settings.DATABASE_URL, pool_pre_ping=True, connect_args=connect_args)
    try:
        with priv_engine.connect() as conn:
            if conn.dialect.name == "sqlite":
                enable_audit_immutability_triggers(conn)
                conn.commit()

            with pytest.raises(Exception):
                with conn.begin():
                    conn.execute(text("UPDATE audit_logs SET resource = 'tampered'"))

            with pytest.raises(Exception):
                with conn.begin():
                    conn.execute(text("DELETE FROM audit_logs"))

            with conn.begin():
                disable_audit_immutability_triggers(conn)
                conn.execute(text("UPDATE audit_logs SET resource = '/tampered/resource' WHERE id = 1"))
                enable_audit_immutability_triggers(conn)
    finally:
        priv_engine.dispose()

    verify_fail = client.get("/api/v1/audit/verify", headers=_auth_header(admin))
    assert verify_fail.status_code == 200
    assert verify_fail.json()["valid"] is False
    assert verify_fail.json()["first_invalid_id"] == 1

