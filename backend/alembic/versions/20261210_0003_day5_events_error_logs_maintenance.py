from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "20261210_0003"
down_revision: Union[str, None] = "20261209_0002_day4_telemetry_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("""DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'machine_event_type') THEN CREATE TYPE machine_event_type AS ENUM ('SCENARIO_INJECTED', 'SCENARIO_CLEARED', 'ALERT_OPENED', 'ALERT_ESCALATED', 'ALERT_CLEARED'); END IF; IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'error_log_level') THEN CREATE TYPE error_log_level AS ENUM ('INFO', 'WARNING', 'ERROR'); END IF; IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'maintenance_work_type') THEN CREATE TYPE maintenance_work_type AS ENUM ('INSPECTION', 'REPLACEMENT', 'LUBRICATION', 'CALIBRATION', 'REPAIR'); END IF; END $$;""")
    op.create_table(
        "machine_events",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("machine_id", sa.Text(), nullable=False),
        sa.Column("tick", sa.Integer(), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("event_type", postgresql.ENUM('SCENARIO_INJECTED', 'SCENARIO_CLEARED', 'ALERT_OPENED', 'ALERT_ESCALATED', 'ALERT_CLEARED', name='machine_event_type', create_type=False), nullable=False),
        sa.Column("details", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("actor", sa.String(length=120), nullable=False),
        sa.ForeignKeyConstraint(["machine_id"], ["machines.machine_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_machine_events_machine_tick_desc", "machine_events", ["machine_id", "tick"], unique=False)
    op.create_table(
        "error_logs",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("machine_id", sa.Text(), nullable=False),
        sa.Column("tick", sa.Integer(), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("level", postgresql.ENUM('INFO', 'WARNING', 'ERROR', name='error_log_level', create_type=False), nullable=False),
        sa.Column("code", sa.String(length=64), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("source", sa.String(length=64), nullable=False),
        sa.ForeignKeyConstraint(["machine_id"], ["machines.machine_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_error_logs_machine_tick_desc", "error_logs", ["machine_id", "tick"], unique=False)
    op.create_index("ix_error_logs_machine_level", "error_logs", ["machine_id", "level"], unique=False)
    op.create_table(
        "maintenance_history",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("machine_id", sa.Text(), nullable=False),
        sa.Column("performed_on", sa.Date(), nullable=False),
        sa.Column("work_type", postgresql.ENUM('INSPECTION', 'REPLACEMENT', 'LUBRICATION', 'CALIBRATION', 'REPAIR', name='maintenance_work_type', create_type=False), nullable=False),
        sa.Column("technician", sa.String(length=120), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("parts_replaced", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(["machine_id"], ["machines.machine_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("machine_id", "performed_on", "work_type", name="uq_maintenance_history_machine_date_type"),
    )
    op.create_index("ix_maintenance_history_machine_date", "maintenance_history", ["machine_id", "performed_on"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_maintenance_history_machine_date", table_name="maintenance_history")
    op.drop_table("maintenance_history")
    op.drop_index("ix_error_logs_machine_level", table_name="error_logs")
    op.drop_index("ix_error_logs_machine_tick_desc", table_name="error_logs")
    op.drop_table("error_logs")
    op.drop_index("ix_machine_events_machine_tick_desc", table_name="machine_events")
    op.drop_table("machine_events")
    op.execute("DROP TYPE IF EXISTS maintenance_work_type;")
    op.execute("DROP TYPE IF EXISTS error_log_level;")
    op.execute("DROP TYPE IF EXISTS machine_event_type;")
