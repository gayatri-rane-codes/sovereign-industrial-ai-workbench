import argparse
import os
import sys

from sqlalchemy import select

from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models.identity import AuditEventType, User, UserRole
from app.services.audit import append_audit_log


def _seed_one_user(
    db,
    *,
    username_env: str,
    password_env: str,
    full_name_env: str,
    default_username: str,
    default_full_name: str,
    role: UserRole,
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
        append_audit_log(
            db,
            AuditEventType.USER_CREATED,
            user_id=user.id,
            username=user.username,
            role=user.role.value,
            resource="cli:seed-users",
            details={"seeded": True, "role": role.value},
        )
    else:
        existing.full_name = full_name
        existing.role = role
        existing.password_hash = pw_hash
        existing.is_active = True
        append_audit_log(
            db,
            AuditEventType.USER_UPDATED,
            user_id=existing.id,
            username=existing.username,
            role=existing.role.value,
            resource="cli:seed-users",
            details={"seeded": True, "role": role.value},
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
        )
        _seed_one_user(
            db,
            username_env="SEED_ENGINEER_USERNAME",
            password_env="SEED_ENGINEER_PASSWORD",
            full_name_env="SEED_ENGINEER_FULL_NAME",
            default_username="engineer",
            default_full_name="Control Engineer",
            role=UserRole.ENGINEER,
        )
        _seed_one_user(
            db,
            username_env="SEED_VIEWER_USERNAME",
            password_env="SEED_VIEWER_PASSWORD",
            full_name_env="SEED_VIEWER_FULL_NAME",
            default_username="viewer",
            default_full_name="Read Viewer",
            role=UserRole.VIEWER,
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
