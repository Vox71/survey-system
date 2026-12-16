"""Выгрузка схемы OpenAPI в docs/openapi.json — работает и при APP_ENV=prod.

Запуск из корня репозитория: uv run python scripts/export_openapi.py
Нужна переменная DATABASE_URL (любое непустое значение: к базе скрипт не подключается).
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from main import app

target = ROOT / "docs" / "openapi.json"
target.parent.mkdir(exist_ok=True)
text = json.dumps(app.openapi(), ensure_ascii=False, indent=2) + "\n"
target.write_text(text, encoding="utf-8", newline="\n")
print(f"{target.relative_to(ROOT).as_posix()}: {len(text.encode())} bytes")
