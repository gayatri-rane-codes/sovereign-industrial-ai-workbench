from functools import lru_cache
from pathlib import Path
from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=REPO_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    DATABASE_URL: str = "postgresql+psycopg://workbench:workbench@127.0.0.1:5432/workbench"
    OLLAMA_BASE_URL: str = "http://127.0.0.1:11434"
    JWT_SECRET_KEY: str = "change-me-in-local-env"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    APP_ENV: str = "development"
    MAX_ITERATIONS: int = 5
    LOGIN_RATE_LIMIT_MAX_ATTEMPTS: int = 5
    LOGIN_RATE_LIMIT_WINDOW_SECONDS: int = 300
    TELEMETRY_RETENTION_PER_MACHINE: int = 5000
    SIMULATOR_AUTORUN: bool = False
    SIMULATOR_AUTORUN_INTERVAL_SECONDS: float = 5.0
    SIMULATOR_SEED: str = "workbench-sim-v1"

    @model_validator(mode="after")
    def validate_jwt_secret_length(self) -> "Settings":
        if len(self.JWT_SECRET_KEY) < 32:
            raise ValueError("JWT_SECRET_KEY must be at least 32 characters long")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
