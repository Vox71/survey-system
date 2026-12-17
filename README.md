# SurveyGuard

Учебный сервис анкетирования. Целевая функция — автоматическая фильтрация аномалий: выбросов и вбросов в голосовании, активности ботов и недобросовестного заполнения. В текущей версии 0.2.0 реализован MVP проведения опросов: JSON-файлы опросов в репозитории, веб-страница с блоками и вариантами ответа, сохранение отправок в PostgreSQL, HTTP API, миграции Alembic, структурированные логи, CI/CD и деплой. ML-фильтрация, отдельный ML-сервис, Redis, аналитика и расширенный интерфейс — следующие этапы.

## Команда

- Волков Михаил — Product Owner, Backend Developer
- Елизавета Тропина — ML Engineer
- Иван Савчук — Frontend Developer

## Стек технологий

**Backend**
- Python 3.11, FastAPI, uvicorn
- PostgreSQL 16, psycopg 3, SQLAlchemy 2.1 + Alembic
- pydantic-settings, structlog
- uv

**Инфраструктура**
- Docker + Docker Compose v2
- GitHub Actions: `lint`, `secrets`, `test`, `build`, `publish`
- GHCR, Caddy 2.11.9, pre-commit + gitleaks

**Интерфейс**
- HTML, CSS, vanilla JavaScript без сборки

**Тестирование**
- pytest, pytest-cov

## Архитектура

```text
Браузер
  ├─ GET /surveys/{slug}  → app (HTML-страница) → GET /api/surveys/{slug} → surveys/{slug}.json
  └─ POST /api/surveys/{slug}/responses → app → PostgreSQL 16 (submissions, answers)

Сервер: Caddy 80/443 → app:8000 → PostgreSQL 16
CI/CD:  push/PR → lint, secrets, test, build; push в main → publish sha-<SHA> в GHCR
```

Backend и база — сервисы `app` и `db` в `compose.yaml`; на сервере перед ними стоит reverse-proxy Caddy, наружу опубликованы только его порты. Деплой — вручную скриптом `deploy/deploy.sh` (способ A из [ADR 006](docs/adr/006-production-environment.md)). Определения опросов лежат в `surveys/*.json`, результаты — в таблицах `submissions` и `answers`.

## Статус

Версия **0.2.0**. Реализованы эндпоинты `GET /`, `GET /health`, `GET /version`, выдача опроса `GET /api/surveys/{slug}`, сохранение ответов `POST /api/surveys/{slug}/responses`, веб-страница `/surveys/{slug}`, подключение к PostgreSQL, миграции `surveys`, `submissions` и `answers`, JSON-логи с `X-Request-ID`, CI и публикация образа. ML-фильтрация, Redis, отдельный ML-сервис, аналитика и дашборд пока не реализованы.

## Запуск через Docker Compose

**Нужно до шага 1:** Git; Docker с Compose v2 (`docker compose version` отвечает); свободный порт 8000 (его можно изменить переменной `APP_PORT`). Команды — для bash (macOS, Linux, Git Bash); отличия Windows PowerShell указаны отдельно.

1. Склонировать репозиторий и перейти в папку:

   ```bash
   git clone https://github.com/Vox71/survey-system.git
   cd survey-system
   ```

   **Ожидаемый вывод:** `Cloning into 'survey-system'...`. **Проверка:** `git ls-files .env.example compose.yaml` выводит оба имени.

2. Создать `.env` из примера:

   ```bash
   cp .env.example .env
   # Windows PowerShell: Copy-Item .env.example .env
   ```

   В `.env` заменить `changeme` на свой пароль базы — латинские буквы и цифры. **Проверка:** `grep -c '^POSTGRES_PASSWORD=changeme' .env` выводит `0` (PowerShell: `(Select-String -Path .env -Pattern '^POSTGRES_PASSWORD=changeme').Count` выводит `0`).

