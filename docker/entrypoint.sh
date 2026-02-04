#!/usr/bin/env sh
set -e

echo "Running migrations..."
attempt=0
max_attempts="${DB_MAX_ATTEMPTS:-30}"
sleep_s="${DB_RETRY_SLEEP_S:-1}"

until alembic upgrade head; do
  attempt=$((attempt + 1))
  if [ "$attempt" -ge "$max_attempts" ]; then
    echo "Failed to run migrations after ${attempt} attempts."
    exit 1
  fi
  echo "DB not ready yet (attempt ${attempt}/${max_attempts}), retrying in ${sleep_s}s..."
  sleep "$sleep_s"
done

if [ "${SEED:-0}" = "1" ]; then
  python -m app.seed
fi

exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers --log-level "${LOG_LEVEL:-info}"


