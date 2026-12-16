"""API для получения определений опросов."""

from fastapi import APIRouter, HTTPException

from survey_definition import Survey, SurveyInvalid, SurveyNotFound, load_survey

router = APIRouter(tags=["surveys"])


@router.get("/api/surveys/{slug}", response_model=Survey, summary="Опрос")
def get_survey(slug: str) -> Survey:
    """Вернуть JSON опроса из surveys/<slug>.json."""
    try:
        return load_survey(slug)
    except SurveyNotFound as exc:
        raise HTTPException(status_code=404, detail="Survey not found") from exc
    except SurveyInvalid as exc:
        raise HTTPException(status_code=500, detail="Invalid survey file") from exc
