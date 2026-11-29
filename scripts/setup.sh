#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

echo "== 4-maktab platformasi: o'rnatish =="

if [ ! -d ".venv" ]; then
  python3 -m venv .venv
fi

source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt

if [ ! -f ".env" ]; then
  cp .env.example .env
  echo ".env yaratildi. SECRET_KEY ni almashtirishni unutmang."
fi

if command -v npm >/dev/null 2>&1; then
  npm install
  npm run css:build
  npm run vendor
else
  echo "OGOHLANTIRISH: npm topilmadi; Tailwind va vendor yangilanmadi." >&2
fi

python manage.py migrate
python manage.py seed_authentic

echo
echo "Tayyor. Keyingi qadamlar:"
echo "  source .venv/bin/activate"
echo "  python manage.py createsuperuser"
echo "  bash scripts/start.sh"
