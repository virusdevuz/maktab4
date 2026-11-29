"""Local-only settings: fast SQLite while the Neon URL stays in `.env`.

Use this for day-to-day local development:

    python manage.py runserver --settings=config.settings.local

Production/deployment uses `config.settings.production` with `DATABASE_URL`
pointing at Neon.
"""
from .development import *  # noqa: F401,F403

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
        "OPTIONS": {"timeout": 30},
    }
}