3. Собрать и поднять стек:

   ```bash
   docker compose up --build -d
   ```

   **Ожидаемый вывод:** строки `Container ... Started` для `app` и `db`; первая сборка скачивает базовые образы — до нескольких минут. **Проверка:** `docker compose ps` — `app` и `db` в состоянии `(healthy)`, у `app` опубликован порт `8000`.

4. Применить миграции к пустой базе:

   ```bash
   docker compose run --rm app alembic upgrade head
   ```

   **Ожидаемый вывод:** `Running upgrade -> 81597f01380f, create surveys table` и `Running upgrade 81597f01380f -> b7e1a2c3d4f5, create submissions and answers tables`. Сейчас это ручной шаг: сервис `migrate` в `compose.yaml` ещё не добавлен ([ADR 005](docs/adr/005-testing-and-build.md), п. 2; перенос в старт — ДЗ 2).

5. Проверить приложение:

   ```bash
   curl http://localhost:8000/health
   # Windows PowerShell: curl.exe http://localhost:8000/health
   ```

   **Ожидаемый вывод:** `{"status":"healthy","database":"ok"}`. Если ответ ещё не получен, подождите несколько секунд и повторите. **Проверка:** `curl http://localhost:8000/version` возвращает `{"version":"0.2.0","team":"Команда А"}`.

6. Остановить стек: `docker compose down`; удалить вместе с данными базы: `docker compose down -v`.

Порт 8000 занят — задайте в `.env` `APP_PORT=8001` и проверяйте `http://localhost:8001/health`. Режим `prod` (без `/docs`): `APP_ENV=prod` в `.env` и `docker compose up -d`.

## MVP: как пройти опрос

В репозитории есть пример `surveys/demo.json`. После запуска откройте:

```text
http://localhost:8000/surveys/demo
```

Если в `.env` задан `APP_PORT=8001`, адрес будет `http://localhost:8001/surveys/demo`. Выберите варианты в блоках и нажмите «Отправить». Результат сохраняется в PostgreSQL: одна строка в `submissions` и по строке в `answers` на каждый выбранный вариант. Новый опрос добавляется файлом `surveys/<slug>.json`.

## Локальная разработка без Docker

Обычный способ запуска — Docker Compose выше. Запуск без Docker возможен, только если PostgreSQL уже доступна и задан `DATABASE_URL`:

```bash
DATABASE_URL=postgresql://user:password@localhost:5432/surveyguard uv run uvicorn main:app
```

Без `DATABASE_URL` импорт приложения завершается ошибкой `database_url Field required` — это ожидаемо: настройки проверяются при старте.

## Развёртывание на сервере

VPS нет (ситуация I) — [DEPLOY.md](DEPLOY.md).

## API

Эндпоинты описаны в коде FastAPI; статическая схема для `prod` — [docs/openapi.json](docs/openapi.json).

| Метод | Путь | Назначение | Коды | Пример ответа |
|---|---|---|---|---|
| GET | `/` | Приветствие | `200` | `{"message":"Hello World"}` |
| GET | `/health` | Приложение и PostgreSQL отвечают | `200`, `503` | `{"status":"healthy","database":"ok"}` / `{"status":"unhealthy","database":"unavailable"}` |
| GET | `/version` | Версия приложения и команда | `200` | `{"version":"0.2.0","team":"Команда А"}` |
| GET | `/api/surveys/{slug}` | JSON опроса из `surveys/<slug>.json` | `200`, `404`, `500` | `{"slug":"demo","version":1,"title":"Демо-опрос",...}` |
| POST | `/api/surveys/{slug}/responses` | Проверить и сохранить ответы | `201`, `404`, `422`, `500` | `{"submission_id":42}` |
| GET | `/surveys/{slug}` | HTML-страница прохождения опроса | `200` | HTML со скриптом `survey.js` |

Примеры:

