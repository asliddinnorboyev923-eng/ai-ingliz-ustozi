# Backend (Django API + Celery worker/beat) — bitta image, buyruq bilan farqlanadi.
# Build konteksti: repo ildizi (kontent ham kerak):  docker build -f backend/Dockerfile .
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    CONTENT_DIR=/app/content \
    MEDIA_ROOT=/data/media

WORKDIR /app/backend
COPY backend/requirements.txt .
RUN pip install -r requirements.txt

COPY backend/ /app/backend/
COPY content/ /app/content/
COPY deploy/backend-entrypoint.sh /usr/local/bin/backend-entrypoint
RUN chmod +x /usr/local/bin/backend-entrypoint \
    && useradd --create-home --uid 1000 app \
    && mkdir -p /data/media /app/backend/staticfiles \
    && chown -R app:app /data /app/backend/staticfiles
USER app

EXPOSE 8000
ENTRYPOINT ["backend-entrypoint"]
CMD ["web"]
