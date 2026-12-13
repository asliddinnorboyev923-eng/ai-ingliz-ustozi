#!/bin/sh
# web    — migratsiya, kontent yuklash, (ixtiyoriy) demo ma'lumot, gunicorn
# worker — Celery ishchisi (AI baholash navbati)
# beat   — Celery jadvali (haftalik hisobot, kunlik xarajat ogohlantirishi)
set -e
cd /app/backend

case "$1" in
  web)
    python manage.py migrate --noinput
    python manage.py collectstatic --noinput >/dev/null
    python manage.py load_content
    if [ "${SEED_DEMO:-0}" = "1" ]; then
      python manage.py seed_demo
    fi
    exec gunicorn config.wsgi:application --bind 0.0.0.0:8000 \
      --workers "${GUNICORN_WORKERS:-3}" --timeout "${GUNICORN_TIMEOUT:-120}" --access-logfile -
    ;;
  worker)
    exec celery -A config worker -l "${CELERY_LOG_LEVEL:-info}" --concurrency "${CELERY_CONCURRENCY:-4}"
    ;;
  beat)
    exec celery -A config beat -l "${CELERY_LOG_LEVEL:-info}" --schedule /tmp/celerybeat-schedule
    ;;
  *)
    exec "$@"
    ;;
esac
