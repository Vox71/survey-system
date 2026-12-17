"""Веб-страница опроса."""

from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import FileResponse

router = APIRouter()
STATIC_DIR = Path(__file__).resolve().parent / "static"


@router.get("/surveys/{slug}", include_in_schema=False)
def survey_page(slug: str) -> FileResponse:
    """Отдать HTML-страницу; сам опрос она загрузит через API."""
    return FileResponse(STATIC_DIR / "survey.html")
