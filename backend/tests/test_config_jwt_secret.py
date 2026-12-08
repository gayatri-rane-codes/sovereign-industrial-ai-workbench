import pytest
from pydantic import ValidationError
from app.core.config import Settings


def test_short_jwt_secret_rejected() -> None:
    with pytest.raises(ValidationError, match="32 characters"):
        Settings(_env_file=None, JWT_SECRET_KEY="too-short-secret")


def test_valid_jwt_secret_accepted() -> None:
    cfg = Settings(_env_file=None, JWT_SECRET_KEY="a" * 32)
    assert len(cfg.JWT_SECRET_KEY) >= 32
