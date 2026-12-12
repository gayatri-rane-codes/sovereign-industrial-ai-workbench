import enum
import uuid
from datetime import datetime, timezone

from sqlalchemy import event, text, BigInteger, Boolean, DateTime, Enum, ForeignKey, String, Text, Uuid, Integer
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class UserRole(str, enum.Enum):
    VIEWER = "VIEWER"
    ENGINEER = "ENGINEER"
    ADMIN = "ADMIN"


class AuditEventType(str, enum.Enum):
    LOGIN_SUCCESS = "LOGIN_SUCCESS"
    LOGIN_FAILURE = "LOGIN_FAILURE"
    LOGOUT = "LOGOUT"
    USER_CREATED = "USER_CREATED"
    USER_UPDATED = "USER_UPDATED"
    QUERY = "QUERY"
    TOOL_EXECUTED = "TOOL_EXECUTED"
    DOCUMENT_ACCESSED = "DOCUMENT_ACCESSED"
    ACCESS_DENIED = "ACCESS_DENIED"


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    username: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole, name="user_role", create_type=False),
        nullable=False,
        default=UserRole.VIEWER,
    )
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer().with_variant(BigInteger, "postgresql"), primary_key=True, autoincrement=True)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    username: Mapped[str | None] = mapped_column(String(120), nullable=True)
    role: Mapped[str | None] = mapped_column(String(32), nullable=True)
    event_type: Mapped[AuditEventType] = mapped_column(
        Enum(AuditEventType, name="audit_event_type", create_type=False),
        nullable=False,
    )
    resource: Mapped[str | None] = mapped_column(String(255), nullable=True)
    details: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    client_ip: Mapped[str | None] = mapped_column(String(64), nullable=True)
    prev_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    entry_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)

@event.listens_for(AuditLog.__table__, "after_create")
def _create_sqlite_audit_triggers(target, connection, **kw) -> None:
    if connection.dialect.name == "sqlite":
        connection.execute(
            text(
                "CREATE TRIGGER IF NOT EXISTS trg_audit_logs_no_update "
                "BEFORE UPDATE ON audit_logs "
                "BEGIN "
                "SELECT RAISE(ABORT, 'audit_logs is immutable: UPDATE operations are forbidden'); "
                "END;"
            )
        )
        connection.execute(
            text(
                "CREATE TRIGGER IF NOT EXISTS trg_audit_logs_no_delete "
                "BEFORE DELETE ON audit_logs "
                "BEGIN "
                "SELECT RAISE(ABORT, 'audit_logs is immutable: DELETE operations are forbidden'); "
                "END;"
            )
        )

_SQLITE_NO_UPDATE_SQL = (
    "CREATE TRIGGER IF NOT EXISTS trg_audit_logs_no_update "
    "BEFORE UPDATE ON audit_logs "
    "BEGIN "
    "SELECT RAISE(ABORT, 'audit_logs is immutable: UPDATE operations are forbidden'); "
    "END;"
)

_SQLITE_NO_DELETE_SQL = (
    "CREATE TRIGGER IF NOT EXISTS trg_audit_logs_no_delete "
    "BEFORE DELETE ON audit_logs "
    "BEGIN "
    "SELECT RAISE(ABORT, 'audit_logs is immutable: DELETE operations are forbidden'); "
    "END;"
)


def disable_audit_immutability_triggers(conn) -> None:
    dialect = conn.dialect.name
    if dialect == "postgresql":
        conn.exec_driver_sql("ALTER TABLE audit_logs DISABLE TRIGGER trg_audit_logs_no_update_delete")
    elif dialect == "sqlite":
        conn.exec_driver_sql("DROP TRIGGER IF EXISTS trg_audit_logs_no_update")
        conn.exec_driver_sql("DROP TRIGGER IF EXISTS trg_audit_logs_no_delete")


def enable_audit_immutability_triggers(conn) -> None:
    dialect = conn.dialect.name
    if dialect == "postgresql":
        conn.exec_driver_sql("ALTER TABLE audit_logs ENABLE TRIGGER trg_audit_logs_no_update_delete")
    elif dialect == "sqlite":
        conn.exec_driver_sql(_SQLITE_NO_UPDATE_SQL)
        conn.exec_driver_sql(_SQLITE_NO_DELETE_SQL)


@event.listens_for(AuditLog.__table__, "after_create")
def _on_audit_log_after_create(target, connection, **kw) -> None:
    if connection.dialect.name == "sqlite":
        enable_audit_immutability_triggers(connection)
