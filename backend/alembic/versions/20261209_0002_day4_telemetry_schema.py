"""Add machines, simulator_state, telemetry_readings, alerts, and user_machine_access."""

from datetime import datetime, timezone
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "20261209_0002_day4_telemetry_schema"
down_revision = "20261207_0001"
branch_labels = None
depends_on = None

SEED_MACHINES = [
    ("CNC-001", "CNC Machining Center 01", "CNC machine", "Machining Line A", "NORMAL", 0),
    ("CNC-002", "CNC Machining Center 02", "CNC machine", "Machining Line A", "NORMAL", 0),
    ("PRESS-001", "Hydraulic Press 01", "hydraulic press", "Stamping Bay", "NORMAL", 0),
    ("PUMP-001", "Centrifugal Pump 01", "centrifugal pump", "Coolant Utility", "NORMAL", 0),
    ("MOTOR-001", "Induction Motor 01", "induction motor", "Drive Utility", "NORMAL", 0),
]


def upgrade() -> None:
    scenario_mode_enum = sa.Enum(
        "NORMAL",
        "OVERHEATING",
        "HIGH_VIBRATION",
        "LOW_PRESSURE",
        "MOTOR_OVERCURRENT",
        "COMBINED_OVERHEATING_VIBRATION",
        name="scenario_mode",
    )
    sensor_health_status_enum = sa.Enum(
        "NORMAL",
        "WARNING",
        "CRITICAL",
        name="sensor_health_status",
    )
    alert_severity_enum = sa.Enum(
        "WARNING",
        "CRITICAL",
        name="alert_severity",
    )
    alert_state_enum = sa.Enum(
        "ACTIVE",
        "CLEARED",
        name="alert_state",
    )

    scenario_mode_enum.create(op.get_bind(), checkfirst=True)
    sensor_health_status_enum.create(op.get_bind(), checkfirst=True)
    alert_severity_enum.create(op.get_bind(), checkfirst=True)
    alert_state_enum.create(op.get_bind(), checkfirst=True)

    scenario_mode_col = sa.Enum(
        "NORMAL",
        "OVERHEATING",
        "HIGH_VIBRATION",
        "LOW_PRESSURE",
        "MOTOR_OVERCURRENT",
        "COMBINED_OVERHEATING_VIBRATION",
        name="scenario_mode",
        create_type=False,
    )
    sensor_health_status_col = sa.Enum(
        "NORMAL",
        "WARNING",
        "CRITICAL",
        name="sensor_health_status",
        create_type=False,
    )
    alert_severity_col = sa.Enum(
        "WARNING",
        "CRITICAL",
        name="alert_severity",
        create_type=False,
    )
    alert_state_col = sa.Enum(
        "ACTIVE",
        "CLEARED",
        name="alert_state",
        create_type=False,
    )

    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'scenario_mode') THEN
                CREATE TYPE scenario_mode AS ENUM (
                    'NORMAL',
                    'OVERHEATING',
                    'HIGH_VIBRATION',
                    'LOW_PRESSURE',
                    'MOTOR_OVERCURRENT',
                    'COMBINED_OVERHEATING_VIBRATION'
                );
            END IF;
        END
        $$;
        """
    )
    op.create_table(
        "machines",
        sa.Column("machine_id", sa.Text(), nullable=False),
        sa.Column("display_name", sa.String(length=200), nullable=False),
        sa.Column("machine_type", sa.String(length=120), nullable=False),
        sa.Column("department", sa.String(length=120), nullable=False),
        sa.Column("current_scenario", scenario_mode_col, nullable=False, server_default="NORMAL"),
        sa.Column("scenario_start_tick", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("machine_id"),
    )

    op.create_table(
        "simulator_state",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("global_tick", sa.Integer(), nullable=False, server_default="0"),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "telemetry_readings",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("machine_id", sa.Text(), nullable=False),
        sa.Column("tick", sa.Integer(), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("temperature", sa.Float(), nullable=False),
        sa.Column("vibration", sa.Float(), nullable=False),
        sa.Column("pressure", sa.Float(), nullable=False),
        sa.Column("rpm", sa.Float(), nullable=False),
        sa.Column("motor_current", sa.Float(), nullable=False),
        sa.Column("overall_status", sensor_health_status_col, nullable=False),
        sa.Column("sensor_statuses", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.ForeignKeyConstraint(["machine_id"], ["machines.machine_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("machine_id", "tick", name="uq_telemetry_readings_machine_tick"),
    )
    op.create_index(
        "ix_telemetry_readings_machine_tick_desc",
        "telemetry_readings",
        ["machine_id", sa.text("tick DESC")],
        unique=False,
    )

    op.create_table(
        "alerts",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("machine_id", sa.Text(), nullable=False),
        sa.Column("sensor", sa.String(length=64), nullable=False),
        sa.Column("severity", alert_severity_col, nullable=False),
        sa.Column("state", alert_state_col, nullable=False, server_default="ACTIVE"),
        sa.Column("opened_tick", sa.Integer(), nullable=False),
        sa.Column("opened_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("cleared_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("peak_value", sa.Float(), nullable=False),
        sa.Column("threshold", sa.Float(), nullable=False),
        sa.ForeignKeyConstraint(["machine_id"], ["machines.machine_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_alerts_machine_state_sensor",
        "alerts",
        ["machine_id", "state", "sensor"],
        unique=False,
    )
    op.create_index(
        "uq_alerts_one_active_per_machine_sensor",
        "alerts",
        ["machine_id", "sensor"],
        unique=True,
        postgresql_where=sa.text("state = 'ACTIVE'"),
    )

    op.create_table(
        "user_machine_access",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("machine_id", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(["machine_id"], ["machines.machine_id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "machine_id", name="uq_user_machine_access_user_machine"),
    )

    now = datetime.now(timezone.utc)
    machines_table = sa.table(
        "machines",
        sa.column("machine_id", sa.Text()),
        sa.column("display_name", sa.String()),
        sa.column("machine_type", sa.String()),
        sa.column("department", sa.String()),
        sa.column("current_scenario", sa.String()),
        sa.column("scenario_start_tick", sa.Integer()),
        sa.column("created_at", sa.DateTime(timezone=True)),
    )
    op.bulk_insert(
        machines_table,
        [
            {
                "machine_id": mid,
                "display_name": dname,
                "machine_type": mtype,
                "department": dept,
                "current_scenario": scen,
                "scenario_start_tick": start_tick,
                "created_at": now,
            }
            for (mid, dname, mtype, dept, scen, start_tick) in SEED_MACHINES
        ],
    )

    sim_state_table = sa.table(
        "simulator_state",
        sa.column("id", sa.Integer()),
        sa.column("global_tick", sa.Integer()),
    )
    op.bulk_insert(sim_state_table, [{"id": 1, "global_tick": 0}])


def downgrade() -> None:
    op.drop_table("user_machine_access")
    op.drop_index("uq_alerts_one_active_per_machine_sensor", table_name="alerts")
    op.drop_index("ix_alerts_machine_state_sensor", table_name="alerts")
    op.drop_table("alerts")
    op.drop_index("ix_telemetry_readings_machine_tick_desc", table_name="telemetry_readings")
    op.drop_table("telemetry_readings")
    op.drop_table("simulator_state")
    op.drop_table("machines")

    bind = op.get_bind()
    sa.Enum(name="alert_state").drop(bind, checkfirst=True)
    sa.Enum(name="alert_severity").drop(bind, checkfirst=True)
    sa.Enum(name="sensor_health_status").drop(bind, checkfirst=True)
    sa.Enum(name="scenario_mode").drop(bind, checkfirst=True)
