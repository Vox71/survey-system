import tomllib
from pathlib import Path

import psycopg
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from api_responses import router as responses_router
from api_surveys import router as surveys_router
from app_logging import log, request_context
from settings import settings
from web import router as web_router

PYPROJECT = Path(__file__).resolve().parent / "pyproject.toml"
APP_VERSION = tomllib.loads(PYPROJECT.read_text(encoding="utf-8"))["project"]["version"]

app = FastAPI(
    title="SurveyGuard API",
    description=(
        "HTTP API сервиса анкетирования SurveyGuard. "
        "Схема: /docs при APP_ENV=dev; в prod — docs/openapi.json."
    ),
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
app.include_router(surveys_router)
app.include_router(responses_router)
app.mount(
    "/static",
    StaticFiles(directory=Path(__file__).resolve().parent / "static"),
    name="static",
)
app.include_router(web_router)

TEAM_NAME = "Команда А"


class MessageResponse(BaseModel):
    message: str = Field(
        description="Приветственное сообщение", examples=["Hello World"]
    )


class HealthResponse(BaseModel):
    status: str = Field(description="Состояние приложения", examples=["healthy"])
    database: str = Field(description="Состояние базы данных", examples=["ok"])


class HealthErrorResponse(BaseModel):
    status: str = Field(description="Состояние приложения", examples=["unhealthy"])
    database: str = Field(description="Состояние базы данных", examples=["unavailable"])


class VersionResponse(BaseModel):
    version: str = Field(description="Версия приложения", examples=["0.2.0"])
    team: str = Field(description="Команда-владелец", examples=["Команда А"])


@app.get("/", tags=["system"], summary="Приветствие", response_model=MessageResponse)
async def root():
    """Корневой эндпоинт."""
    return {"message": "Hello World"}


@app.get(
    "/health",
    tags=["system"],
    summary="Проверка состояния",
    response_model=HealthResponse,
    responses={
        503: {
            "model": HealthErrorResponse,
            "description": "База данных недоступна",
            "content": {
                "application/json": {
                    "example": {"status": "unhealthy", "database": "unavailable"}
                }
            },
        }
    },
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
