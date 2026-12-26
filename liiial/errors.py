"""Páginas de error unificadas, en español formal y sin filtrar detalles internos."""

from flask import current_app, render_template
from markupsafe import escape

CSRF_ERROR_MESSAGE = (
    "El formulario venció o no es válido. Recargue la página e inténtelo de nuevo."
)

# Solo estos textos propios pueden mostrarse; cualquier descripción de Werkzeug
# (por ejemplo, un Host no confiable) se reemplaza por un mensaje genérico.
SAFE_DESCRIPTIONS = {CSRF_ERROR_MESSAGE}


def _fallback_page(code, title, message):
    """HTML mínimo por si la plantilla no puede renderizarse (p. ej. Host inválido)."""
    return (
        '<!doctype html><html lang="es"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        "<title>Error {code} · LIIIAL</title>"
        '<link rel="stylesheet" href="/static/css/base.css"></head>'
        '<body class="page-error"><main class="error-page container">'
        '<p class="error-page__code">{code}</p><h1>{title}</h1>'
        '<p class="error-page__message">{message}</p>'
        '<div class="error-page__actions">'
        '<a class="btn btn--primary" href="/">Volver al inicio</a>'
        '<a class="btn btn--secondary" href="/intro/">Ir a Intro</a>'
        "</div></main></body></html>"
    ).format(
        code=escape(code),
        title=escape(title),
        message=escape(message),
    )


def _page(code, title, message):
    try:
        html = render_template(
            "web/error.html", code=code, title=title, message=message
        )
    except Exception:
        html = _fallback_page(code, title, message)
    return html, code


def _server_message(error, default):
    """Muestra solo mensajes propios; nunca textos técnicos de Werkzeug."""
    description = getattr(error, "description", None) or ""
    if description in SAFE_DESCRIPTIONS:
        return description
    return default


def register_error_handlers(app):
    @app.errorhandler(400)
    def bad_request(error):
        return _page(
            400,
            "No pudimos procesar el formulario",
            _server_message(error, "Revise los datos e inténtelo de nuevo."),
        )

    @app.errorhandler(403)
    def forbidden(error):
        return _page(
            403,
            "No tiene acceso a esta sección",
            "Si cree que es un error, escríbanos y con gusto lo revisamos.",
        )

    @app.errorhandler(404)
    def not_found(error):
        return _page(
            404,
            "No encontramos esta página",
            "Puede que el enlace haya cambiado o que la dirección esté incompleta.",
        )

    @app.errorhandler(405)
    def method_not_allowed(error):
        return _page(
            405,
            "Método no permitido",
            "Esta dirección no admite esa forma de envío. Vuelva a intentarlo desde la página.",
        )

    @app.errorhandler(413)
    def too_large(error):
        max_mb = max(
            1,
            int(
                current_app.config.get("MAX_CONTENT_LENGTH", 5 * 1024 * 1024)
                // (1024 * 1024)
            ),
        )
        return _page(
            413,
            "El archivo es demasiado grande",
            "Suba una imagen más pequeña (máximo {} MB).".format(max_mb),
        )

    @app.errorhandler(500)
    def server_error(error):
        app.logger.error("Error interno: %s", error)
        return _page(
            500,
            "Algo salió mal",
            "Vuelva a intentarlo en un momento. Si el problema continúa, escríbanos.",
        )

    @app.errorhandler(503)
    def service_unavailable(error):
        return _page(
            503,
            "Servicio no disponible",
            _server_message(
                error,
                "El servicio de análisis no está disponible en este momento. Inténtelo más tarde.",
            ),
        )
