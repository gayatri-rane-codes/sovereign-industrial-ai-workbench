from types import SimpleNamespace
from fastapi.testclient import TestClient
import httpx
from app.main import app
from app.core.database import get_db

client = TestClient(app)


def test_health_endpoint():
    res = client.get("/api/v1/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_db_health_endpoint():
    class FakeResult:
        def __init__(self, scalar_val):
            self._scalar_val = scalar_val

        def scalar(self):
            return self._scalar_val

    class FakeDB:
        def execute(self, stmt):
            sql = str(stmt)
            if "pg_extension" in sql:
                return FakeResult(True)
            return FakeResult(1)

    app.dependency_overrides[get_db] = lambda: FakeDB()
    try:
        res = client.get("/api/v1/health/db")
        assert res.status_code == 200
        assert res.json() == {"status": "ok", "db": "reachable", "pgvector": True}
    finally:
        app.dependency_overrides.clear()


def test_ollama_health_endpoint_offline_mock(monkeypatch):
    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {"models": [{"name": "qwen2.5:3b"}, {"name": "nomic-embed-text"}]}

    monkeypatch.setattr(httpx, "get", lambda *args, **kwargs: FakeResponse())
    res = client.get("/api/v1/health/ollama")
    assert res.status_code == 200
    assert res.json() == {
        "status": "ok",
        "models": ["qwen2.5:3b", "nomic-embed-text"],
    }
