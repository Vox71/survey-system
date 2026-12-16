import tomllib
from pathlib import Path

import psycopg
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app_logging import log, request_context
from settings import settings

PYPROJECT = Path(__file__).resolve().parent / "pyproject.toml"
APP_VERSION = tomllib.loads(PYPROJECT.read_text(encoding="utf-8"))["project"]["version"]

app = FastAPI(
    title="SurveyGuard API",
    description="HTTP API сервиса анкетирования SurveyGuard.",
    version=APP_VERSION,
    openapi_tags=[
        {"name": "system", "description": "Служебные эндпоинты."},
    ],
    # Документация API — только в dev
    docs_url="/docs" if settings.app_env == "dev" else None,
    redoc_url="/redoc" if settings.app_env == "dev" else None,
    openapi_url="/openapi.json" if settings.app_env == "dev" else None,
)

app.middleware("http")(request_context)

TEAM_NAME = "Команда А"


class MessageResponse(BaseModel):
    message: str


class HealthResponse(BaseModel):
    status: str
    database: str


class VersionResponse(BaseModel):
    version: str
    team: str


@app.get("/", tags=["system"], summary="Приветствие", response_model=MessageResponse)
async def root():
    """Корневой эндпоинт."""
    return {"message": "Hello World"}


@app.get(
    "/health",
    tags=["system"],
    summary="Проверка состояния",
    response_model=HealthResponse,
)
def health_check():
    """Приложение работает и база данных отвечает на запрос."""
    try:
        with psycopg.connect(
            settings.database_url, connect_timeout=settings.db_connect_timeout
        ) as conn:
            conn.execute("SELECT 1")
    except psycopg.Error as exc:
        log.warning("database unavailable", error=str(exc))
        return JSONResponse(
            status_code=503,
            content={"status": "unhealthy", "database": "unavailable"},
        )
    return {"status": "healthy", "database": "ok"}


@app.get(
    "/version",
    tags=["system"],
    summary="Версия приложения",
    response_model=VersionResponse,
)
async def version():
    """Версия приложения и команда-владелец."""
    return {"version": app.version, "team": TEAM_NAME}
