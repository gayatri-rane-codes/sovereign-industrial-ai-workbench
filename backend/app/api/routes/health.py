from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session
import httpx
from app.core.config import settings
from app.core.database import get_db

router = APIRouter(prefix="/api/v1/health", tags=["health"])


@router.get("")
def health_status() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/db")
def db_health(db: Session = Depends(get_db)) -> dict[str, object]:
    db.execute(text("SELECT 1"))
    has_vector = db.execute(
        text("SELECT EXISTS(SELECT 1 FROM pg_extension WHERE extname = 'vector')")
    ).scalar()
    return {"status": "ok", "db": "reachable", "pgvector": bool(has_vector)}


@router.get("/ollama")
def ollama_health() -> dict[str, object]:
    url = f"{settings.OLLAMA_BASE_URL.rstrip('/')}/api/tags"
    try:
        resp = httpx.get(url, timeout=3.0)
        resp.raise_for_status()
        data = resp.json()
        models = [m.get("name", "") for m in data.get("models", []) if m.get("name")]
        return {"status": "ok", "models": models}
    except httpx.HTTPError as exc:
        return {"status": "degraded", "models": [], "detail": str(exc)}
