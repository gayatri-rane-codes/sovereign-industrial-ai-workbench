import argparse
from datetime import date
import os
import sys

from sqlalchemy import select

from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models.identity import AuditEventType, User, UserRole
from app.models.telemetry import Machine, MaintenanceHistory, MaintenanceWorkType, UserMachineAccess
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
        seed_maintenance_in_session(db)
        db.commit()
        return 0
    except Exception as exc:
        db.rollback()
        print(f"seed-users failed: {exc}", file=sys.stderr)
        return 1
    finally:
        db.close()



def seed_maintenance_in_session(db) -> int:
    inserted = 0
    for machine_id, records in MAINTENANCE_SEED_RECORDS.items():
        if db.execute(select(Machine.machine_id).where(Machine.machine_id == machine_id)).scalar_one_or_none() is None:
            continue
        for performed_on, work_type, technician, description, parts_replaced in records:
            existing = db.execute(
                select(MaintenanceHistory.id).where(
                    MaintenanceHistory.machine_id == machine_id,
                    MaintenanceHistory.performed_on == performed_on,
                    MaintenanceHistory.work_type == work_type,
                )
            ).scalar_one_or_none()
            if existing is None:
                db.add(
                    MaintenanceHistory(
                        machine_id=machine_id,
                        performed_on=performed_on,
                        work_type=work_type,
                        technician=technician,
                        description=description,
                        parts_replaced=parts_replaced,
                    )
                )
                inserted += 1
    return inserted


def seed_maintenance() -> int:
    db = SessionLocal()
    try:
        inserted = seed_maintenance_in_session(db)
        db.commit()
        print(f"Seeded {inserted}


def seed_maintenance_in_session(db) -> int:
    inserted = 0
    for machine_id, records in  maintenance records.")
        return 0
    except Exception as exc:
        db.rollback()
        print(f"seed-maintenance failed: {exc}", file=sys.stderr)
        return 1
    finally:
        db.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("seed-users", help="Seed initial ADMIN, ENGINEER, and VIEWER users from env vars")
    subparsers.add_parser("seed-maintenance", help="Seed deterministic maintenance history per machine")
    args = parser.parse_args(argv)
    if args.command == "seed-users":
        return seed_users()
    if args.command == "seed-maintenance":
        return seed_maintenance()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())


MAINTENANCE_SEED_RECORDS: dict[str, list[tuple[date, MaintenanceWorkType, str, str, str]]] = {
    "CNC-001": [
        (date(2026, 8, 12), MaintenanceWorkType.INSPECTION, "R. Kulkarni", "Spindle runout and drawbar check on CNC-001", "None"),
        (date(2026, 9, 18), MaintenanceWorkType.LUBRICATION, "R. Kulkarni", "Way lube reservoir check and guide inspection", "Way oil filter element"),
        (date(2026, 10, 22), MaintenanceWorkType.CALIBRATION, "S. Deshmukh", "Spindle thermal offset and rotary zero check", "None"),
        (date(2026, 11, 29), MaintenanceWorkType.REPLACEMENT, "S. Deshmukh", "Coolant pump seal kit replacement", "Mechanical shaft seal kit"),
    ],
    "CNC-002": [
        (date(2026, 8, 15), MaintenanceWorkType.INSPECTION, "A. Joshi", "Tool changer index and backlash check", "None"),
        (date(2026, 9, 25), MaintenanceWorkType.REPAIR, "A. Joshi", "Axis limit switch bracket repair", "Limit switch mounting bracket"),
        (date(2026, 10, 28), MaintenanceWorkType.LUBRICATION, "R. Kulkarni", "Ballscrew grease service and air line drain", "NLGI Grade 2 grease cartridge"),
        (date(2026, 11, 30), MaintenanceWorkType.CALIBRATION, "S. Deshmukh", "Probing cycle repeatability check", "None"),
    ],
    "PRESS-001": [
        (date(2026, 8, 10), MaintenanceWorkType.INSPECTION, "M. Pawar", "Hydraulic power unit gauge and accumulator check", "None"),
        (date(2026, 9, 14), MaintenanceWorkType.REPLACEMENT, "M. Pawar", "Return-line hydraulic filter and seals replaced", "10-micron hydraulic filter, Viton O-rings"),
        (date(2026, 10, 19), MaintenanceWorkType.LUBRICATION, "A. Joshi", "Ram guide gibs and tie-rod lubrication", "High-load EP grease"),
        (date(2026, 11, 24), MaintenanceWorkType.CALIBRATION, "M. Pawar", "Stroke tonnage transducer and valve calibration", "None"),
        (date(2026, 12, 3), MaintenanceWorkType.REPAIR, "S. Deshmukh", "Hydraulic relief manifold weep repair", "Copper crush washer set"),
    ],
    "PUMP-001": [
        (date(2026, 8, 18), MaintenanceWorkType.INSPECTION, "K. Nair", "Impeller clearance and suction strainer check", "None"),
        (date(2026, 9, 20), MaintenanceWorkType.REPLACEMENT, "K. Nair", "Pump coupling spider and gland packing replaced", "Coupling spider insert, braided gland packing"),
        (date(2026, 10, 25), MaintenanceWorkType.LUBRICATION, "R. Kulkarni", "Bearing housing oil check and breather swap", "Air breather cap"),
        (date(2026, 11, 27), MaintenanceWorkType.CALIBRATION, "K. Nair", "Discharge pressure transmitter span check", "None"),
    ],
    "MOTOR-001": [
        (date(2026, 8, 20), MaintenanceWorkType.INSPECTION, "D. Shinde", "Stator winding insulation and cooling fan check", "None"),
        (date(2026, 9, 22), MaintenanceWorkType.LUBRICATION, "D. Shinde", "Drive-end and non-drive-end bearing regreasing", "Polyurea bearing grease"),
        (date(2026, 10, 29), MaintenanceWorkType.CALIBRATION, "K. Nair", "Current transformer and VFD overload check", "None"),
        (date(2026, 11, 25), MaintenanceWorkType.REPLACEMENT, "D. Shinde", "Enclosure intake dust filter mat replaced", "Intake filter media pad"),
        (date(2026, 12, 4), MaintenanceWorkType.REPAIR, "A. Joshi", "Terminal box busbar lugs re-torqued", "Lock washers"),
    ],
}


def seed_maintenance_in_session(db) -> int:
    inserted = 0
    for machine_id, records in MAINTENANCE_SEED_RECORDS.items():
        if db.execute(select(Machine.machine_id).where(Machine.machine_id == machine_id)).scalar_one_or_none() is None:
            continue
        for performed_on, work_type, technician, description, parts_replaced in records:
            existing = db.execute(
                select(MaintenanceHistory.id).where(
                    MaintenanceHistory.machine_id == machine_id,
                    MaintenanceHistory.performed_on == performed_on,
                    MaintenanceHistory.work_type == work_type,
                )
            ).scalar_one_or_none()
            if existing is None:
                db.add(
                    MaintenanceHistory(
                        machine_id=machine_id,
                        performed_on=performed_on,
                        work_type=work_type,
                        technician=technician,
                        description=description,
                        parts_replaced=parts_replaced,
                    )
                )
                inserted += 1
    return inserted


