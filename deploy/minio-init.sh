#!/bin/sh
# MinIO'da bucket yaratadi. Bucket yopiq qoladi: bolalar ovozi ochiq havola bilan tarqalmasin.
set -e
until mc alias set local http://minio:9000 "$MINIO_ROOT_USER" "$MINIO_ROOT_PASSWORD"; do
  sleep 2
done
mc mb --ignore-existing "local/$S3_BUCKET"
echo "Bucket tayyor: $S3_BUCKET"
