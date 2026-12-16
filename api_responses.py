"""API для сохранения ответов на опрос."""

import psycopg
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from settings import settings
from survey_definition import Survey, SurveyInvalid, SurveyNotFound, load_survey

router = APIRouter(tags=["responses"])


class SubmissionIn(BaseModel):
    answers: dict[str, list[str]]


def check_answers(survey: Survey, answers: dict[str, list[str]]) -> None:
    """Проверить, что ответы заполнены по правилам опроса."""
    known_blocks = {block.id for block in survey.blocks}
    unknown_blocks = set(answers) - known_blocks
    if unknown_blocks:
        raise HTTPException(
            status_code=422,
            detail=f"Unknown block: {min(unknown_blocks)}",
        )

    for block in survey.blocks:
        selected = answers.get(block.id, [])
        if not selected:
            raise HTTPException(status_code=422, detail=f"Block {block.id} is required")
        if len(selected) != len(set(selected)):
            raise HTTPException(
                status_code=422, detail=f"Duplicate option in block {block.id}"
            )
        option_ids = {option.id for option in block.options}
        if any(option_id not in option_ids for option_id in selected):
            raise HTTPException(
                status_code=422, detail=f"Unknown option in block {block.id}"
            )
        if block.type == "single_choice" and len(selected) != 1:
            raise HTTPException(
                status_code=422, detail=f"Block {block.id} expects one option"
            )


@router.post("/api/surveys/{slug}/responses", status_code=201)
def save_response(slug: str, payload: SubmissionIn) -> dict[str, int]:
    """Проверить ответы и сохранить одну отправку в БД."""
    try:
        survey = load_survey(slug)
    except SurveyNotFound as exc:
        raise HTTPException(status_code=404, detail="Survey not found") from exc
    except SurveyInvalid as exc:
        raise HTTPException(status_code=500, detail="Invalid survey file") from exc

    check_answers(survey, payload.answers)

    rows = [
        (block_id, option_id)
        for block_id, option_ids in payload.answers.items()
        for option_id in option_ids
    ]

    try:
        with psycopg.connect(settings.database_url) as conn, conn.cursor() as cur:
            cur.execute(
                "INSERT INTO submissions (survey_slug, survey_version) "
                "VALUES (%s, %s) RETURNING id",
                (survey.slug, survey.version),
            )
            row = cur.fetchone()
            if row is None:
                raise HTTPException(status_code=500, detail="Could not save response")
            submission_id = row[0]
            cur.executemany(
                "INSERT INTO answers (submission_id, block_id, option_id) "
                "VALUES (%s, %s, %s)",
                [(submission_id, block_id, option_id) for block_id, option_id in rows],
            )
    except psycopg.Error as exc:
        raise HTTPException(status_code=500, detail="Could not save response") from exc

    return {"submission_id": submission_id}
