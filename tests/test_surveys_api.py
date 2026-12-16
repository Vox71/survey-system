import pytest
from fastapi.testclient import TestClient

import survey_definition
from main import app
from survey_definition import SurveyInvalid, load_survey

client = TestClient(app)


def test_get_survey() -> None:
    response = client.get("/api/surveys/demo")
    assert response.status_code == 200
    assert response.json()["slug"] == "demo"
    assert len(response.json()["blocks"]) == 2


def test_unknown_survey() -> None:
    response = client.get("/api/surveys/unknown")
    assert response.status_code == 404


def test_invalid_survey_file(tmp_path, monkeypatch) -> None:
    (tmp_path / "bad.json").write_text(
        '{"slug": "bad", "version": 1, "title": "Bad", "blocks": []}',
        encoding="utf-8",
    )
    monkeypatch.setattr(survey_definition, "SURVEYS_DIR", tmp_path)
    with pytest.raises(SurveyInvalid):
        load_survey("bad")
