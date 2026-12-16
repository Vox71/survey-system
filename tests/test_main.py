import psycopg
import pytest
from fastapi.testclient import TestClient

from main import app
from settings import settings

client = TestClient(app)

# Адрес, по которому базы заведомо нет: порт 1 на этом компьютере
UNREACHABLE_DATABASE_URL = "postgresql://127.0.0.1:1/postgres"


def test_root() -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Hello World"}


def test_request_id_is_returned() -> None:
    response = client.get("/", headers={"X-Request-ID": "test-1"})
    assert response.status_code == 200
    assert response.headers["x-request-id"] == "test-1"


def test_request_id_is_generated() -> None:
    response = client.get("/")
    assert response.status_code == 200
    value = response.headers["x-request-id"]
    assert len(value) == 32
    assert all(char in "0123456789abcdef" for char in value)


def test_version() -> None:
    response = client.get("/version")
    assert response.status_code == 200
    assert response.json()["version"] == app.version


def test_health_ok() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["database"] == "ok"


def test_health_database_unavailable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "database_url", UNREACHABLE_DATABASE_URL)
    response = client.get("/health")
    assert response.status_code == 503
    assert response.json()["database"] == "unavailable"


def test_migrations_applied() -> None:
    with psycopg.connect(settings.database_url, connect_timeout=3) as conn:
        rows = conn.execute(
            "SELECT table_name FROM information_schema.tables"
            " WHERE table_schema = 'public'"
        ).fetchall()
    tables = {row[0] for row in rows}
    assert {"alembic_version", "surveys"} <= tables
