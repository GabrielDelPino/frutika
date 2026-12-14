#!/bin/sh
set -e
python manage.py migrate --noinput
python manage.py cargar_demo
python manage.py collectstatic --noinput >/dev/null
exec gunicorn frutika.wsgi:application --bind 0.0.0.0:8000 --workers ${WEB_WORKERS:-2} --worker-class gthread --threads 4 --timeout 60 --access-logfile -
