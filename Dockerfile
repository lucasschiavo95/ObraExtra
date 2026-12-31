FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN --mount=type=secret,id=ca,target=/etc/ssl/certs/ca-certificates.crt pip install --no-cache-dir -r requirements.txt && useradd --create-home web && mkdir /data && chown web /data
COPY --chown=web:web . .
RUN DEBUG=1 python manage.py collectstatic --noinput && chmod -R a+rX staticfiles
ENV DB_PATH=/data/db.sqlite3 DEBUG=0 PYTHONDONTWRITEBYTECODE=1
USER web
EXPOSE 8000
CMD ["sh","-c","python manage.py migrate --noinput && exec gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 1 --threads 4"]
