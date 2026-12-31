#!/bin/sh
set -eu
export DEBUG=0 DJANGO_SETTINGS_MODULE=config.settings.production
: "${SECRET_KEY:?Defina SECRET_KEY no serviço}"
: "${HOSTS:?Defina HOSTS com os domínios permitidos}"
: "${DB_PATH:?Defina DB_PATH em um disco persistente}"
if [ -n "${RAILWAY_ENVIRONMENT_ID:-}" ]; then
    : "${RAILWAY_VOLUME_MOUNT_PATH:?Conecte um volume persistente}"
    if [ "$DB_PATH" != "$RAILWAY_VOLUME_MOUNT_PATH/db.sqlite3" ]; then
        echo 'DB_PATH precisa apontar para db.sqlite3 na raiz do volume.' >&2
        exit 1
    fi
fi
python manage.py migrate --noinput
python manage.py collectstatic --noinput
exec gunicorn config.wsgi:application --bind "0.0.0.0:${PORT:-8000}" --workers 1 --threads 4 --timeout 75
