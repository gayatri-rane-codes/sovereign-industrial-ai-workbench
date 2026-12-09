import argparse
import os
import sys

from sqlalchemy import select

from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models.identity import AuditEventType, User, UserRole
from app.models.telemetry import Machine, UserMachineAccess
from app.services.audit import append_audit_log

ENGINEER_DEFAULT_MACHINES: tuple[str, ...] = (
    "CNC-001",
    "CNC-002",
    "PRESS-001",
    "PUMP-001",
    "MOTOR-001",
)
VIEWER_DEFAULT_MACHINES: tuple[str, ...] = (
    "CNC-001",
    "PUMP-001",
)


def _sync_machine_access(db, user: User, machine_ids: tuple[str, ...]) -> None:
    existing_machines = set(
        db.execute(select(Machine.machine_id).where(Machine.machine_id.in_(machine_ids))).scalars().all()
    )
    missing = sorted(set(machine_ids) - existing_machines)
    if missing:
        raise ValueError(f"Cannot assign unknown machines to {user.username}: {missing}")

    existing_links = set(
        db.execute(
            select(UserMachineAccess.machine_id).where(UserMachineAccess.user_id == user.id)
        ).scalars().all()
    )
    for mid in machine_ids:
        if mid not in existing_links:
            db.add(UserMachineAccess(user_id=user.id, machine_id=mid))


def _seed_one_user(
    db,
    *,
    username_env: str,
    password_env: str,
    full_name_env: str,
    default_username: str,
    default_full_name: str,
    role: UserRole,
    assigned_machines: tuple[str, ...] = (),
) -> None:
    username = os.getenv(username_env, default_username).strip()
    password = os.getenv(password_env, "")
    full_name = os.getenv(full_name_env, default_full_name).strip()

    if not password:
        raise ValueError(f"Missing required environment variable {password_env} for seeding {role.value}")

    pw_hash = hash_password(password)
    existing = db.execute(select(User).where(User.username == username)).scalar_one_or_none()
    if existing is None:
        user = User(
            username=username,
            full_name=full_name,
            role=role,
            password_hash=pw_hash,
            is_active=True,
        )
        db.add(user)
        db.flush()
        _sync_machine_access(db, user, assigned_machines)
        append_audit_log(
            db,
            AuditEventType.USER_CREATED,
            user_id=user.id,
            username=user.username,
            role=user.role.value,
            resource="cli:seed-users",
            details={"seeded": True, "role": role.value, "machines": list(assigned_machines)},
        )
    else:
        existing.full_name = full_name
        existing.role = role
        existing.password_hash = pw_hash
        existing.is_active = True
        _sync_machine_access(db, existing, assigned_machines)
        append_audit_log(
            db,
            AuditEventType.USER_UPDATED,
            user_id=existing.id,
            username=existing.username,
            role=existing.role.value,
            resource="cli:seed-users",
            details={"seeded": True, "role": role.value, "machines": list(assigned_machines)},
        )


def seed_users() -> int:
    db = SessionLocal()
    try:
        _seed_one_user(
            db,
            username_env="SEED_ADMIN_USERNAME",
            password_env="SEED_ADMIN_PASSWORD",
            full_name_env="SEED_ADMIN_FULL_NAME",
            default_username="admin",
            default_full_name="System Administrator",
            role=UserRole.ADMIN,
            assigned_machines=(),
        )
        _seed_one_user(
            db,
            username_env="SEED_ENGINEER_USERNAME",
            password_env="SEED_ENGINEER_PASSWORD",
            full_name_env="SEED_ENGINEER_FULL_NAME",
            default_username="engineer",
            default_full_name="Control Engineer",
            role=UserRole.ENGINEER,
            assigned_machines=ENGINEER_DEFAULT_MACHINES,
        )
        _seed_one_user(
            db,
            username_env="SEED_VIEWER_USERNAME",
            password_env="SEED_VIEWER_PASSWORD",
            full_name_env="SEED_VIEWER_FULL_NAME",
            default_username="viewer",
            default_full_name="Read Viewer",
            role=UserRole.VIEWER,
            assigned_machines=VIEWER_DEFAULT_MACHINES,
        )
        db.commit()
        return 0
    except Exception as exc:
        db.rollback()
        print(f"seed-users failed: {exc}", file=sys.stderr)
        return 1
    finally:
        db.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("seed-users", help="Seed initial ADMIN, ENGINEER, and VIEWER users from env vars")
    args = parser.parse_args(argv)
    if args.command == "seed-users":
        return seed_users()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
