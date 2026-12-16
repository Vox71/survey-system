import psycopg
from fastapi.testclient import TestClient

from main import app
from settings import settings

client = TestClient(app)


def valid_answers() -> dict:
    return {"answers": {"b1": ["o1"], "b2": ["o1", "o2"]}}


def test_save_response() -> None:
    response = client.post("/api/surveys/demo/responses", json=valid_answers())
    assert response.status_code == 201
    submission_id = response.json()["submission_id"]

    with psycopg.connect(settings.database_url) as conn:
        rows = conn.execute(
            "SELECT block_id, option_id FROM answers "
            "WHERE submission_id = %s ORDER BY block_id, option_id",
            (submission_id,),
        ).fetchall()
    assert rows == [("b1", "o1"), ("b2", "o1"), ("b2", "o2")]


def test_invalid_single_choice() -> None:
    response = client.post(
        "/api/surveys/demo/responses",
        json={"answers": {"b1": ["o1", "o2"], "b2": ["o1"]}},
    )
    assert response.status_code == 422


def test_missing_block() -> None:
    response = client.post(
        "/api/surveys/demo/responses",
        json={"answers": {"b1": ["o1"]}},
    )
    assert response.status_code == 422


def test_unknown_survey() -> None:
    response = client.post(
        "/api/surveys/unknown/responses",
        json=valid_answers(),
    )
    assert response.status_code == 404
