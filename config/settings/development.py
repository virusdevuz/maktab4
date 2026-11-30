import sys

from .base import *  # noqa: F401,F403

DEBUG = True
SECRET_KEY = env("SECRET_KEY") or "dev-only-insecure-key-change-me-bukhara-school-4"
ALLOWED_HOSTS = ["127.0.0.1", "localhost", "[::1]"] + env.list("ALLOWED_HOSTS", default=[])
CSRF_TRUSTED_ORIGINS = env.list("CSRF_TRUSTED_ORIGINS", default=[])
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# Local development must not require HTTPS.
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False

INTERNAL_IPS = ["127.0.0.1"]

# Tests must never touch the remote Neon database. Even when `.env` points
# DATABASE_URL at Neon, `manage.py test` runs on a local SQLite database.
if "test" in sys.argv:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "test_db.sqlite3",
        }
    }
    EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "simple": {"format": "{levelname} {asctime} {name} {message}", "style": "{"},
    },
    "handlers": {
        "console": {"class": "logging.StreamHandler", "formatter": "simple"},
    },
    "root": {"handlers": ["console"], "level": "INFO"},
}
