from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_survey_page() -> None:
    response = client.get("/surveys/demo")
    assert response.status_code == 200
    assert "survey.js" in response.text


def test_static_js() -> None:
    response = client.get("/static/survey.js")
    assert response.status_code == 200
