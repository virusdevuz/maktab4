#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

if [ ! -f ".venv/bin/activate" ]; then
  echo "Virtual muhit topilmadi. Avval scripts/setup.sh ni ishga tushiring." >&2
  exit 1
fi

source .venv/bin/activate
echo "Server: http://127.0.0.1:8000/"
python manage.py runserver 127.0.0.1:8000
