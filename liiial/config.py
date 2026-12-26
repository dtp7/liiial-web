"""Configuración de la aplicación del sitio de investigación de LIIIAL con la ruta Intro de Silensial.

Todos los valores sensibles o propios de cada servidor se leen de variables
de entorno. En PythonAnywhere se definen en el archivo WSGI, nunca en Git.
"""

import os
from datetime import timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _env_flag(name, default=False):
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _env_int(name, default):
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise RuntimeError(
            "La variable de entorno {} debe ser un número entero.".format(name)
        ) from exc


class Config:
    """Valores por defecto para desarrollo local."""

    ENV_NAME = os.environ.get("LIIIAL_ENV", "development").strip().lower()

    SECRET_KEY = os.environ.get("SECRET_KEY") or None
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = _env_flag(
        "SESSION_COOKIE_SECURE", default=ENV_NAME == "production"
    )
    PERMANENT_SESSION_LIFETIME = timedelta(days=30)

    CSRF_ENABLED = True

    MAX_CONTENT_LENGTH = _env_int("MAX_CONTENT_LENGTH", 5 * 1024 * 1024)
    MAX_IMAGES_PER_REQUEST = _env_int("MAX_IMAGES_PER_REQUEST", 2)

    TRUSTED_HOSTS = [
        host.strip()
        for host in os.environ.get("TRUSTED_HOSTS", "").split(",")
        if host.strip()
    ] or None

    STATIC_CACHE_SECONDS = _env_int("STATIC_CACHE_SECONDS", 0)
    SEND_FILE_MAX_AGE_DEFAULT = STATIC_CACHE_SECONDS

    DRA_MODEL_PATH = os.environ.get(
        "DRA_MODEL_PATH",
        str(BASE_DIR / "models" / "keras_model_20260122_3c-100xc-Aug.h5"),
    )
    DRA_MAX_IMAGE_PIXELS = _env_int("DRA_MAX_IMAGE_PIXELS", 24_000_000)
    DRA_UPLOAD_DIR = os.environ.get(
        "DRA_UPLOAD_DIR",
        str(BASE_DIR / "instance" / "dra_uploads"),
    )

    INTRO_CONTENT_DIR = os.environ.get(
        "INTRO_CONTENT_DIR",
        str(BASE_DIR / "content" / "intro"),
    )
