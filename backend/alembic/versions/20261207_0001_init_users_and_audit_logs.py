from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20261207_0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'user_role') THEN
                CREATE TYPE user_role AS ENUM ('VIEWER', 'ENGINEER', 'ADMIN');
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'audit_event_type') THEN
                CREATE TYPE audit_event_type AS ENUM (
                    'LOGIN_SUCCESS',
                    'LOGIN_FAILURE',
                    'LOGOUT',
                    'USER_CREATED',
                    'USER_UPDATED',
                    'QUERY',
                    'TOOL_EXECUTED',
                    'DOCUMENT_ACCESSED',
                    'ACCESS_DENIED'
                );
            END IF;
        END
        $$;
        """
    )

    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("username", sa.String(length=120), nullable=False, unique=True),
        sa.Column("full_name", sa.String(length=200), nullable=False),
        sa.Column(
            "role",
            postgresql.ENUM("VIEWER", "ENGINEER", "ADMIN", name="user_role", create_type=False),
            nullable=False,
        ),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_users_username", "users", ["username"], unique=True)

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True, nullable=False),
        sa.Column(
            "timestamp",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("username", sa.String(length=120), nullable=True),
        sa.Column("role", sa.String(length=32), nullable=True),
        sa.Column(
            "event_type",
            postgresql.ENUM(
                "LOGIN_SUCCESS",
                "LOGIN_FAILURE",
                "LOGOUT",
                "USER_CREATED",
                "USER_UPDATED",
                "QUERY",
                "TOOL_EXECUTED",
                "DOCUMENT_ACCESSED",
                "ACCESS_DENIED",
                name="audit_event_type",
                create_type=False,
            ),
            nullable=False,
        ),
        sa.Column("resource", sa.String(length=255), nullable=True),
        sa.Column("details", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("client_ip", sa.String(length=64), nullable=True),
        sa.Column("prev_hash", sa.String(length=64), nullable=False),
        sa.Column("entry_hash", sa.String(length=64), nullable=False, unique=True),
    )

    op.execute(
        """
        CREATE OR REPLACE FUNCTION prevent_audit_log_mutation()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $$
        BEGIN
            RAISE EXCEPTION 'audit_logs is immutable: % operations are forbidden', TG_OP;
        END;
        $$;

        DROP TRIGGER IF EXISTS trg_audit_logs_no_update_delete ON audit_logs;
        CREATE TRIGGER trg_audit_logs_no_update_delete
        BEFORE UPDATE OR DELETE ON audit_logs
        FOR EACH ROW
        EXECUTE FUNCTION prevent_audit_log_mutation();
        """
    )


def downgrade() -> None:
    op.execute(
        """
        DROP TRIGGER IF EXISTS trg_audit_logs_no_update_delete ON audit_logs;
        DROP FUNCTION IF EXISTS prevent_audit_log_mutation();
        """
    )
    op.drop_table("audit_logs")
    op.drop_index("ix_users_username", table_name="users")
    op.drop_table("users")
    op.execute(
        """
        DROP TYPE IF EXISTS audit_event_type;
        DROP TYPE IF EXISTS user_role;
        """
    )
