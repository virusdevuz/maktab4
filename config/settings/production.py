"""Production settings. Requires explicit SECRET_KEY, ALLOWED_HOSTS and database."""
from pathlib import Path

from .base import *  # noqa: F401,F403

DEBUG = False

LOG_DIR = Path(env("LOG_DIR", default=str(BASE_DIR / "logs")))
LOG_DIR.mkdir(parents=True, exist_ok=True)
CACHE_DIR = Path(env("CACHE_DIR", default=str(BASE_DIR / "cache")))
CACHE_DIR.mkdir(parents=True, exist_ok=True)
SECRET_KEY = env("SECRET_KEY")
if not SECRET_KEY or len(SECRET_KEY) < 50:
    raise RuntimeError("Set a strong SECRET_KEY (50+ chars) in the environment for production.")

ALLOWED_HOSTS = env.list("ALLOWED_HOSTS")
if not ALLOWED_HOSTS:
    raise RuntimeError("Set ALLOWED_HOSTS for production.")

CSRF_TRUSTED_ORIGINS = env.list("CSRF_TRUSTED_ORIGINS", default=[])
if not SITE_URL.startswith("https://"):
    raise RuntimeError("SITE_URL must use https:// in production.")
if bool(GOOGLE_CLIENT_ID) != bool(GOOGLE_CLIENT_SECRET):
    raise RuntimeError(
        "Set both GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET, or neither."
    )
SECURE_SSL_REDIRECT = env.bool("SECURE_SSL_REDIRECT", default=True)
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SESSION_COOKIE_SECURE = env.bool("SESSION_COOKIE_SECURE", default=True)
CSRF_COOKIE_SECURE = env.bool("CSRF_COOKIE_SECURE", default=True)
SECURE_HSTS_SECONDS = env.int("SECURE_HSTS_SECONDS", default=31536000)
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_CONTENT_TYPE_NOSNIFF = True

STORAGES = {
    "default": {"BACKEND": "apps.core.storage.DatabaseStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}

# Media is served by Nginx (public) or protected Django views (private).
MEDIA_URL = "/media/"

# Prefer a single EMAIL_URL (console:// locally, smtp://... in production).
# The separate EMAIL_* variables remain as a fallback for older deployments.
email_url = env("EMAIL_URL", default="")
if email_url.startswith("console://"):
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
    EMAIL_HOST = ""
    EMAIL_PORT = 587
    EMAIL_HOST_USER = ""
    EMAIL_HOST_PASSWORD = ""
    EMAIL_USE_TLS = False
elif email_url:
    email_config = env.email_url("EMAIL_URL")
    EMAIL_BACKEND = email_config.get(
        "EMAIL_BACKEND", "django.core.mail.backends.smtp.EmailBackend"
    )
    EMAIL_HOST = email_config.get("EMAIL_HOST", "")
    EMAIL_PORT = email_config.get("EMAIL_PORT", 587)
    EMAIL_HOST_USER = email_config.get("EMAIL_HOST_USER", "")
    EMAIL_HOST_PASSWORD = email_config.get("EMAIL_HOST_PASSWORD", "")
    options = email_config.get("OPTIONS", {})
    EMAIL_USE_TLS = str(options.get("TLS", "True")).lower() == "true"
    EMAIL_USE_SSL = str(options.get("SSL", "False")).lower() == "true"
else:
    EMAIL_BACKEND = env("EMAIL_BACKEND", default="django.core.mail.backends.smtp.EmailBackend")
    EMAIL_HOST = env("EMAIL_HOST", default="")
    EMAIL_PORT = env.int("EMAIL_PORT", default=587)
    EMAIL_HOST_USER = env("EMAIL_HOST_USER", default="")
    EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", default="")
    EMAIL_USE_TLS = env.bool("EMAIL_USE_TLS", default=True)
    EMAIL_USE_SSL = env.bool("EMAIL_USE_SSL", default=False)

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.filebased.FileBasedCache",
        "LOCATION": str(CACHE_DIR),
        "TIMEOUT": 300,
    }
}

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"simple": {"format": "{levelname} {asctime} {name} {message}", "style": "{"}},
    "handlers": {
        "console": {"class": "logging.StreamHandler", "formatter": "simple"},
        "file": {
            "class": "logging.FileHandler",
            "filename": str(LOG_DIR / "app.log"),
            "formatter": "simple",
        },
    },
    "root": {"handlers": ["console", "file"], "level": "INFO"},
}
