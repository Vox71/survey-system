#!/bin/sh
# Деплой образа по тегу: sh deploy.sh sha-<40 символов SHA коммита в main>
# Записывает тег в deploy/.env, скачивает образ, пересоздаёт app, ждёт healthy
# и проверяет /health через прокси. Код выхода 0 — новая версия отвечает 200.
set -eu
cd "$(dirname "$0")"

TAG="${1:-}"
case "$TAG" in
  sha-????????????????????????????????????????) ;;
  *) echo "Использование: sh deploy.sh sha-<40 символов SHA>" >&2; exit 2 ;;
esac

PREV=$(sed -n 's/^APP_TAG=//p' .env)
DOMAIN=$(sed -n 's/^DOMAIN=//p' .env)

sed -i.bak "s/^APP_TAG=.*/APP_TAG=$TAG/" .env
rm -f .env.bak
if ! docker compose pull app; then
  sed -i.bak "s/^APP_TAG=.*/APP_TAG=$PREV/" .env
  rm -f .env.bak
  echo "Образа с тегом $TAG нет в реестре: publish ещё не закончился или тег с ошибкой. Тег в .env возвращён: $PREV" >&2
  exit 1
fi
if ! docker compose up -d --wait --wait-timeout 120 app; then
  echo "app не стал healthy за 120 с. Откат: sh deploy.sh $PREV" >&2
  exit 1
fi

# Временный сертификат: CURL_INSECURE=1 в .env — /health без проверки сертификата
INSECURE=$(sed -n 's/^CURL_INSECURE=//p' .env)
set -- -sS -o /dev/null -w '%{http_code}' --resolve "$DOMAIN:443:127.0.0.1"
[ "$INSECURE" = "1" ] && set -- "$@" -k
# Прокси начинает вести запросы в новый контейнер не сразу после healthy:
# до 15 попыток с паузой 2 с; ошибку curl показывает только последняя
N=1
CODE=$(curl "$@" "https://$DOMAIN/health" 2>/dev/null || true)
while [ "$CODE" != "200" ] && [ "$N" -lt 15 ]; do
  sleep 2
  N=$((N + 1))
  CODE=$(curl "$@" "https://$DOMAIN/health" 2>/dev/null || true)
done
[ "$CODE" = "200" ] || CODE=$(curl "$@" "https://$DOMAIN/health" || true)
echo "Было: $PREV"
echo "Стало: $TAG, /health через прокси: $CODE"
[ "$INSECURE" = "1" ] && echo "Сертификат не проверялся: CURL_INSECURE=1 в .env (временный сертификат)"
[ "$CODE" = "200" ]
