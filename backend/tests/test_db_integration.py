from __future__ import annotations

import pytest
from sqlalchemy import create_engine, text

from app.core.config import settings


@pytest.mark.integration
@pytest.mark.skipif(settings.DATABASE_URL.startswith("sqlite"), reason="Requires PostgreSQL")
def test_postgres_pgvector_connection_and_extensions() -> None:
    engine = create_engine(settings.DATABASE_URL)
    with engine.connect() as conn:
        db_name = conn.execute(text("SELECT current_database()")).scalar_one()
        user_name = conn.execute(text("SELECT current_user")).scalar_one()
        exts = {
            row[0]
            for row in conn.execute(text("SELECT extname FROM pg_extension")).fetchall()
        }

    assert db_name == "workbench"
    assert user_name == "workbench"
    assert "plpgsql" in exts
    assert "vector" in exts