"""SQLAlchemy 2.x ORM models for machines, simulator state, telemetry, alerts, and machine access."""

from datetime import date, datetime, timezone
import enum
import uuid

from sqlalchemy import (
    BigInteger, Integer,
    Boolean,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.simulator.scenarios import ScenarioMode
from app.simulator.status import SensorHealthStatus


class AlertSeverity(str, enum.Enum):
    """Alert severity levels matching sensor health escalation."""

    WARNING = "WARNING"
    CRITICAL = "CRITICAL"


class AlertState(str, enum.Enum):
    """Lifecycle state of a machine sensor alert."""

    ACTIVE = "ACTIVE"
    CLEARED = "CLEARED"


class Machine(Base):
    """Registered industrial asset and active simulation scenario state."""

    __tablename__ = "machines"

    machine_id: Mapped[str] = mapped_column(Text, primary_key=True)
    display_name: Mapped[str] = mapped_column(String(200), nullable=False)
    machine_type: Mapped[str] = mapped_column(String(120), nullable=False)
    department: Mapped[str] = mapped_column(String(120), nullable=False)
    current_scenario: Mapped[ScenarioMode] = mapped_column(
        Enum(ScenarioMode, name="scenario_mode", create_type=False),
        nullable=False,
        default=ScenarioMode.NORMAL,
    )
    scenario_start_tick: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )


class SimulatorState(Base):
    """Single-row simulation clock state."""

    __tablename__ = "simulator_state"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    global_tick: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class TelemetryReading(Base):
    """Persisted multi-sensor reading for a machine at a simulation tick."""

    __tablename__ = "telemetry_readings"
    __table_args__ = (
        UniqueConstraint("machine_id", "tick", name="uq_telemetry_readings_machine_tick"),
        Index("ix_telemetry_readings_machine_tick_desc", "machine_id", "tick"),
    )

    id: Mapped[int] = mapped_column(Integer().with_variant(BigInteger, "postgresql"), primary_key=True, autoincrement=True)
    machine_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("machines.machine_id", ondelete="CASCADE"),
        nullable=False,
    )
    tick: Mapped[int] = mapped_column(Integer, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    temperature: Mapped[float] = mapped_column(Float, nullable=False)
    vibration: Mapped[float] = mapped_column(Float, nullable=False)
    pressure: Mapped[float] = mapped_column(Float, nullable=False)
    rpm: Mapped[float] = mapped_column(Float, nullable=False)
    motor_current: Mapped[float] = mapped_column(Float, nullable=False)
    overall_status: Mapped[SensorHealthStatus] = mapped_column(
        Enum(SensorHealthStatus, name="sensor_health_status", create_type=False),
        nullable=False,
    )
    sensor_statuses: Mapped[dict[str, str]] = mapped_column(JSONB, nullable=False)


class Alert(Base):
    """Threshold alert for a specific machine and sensor."""

    __tablename__ = "alerts"
    __table_args__ = (
        Index("ix_alerts_machine_state_sensor", "machine_id", "state", "sensor"),
    )

    id: Mapped[int] = mapped_column(Integer().with_variant(BigInteger, "postgresql"), primary_key=True, autoincrement=True)
    machine_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("machines.machine_id", ondelete="CASCADE"),
        nullable=False,
    )
    sensor: Mapped[str] = mapped_column(String(64), nullable=False)
    severity: Mapped[AlertSeverity] = mapped_column(
        Enum(AlertSeverity, name="alert_severity", create_type=False),
        nullable=False,
    )
    state: Mapped[AlertState] = mapped_column(
        Enum(AlertState, name="alert_state", create_type=False),
        nullable=False,
        default=AlertState.ACTIVE,
    )
    opened_tick: Mapped[int] = mapped_column(Integer, nullable=False)
    opened_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    cleared_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    peak_value: Mapped[float] = mapped_column(Float, nullable=False)
    threshold: Mapped[float] = mapped_column(Float, nullable=False)


class UserMachineAccess(Base):
    """Explicit machine assignment for non-ADMIN users."""

    __tablename__ = "user_machine_access"
    __table_args__ = (
        UniqueConstraint("user_id", "machine_id", name="uq_user_machine_access_user_machine"),
    )

    id: Mapped[int] = mapped_column(Integer().with_variant(BigInteger, "postgresql"), primary_key=True, autoincrement=True)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    machine_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("machines.machine_id", ondelete="CASCADE"),
        nullable=False,
    )


class MachineEventType(str, enum.Enum):
    SCENARIO_INJECTED = "SCENARIO_INJECTED"
    SCENARIO_CLEARED = "SCENARIO_CLEARED"
    ALERT_OPENED = "ALERT_OPENED"
    ALERT_ESCALATED = "ALERT_ESCALATED"
    ALERT_CLEARED = "ALERT_CLEARED"


class ErrorLogLevel(str, enum.Enum):
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"


class MaintenanceWorkType(str, enum.Enum):
    INSPECTION = "INSPECTION"
    REPLACEMENT = "REPLACEMENT"
    LUBRICATION = "LUBRICATION"
    CALIBRATION = "CALIBRATION"
    REPAIR = "REPAIR"


class MachineEvent(Base):
    __tablename__ = "machine_events"
    __table_args__ = (
        Index("ix_machine_events_machine_tick_desc", "machine_id", "tick"),
    )

    id: Mapped[int] = mapped_column(Integer().with_variant(BigInteger, "postgresql"), primary_key=True, autoincrement=True)
    machine_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("machines.machine_id", ondelete="CASCADE"),
        nullable=False,
    )
    tick: Mapped[int] = mapped_column(Integer, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    event_type: Mapped[MachineEventType] = mapped_column(
        Enum(MachineEventType, name="machine_event_type", create_type=False),
        nullable=False,
    )
    details: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    actor: Mapped[str] = mapped_column(String(120), nullable=False)


class ErrorLog(Base):
    __tablename__ = "error_logs"
    __table_args__ = (
        Index("ix_error_logs_machine_tick_desc", "machine_id", "tick"),
        Index("ix_error_logs_machine_level", "machine_id", "level"),
    )

    id: Mapped[int] = mapped_column(Integer().with_variant(BigInteger, "postgresql"), primary_key=True, autoincrement=True)
    machine_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("machines.machine_id", ondelete="CASCADE"),
        nullable=False,
    )
    tick: Mapped[int] = mapped_column(Integer, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    level: Mapped[ErrorLogLevel] = mapped_column(
        Enum(ErrorLogLevel, name="error_log_level", create_type=False),
        nullable=False,
    )
    code: Mapped[str] = mapped_column(String(64), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    source: Mapped[str] = mapped_column(String(64), nullable=False)


class MaintenanceHistory(Base):
    __tablename__ = "maintenance_history"
    __table_args__ = (
        UniqueConstraint("machine_id", "performed_on", "work_type", name="uq_maintenance_history_machine_date_type"),
        Index("ix_maintenance_history_machine_date", "machine_id", "performed_on"),
    )

    id: Mapped[int] = mapped_column(Integer().with_variant(BigInteger, "postgresql"), primary_key=True, autoincrement=True)
    machine_id: Mapped[str] = mapped_column(
        Text,
        ForeignKey("machines.machine_id", ondelete="CASCADE"),
        nullable=False,
    )
    performed_on: Mapped[date] = mapped_column(nullable=False)
    work_type: Mapped[MaintenanceWorkType] = mapped_column(
        Enum(MaintenanceWorkType, name="maintenance_work_type", create_type=False),
        nullable=False,
    )
    technician: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    parts_replaced: Mapped[str] = mapped_column(Text, nullable=False)
