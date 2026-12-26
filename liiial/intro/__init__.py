"""Ruta educativa Intro de Silensial, registrada en /intro."""

from flask import Blueprint

intro_bp = Blueprint("intro", __name__, url_prefix="/intro")

from . import routes  # noqa: E402,F401
