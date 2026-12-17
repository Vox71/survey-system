# Развёртывание SurveyGuard на локальном «сервере» (ситуация I)

> **VPS нет.** Инструкция проверена на ноутбуке: «сервером» служит отдельный клон репозитория, а Caddy выпускает временный сертификат. Публичный URL, Let's Encrypt и приёмка по URL — ДЗ 1 практики №7. Согласование `DEPLOY.md` с преподавателем — комментарий в PR финализации (DoD, примечание 2).

Решения и их причины — [ADR 006](docs/adr/006-production-environment.md), «Решение», п. 1–7. Файлы сервера — папка [deploy/](deploy/). Ниже — порядок действий для нового участника команды.

**Нужно до шага 1:** Git; Docker с Compose v2 (`docker compose version` отвечает); свободные порты 80 и 443; пакет `ghcr.io/vox71/survey-system` публичный; доступ к GitHub. SSH не нужен: «сервер» — этот же ноутбук.

**Проверено:** 2026-12-17, локальный клон `/home/jbuk/Projects/survey-system-deploy`, образ `sha-327f49501c092910e0876e25f14dff36d95d9e12`, Caddy `2.11.9`, временный сертификат `Caddy Local Authority - ECC Intermediate`.

1. Создать отдельный клон-«сервер» в новой папке:

   ```bash
   cd ~/Projects
   git clone https://github.com/Vox71/survey-system.git survey-system-deploy
   cd survey-system-deploy
   ```

   **Ожидаемый вывод:** `Cloning into 'survey-system-deploy'...`. **Проверка:** `git ls-files deploy` выводит `deploy/.env.example`, `deploy/Caddyfile`, `deploy/compose.yaml`, `deploy/deploy.sh`.

2. Создать `deploy/.env` и закрыть файл от других пользователей:

   ```bash
   cd deploy
   printf 'DOMAIN=localhost\nAPP_IMAGE=ghcr.io/vox71/survey-system\nAPP_TAG=%s\nPOSTGRES_PASSWORD=%s\nLOG_LEVEL=INFO\nCURL_INSECURE=1\n' \
     'sha-40574c4f46f8cd45d0d2d5c8f8b3d2cdbc5f56d4' "$(openssl rand -hex 16)" > .env
   chmod 600 .env
   docker compose config --quiet
   ```

   `APP_TAG` — последний успешный тег `sha-` из **Actions → publish** на `main` (на момент составления — `sha-40574c4…`). После аренды VPS строку `CURL_INSECURE=1` удалить.

   | Переменная | Назначение | Откуда значение | Кто задаёт |
   |---|---|---|---|
   | `DOMAIN` | Имя сайта Caddy | Для локального «сервера» — `localhost`; для VPS — домен команды | Участник на сервере |
   | `APP_IMAGE` | Образ приложения | `ghcr.io/vox71/survey-system` | Владелец репозитория/участник |
   | `APP_TAG` | Развёрнутая версия | Последний `sha-` из `publish` на `main` | Участник деплоя |
   | `POSTGRES_PASSWORD` | Пароль PostgreSQL | Генерирует `openssl rand -hex 16` на сервере | Участник на сервере |
   | `LOG_LEVEL` | Уровень JSON-логов | `DEBUG`, `INFO`, `WARNING` или `ERROR` | Участник на сервере |
   | `CURL_INSECURE` | Проверка `/health` с временным сертификатом | `1` только для ситуации I | Участник на сервере |

   **Проверка:** `ls -l .env` показывает `-rw-------`; `git ls-files deploy/.env` ничего не выводит; `docker compose config --quiet` завершается без вывода.

3. Скачать образы и запустить стек:

   ```bash
   docker compose pull
   docker compose up -d
   docker compose ps
   ```

   **Ожидаемый вывод:** `db`, `app` и `proxy` в состоянии `Up`; `app` и `db` — `(healthy)`, у `proxy` опубликованы только `80` и `443`. **Проверка:** `docker compose logs --no-log-prefix proxy` содержит `certificate obtained successfully` для `localhost`.

4. Применить миграции вручную (пока в `deploy/compose.yaml` нет сервиса `migrate`):

   ```bash
   docker compose run --rm app alembic upgrade head
   ```

   **Ожидаемый вывод:** `Running upgrade -> 81597f01380f, create surveys table` и `Running upgrade 81597f01380f -> b7e1a2c3d4f5, create submissions and answers tables`. Причина ручного шага — ситуация G, [ADR 005](docs/adr/005-testing-and-build.md), п. 2; перенос в старт — ДЗ 2.

5. Проверить снаружи:

   ```bash
   curl -k -i https://localhost/health
   curl -k -i https://localhost/version
   ```

   **Ожидаемый вывод:** первый — `HTTP/2 200`, тело `{"status":"healthy","database":"ok"}`; второй — `{"version":"0.2.0","team":"Команда А"}`. `/docs` на этом стенде отвечает `404` (`APP_ENV=prod`). **Проверка:** `docker compose ps` — `app` `(healthy)`.

6. Обновить версию после зелёного `publish` на `main`:

   ```bash
   cd ..   # из deploy в корень клона-«сервера»
   git fetch --prune origin
   git checkout -B main origin/main
   cd deploy
   sh deploy.sh sha-<40 символов SHA коммита в main>
   ```

   **Ожидаемый вывод:** `Было: sha-<старый>`, `Стало: sha-<новый>, /health через прокси: 200`, код выхода `0`. Способ A — вручную; джоба `deploy` в CI нет. **Проверка:** `docker compose ps` — новый образ, `app` `(healthy)`; `docker compose logs --no-log-prefix app` — JSON-строки.

7. Откатить версию, если новая не отвечает:

   ```bash
   sh deploy.sh sha-<прошлый SHA>
   ```

   Прошлый тег — из вывода `Было:` последнего удачного деплоя или из строки `Откат:` при ошибке; текущий тег всегда лежит в `deploy/.env` (`APP_TAG`). **Ожидаемый вывод:** `Стало: sha-<прошлый>, /health через прокси: 200`, код `0`.

8. Посмотреть логи и найти запрос:

   ```bash
   docker compose logs --no-log-prefix app | tail -n 5
   docker compose logs --no-log-prefix app | grep '"request_id": "<id>"'
   curl -k -sS -D - -o /dev/null -H 'X-Request-ID: check-1' https://localhost/health | grep -i x-request-id
   ```

   **Ожидаемый вывод:** JSON-строки с `timestamp`, `level`, `request_id`, `method`, `path`, `status`; заголовок `X-Request-ID: check-1`. **Проверка:** `docker compose logs --no-log-prefix app | grep check-1` находит строку запроса.

9. Остановить стек (данные базы сохраняются):

   ```bash
   docker compose down
   ```

   Удалить и данные: `docker compose down -v`. **Не используйте** временный сертификат и `CURL_INSECURE=1` на VPS: после аренды сервера `DOMAIN` — домен команды, Caddy выпускает Let's Encrypt, `CURL_INSECURE` удаляется.
