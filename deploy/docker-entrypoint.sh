#!/bin/sh
set -eu

# The Docker volume for static files starts empty on first run.
python manage.py migrate --noinput
python manage.py collectstatic --noinput

exec "$@"
