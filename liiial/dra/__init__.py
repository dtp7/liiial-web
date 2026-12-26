"""Blueprint de las demostraciones públicas PielSegura y Dra."""

from flask import Blueprint

dra_bp = Blueprint("dra", __name__)

from . import routes  # noqa: E402,F401
