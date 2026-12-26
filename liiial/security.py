"""Protecciones HTTP compartidas por toda la aplicación.

- CSRF en todos los formularios que cambian estado (POST/PUT/PATCH/DELETE).
- Cabeceras de seguridad, incluidas CSP estricta y HSTS cuando hay HTTPS.
"""

import hmac
import secrets

from flask import abort, current_app, request, session

from .errors import CSRF_ERROR_MESSAGE

CSRF_SESSION_KEY = "_csrf_token"
CSRF_FIELD = "csrf_token"

CSP = (
    "default-src 'self'; "
    "base-uri 'self'; "
    "object-src 'none'; "
    "frame-ancestors 'none'; "
    "form-action 'self'; "
    "img-src 'self' data:; "
    "style-src 'self'; "
    "script-src 'self'; "
    "font-src 'self'; "
    "connect-src 'self'"
)


def generate_csrf_token():
    """Devuelve el token CSRF de la sesión actual, creándolo si hace falta."""
    token = session.get(CSRF_SESSION_KEY)
    if not isinstance(token, str) or len(token) < 20:
        token = secrets.token_urlsafe(32)
        session[CSRF_SESSION_KEY] = token
    return token


def init_app(app):
    """Registra CSRF, el inyector del token y las cabeceras de seguridad."""

    @app.before_request
    def protect_from_csrf():
        if request.method not in {"POST", "PUT", "PATCH", "DELETE"}:
            return None
        if not current_app.config.get("CSRF_ENABLED", True):
            return None

        expected = session.get(CSRF_SESSION_KEY)
        sent = request.form.get(CSRF_FIELD, "")
        if (
            not expected
            or not sent
            or not hmac.compare_digest(str(expected), str(sent))
        ):
            abort(400, description=CSRF_ERROR_MESSAGE)
        return None

    @app.context_processor
    def inject_csrf_token():
        return {CSRF_FIELD: generate_csrf_token}

    @app.after_request
    def add_security_headers(response):
        response.headers.setdefault("Content-Security-Policy", CSP)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault(
            "Referrer-Policy", "strict-origin-when-cross-origin"
        )
        response.headers.setdefault(
            "Permissions-Policy",
            "camera=(), microphone=(), geolocation=(), payment=()",
        )
        response.headers.setdefault("Cross-Origin-Resource-Policy", "same-origin")
        response.headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")
        if current_app.config.get("SESSION_COOKIE_SECURE"):
            response.headers.setdefault(
                "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
            )
        if response.mimetype == "text/html":
            response.headers["Cache-Control"] = "no-store"
        return response
