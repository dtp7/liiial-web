"""Aplicación Flask del sitio de investigación de LIIIAL con la ruta Intro de Silensial.

Un solo sitio con tres áreas: ``web`` (portada y páginas generales),
``dra`` (PielSegura y Dra) e ``intro`` (ruta educativa de Silensial).
"""

from flask import Flask, current_app

from . import brand
from .config import BASE_DIR, Config
from .errors import register_error_handlers
from .security import init_app as init_security


def create_app(test_config=None):
    app = Flask(
        __name__,
        static_folder=str(BASE_DIR / "static"),
        template_folder=str(BASE_DIR / "templates"),
        instance_path=str(BASE_DIR / "instance"),
    )
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    if not app.config.get("SECRET_KEY"):
        if app.config.get("ENV_NAME") == "production":
            raise RuntimeError(
                "SECRET_KEY no está configurada. Defina una clave larga y "
                "aleatoria en el entorno o en el archivo WSGI."
            )
        app.config["SECRET_KEY"] = "dev-only-change-this-secret"
        if not app.config.get("TESTING"):
            app.logger.warning(
                "SECRET_KEY no está configurada; se usa una clave solo para "
                "desarrollo local. En producción defina SECRET_KEY."
            )

    if (
        app.config.get("ENV_NAME") == "production"
        and not app.config.get("SESSION_COOKIE_SECURE")
    ):
        app.logger.warning(
            "En producción SESSION_COOKIE_SECURE debería estar activo (HTTPS)."
        )

    from .dra import dra_bp
    from .intro import intro_bp
    from .web import web_bp

    app.register_blueprint(web_bp)
    app.register_blueprint(dra_bp)
    app.register_blueprint(intro_bp)

    init_security(app)
    register_error_handlers(app)

    @app.context_processor
    def inject_brand():
        """Datos de marca y límites de subida disponibles en las plantillas."""
        max_bytes = current_app.config.get("MAX_CONTENT_LENGTH", 5 * 1024 * 1024)
        return {
            "social_links": brand.SOCIAL_LINKS,
            "liiial_social_links": brand.LIIIAL_SOCIAL_LINKS,
            "contact_email": brand.CONTACT_EMAIL,
            "brand_name": brand.BRAND_NAME,
            "lab_name": brand.LAB_NAME,
            "max_upload_mb": max(1, int(max_bytes // (1024 * 1024))),
        }

    return app
