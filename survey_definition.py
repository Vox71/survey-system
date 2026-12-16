"""Чтение и проверка JSON-файлов опросов из папки surveys/."""

import json
import re
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, ValidationError, model_validator

SURVEYS_DIR = Path(__file__).resolve().parent / "surveys"
SLUG_RE = re.compile(r"^[a-z0-9_-]{1,64}$")


class SurveyNotFound(Exception):
    """Файл опроса не найден."""


class SurveyInvalid(Exception):
    """Файл опроса не прошёл проверку."""


class Option(BaseModel):
    id: str = Field(min_length=1)
    text: str = Field(min_length=1)


class Block(BaseModel):
    id: str = Field(min_length=1)
    type: Literal["single_choice", "multiple_choice"]
    text: str = Field(min_length=1)
    options: list[Option] = Field(min_length=2)


class Survey(BaseModel):
    slug: str = Field(min_length=1)
    version: int = Field(ge=1)
    title: str = Field(min_length=1)
    description: str = ""
    blocks: list[Block] = Field(min_length=1)

    @model_validator(mode="after")
    def check_unique_ids(self) -> "Survey":
        block_ids = [block.id for block in self.blocks]
        if len(block_ids) != len(set(block_ids)):
            raise ValueError("id блоков должны быть уникальны")
        for block in self.blocks:
            option_ids = [option.id for option in block.options]
            if len(option_ids) != len(set(option_ids)):
                raise ValueError(
                    f"id вариантов в блоке {block.id} должны быть уникальны"
                )
        return self


def load_survey(slug: str) -> Survey:
    """Прочитать surveys/<slug>.json и проверить его."""
    if not SLUG_RE.fullmatch(slug):
        raise SurveyNotFound(slug)
    path = SURVEYS_DIR / f"{slug}.json"
    if not path.is_file():
        raise SurveyNotFound(slug)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SurveyInvalid(f"{path.name}: не удалось прочитать JSON") from exc
    try:
        survey = Survey.model_validate(data)
    except ValidationError as exc:
        raise SurveyInvalid(f"{path.name}: {exc}") from exc
    if survey.slug != slug:
        raise SurveyInvalid(f"{path.name}: slug должен совпадать с именем файла")
    return survey