```bash
curl -sS -i http://localhost:8000/health
curl -sS http://localhost:8000/version
curl -sS http://localhost:8000/api/surveys/demo
```

Отправка ответов на демо-опрос:

```bash
curl -sS -X POST http://localhost:8000/api/surveys/demo/responses \
  -H "Content-Type: application/json" \
  -d '{"answers":{"b1":["o1"],"b2":["o1","o2"]}}'
```

```powershell
# Windows PowerShell
Invoke-RestMethod -Uri http://localhost:8000/version
```

`GET /health` при недоступной базе возвращает `503` и тело `{"status":"unhealthy","database":"unavailable"}`. На каждый запрос приходит заголовок `X-Request-ID`; он же пишется в JSON-логи. Ответы валидируются по JSON опроса: обязательны все блоки, для `single_choice` — ровно один вариант, для `multiple_choice` — минимум один, без дублей и чужих `option_id`.

**Схема OpenAPI.** Вариант (а) [ADR 006](docs/adr/006-production-environment.md), п. 8: в `dev` доступны `/docs`, `/redoc` и `/openapi.json`; в `prod` они отключены (`404`), а схема лежит в [docs/openapi.json](docs/openapi.json). Выгрузить и проверить совпадение с кодом:

```bash
DATABASE_URL=postgresql://unused uv run python scripts/export_openapi.py
git diff --exit-code docs/openapi.json
```

Пустой вывод `git diff` и код выхода `0` означают, что файл совпадает с кодом; команда печатает `docs/openapi.json: <число> bytes`. В `prod` статическая схема — источник для проверяющего.

## Структура репозитория

```text
main.py                  # FastAPI-приложение и системные эндпоинты
api_surveys.py           # GET /api/surveys/{slug}
api_responses.py         # POST /api/surveys/{slug}/responses
survey_definition.py     # чтение и проверка surveys/*.json
web.py                   # GET /surveys/{slug}
static/                  # survey.html, survey.js, style.css
surveys/demo.json        # пример опроса
app_logging.py           # structlog, X-Request-ID, middleware
settings.py              # pydantic-settings: APP_ENV, DATABASE_URL, LOG_LEVEL
migrations/              # Alembic
tests/                   # pytest
deploy/                  # compose.yaml, Caddyfile, .env.example, deploy.sh
docs/adr/                # ADR 001–006
docs/openapi.json        # статическая OpenAPI-схема для prod
scripts/export_openapi.py
compose.yaml, Dockerfile, .env.example
DEPLOY.md, CONTRIBUTING.md
```

## Документация

- [CONTRIBUTING.md](CONTRIBUTING.md) — правила ветвления, коммитов, ревью и локальные проверки.
- [DEPLOY.md](DEPLOY.md) — развёртывание на локальном «сервере» (ситуация I).
- [docs/environment-schema.md](docs/environment-schema.md) — схема окружения проекта.
- [docs/openapi.json](docs/openapi.json) — статическая OpenAPI-схема.

**Архитектурные решения (ADR):**

| № | Решение | Статус | Файл |
|---|---|---|---|
| 001 | Выбор стратегии ветвления Git | Принято | [001-branching-strategy.md](docs/adr/001-branching-strategy.md) |
| 002 | Выбор менеджера зависимостей | Принято | [002-dependency-manager.md](docs/adr/002-dependency-manager.md) |
| 003 | Управление конфигурацией и секретами | Принято | [003-configuration.md](docs/adr/003-configuration.md) |
| 004 | CI-пайплайн | Принято | [004-ci-pipeline.md](docs/adr/004-ci-pipeline.md) |
| 005 | Тестирование и сборка | Принято | [005-testing-and-build.md](docs/adr/005-testing-and-build.md) |
| 006 | Продакшн-окружение: деплой и наблюдаемость | Принято | [006-production-environment.md](docs/adr/006-production-environment.md) |

## Лицензия

MIT. См. файл [LICENSE](LICENSE).
