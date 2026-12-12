import hashlib
import json
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.identity import AuditEventType, AuditLog

GENESIS_HASH = "0" * 64
REDACTED_KEYS = {"password", "password_hash", "token", "access_token", "secret", "jwt"}


def _sanitize_details(details: dict[str, Any] | None) -> dict[str, Any] | None:
    if details is None:
        return None
    sanitized: dict[str, Any] = {}
    for key, value in details.items():
        if key.lower() in REDACTED_KEYS:
            continue
        if isinstance(value, dict):
            sanitized[key] = _sanitize_details(value)
        else:
            sanitized[key] = value
    return sanitized


def _to_utc_iso(ts: datetime) -> str:
    if ts.tzinfo is None:
        ts = ts.replace(tzinfo=timezone.utc)
    else:
        ts = ts.astimezone(timezone.utc)
    return ts.isoformat()

def compute_entry_hash(
    prev_hash: str,
    timestamp_iso: str,
    user_id_str: str | None,
    username: str | None,
    role: str | None,
    event_type_value: str,
    resource: str | None,
    details: dict[str, Any] | None,
    client_ip: str | None,
) -> str:
    canonical_payload = json.dumps(
        {
            "prev_hash": prev_hash,
            "timestamp": timestamp_iso,
            "user_id": user_id_str,
            "username": username,
            "role": role,
            "event_type": event_type_value,
            "resource": resource,
            "details": details,
            "client_ip": client_ip,
        },
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    )
    return hashlib.sha256((prev_hash + canonical_payload).encode("utf-8")).hexdigest()


def append_audit_log(
    db: Session,
    event_type: AuditEventType,
    *,
    user_id: uuid.UUID | None = None,
    username: str | None = None,
    role: str | None = None,
    resource: str | None = None,
    details: dict[str, Any] | None = None,
    client_ip: str | None = None,
) -> AuditLog:
    latest_stmt = select(AuditLog).order_by(AuditLog.id.desc()).limit(1).with_for_update()
    latest_entry = db.execute(latest_stmt).scalar_one_or_none()
    prev_hash = latest_entry.entry_hash if latest_entry is not None else GENESIS_HASH

    ts = datetime.now(timezone.utc)
    clean_details = _sanitize_details(details)
    user_id_str = str(user_id) if user_id is not None else None
    entry_hash = compute_entry_hash(
        prev_hash=prev_hash,
        timestamp_iso=_to_utc_iso(ts),
        user_id_str=user_id_str,
        username=username,
        role=role,
        event_type_value=event_type.value,
        resource=resource,
        details=clean_details,
        client_ip=client_ip,
    )

    entry = AuditLog(
        timestamp=ts,
        user_id=user_id,
        username=username,
        role=role,
        event_type=event_type,
        resource=resource,
        details=clean_details,
        client_ip=client_ip,
        prev_hash=prev_hash,
        entry_hash=entry_hash,
    )
    db.add(entry)
    db.flush()
    return entry


def verify_audit_chain(db: Session) -> tuple[bool, int, int | None, str | None]:
    entries = db.execute(select(AuditLog).order_by(AuditLog.id.asc())).scalars().all()
    expected_prev_hash = GENESIS_HASH
    for idx, entry in enumerate(entries):
        if entry.prev_hash != expected_prev_hash:
            return False, idx, entry.id, f"prev_hash mismatch at audit_log id={entry.id}"
        recomputed = compute_entry_hash(
            prev_hash=entry.prev_hash,
            timestamp_iso=_to_utc_iso(entry.timestamp),
            user_id_str=str(entry.user_id) if entry.user_id is not None else None,
            username=entry.username,
            role=entry.role,
            event_type_value=entry.event_type.value if isinstance(entry.event_type, AuditEventType) else str(entry.event_type),
            resource=entry.resource,
            details=entry.details,
            client_ip=entry.client_ip,
        )
        if recomputed != entry.entry_hash:
            return False, idx, entry.id, f"entry_hash mismatch at audit_log id={entry.id}"
        expected_prev_hash = entry.entry_hash

    return True, len(entries), None, None
