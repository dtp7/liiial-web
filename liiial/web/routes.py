"""Rutas de la portada, privacidad, robots, sitemap y salud del servicio."""

from flask import Response, jsonify, render_template, url_for
from markupsafe import escape

from . import web_bp


@web_bp.get("/")
def home():
    return render_template("web/home.html")


@web_bp.get("/privacidad")
def privacy():
    return render_template("web/privacy.html")


@web_bp.get("/healthz")
def healthz():
    """Comprobación básica de que la aplicación responde."""
    return jsonify({"status": "ok", "service": "liiial-web"})


@web_bp.get("/robots.txt")
def robots():
    lines = [
        "User-agent: *",
        "Allow: /",
        "Disallow: /healthz",
        "",
        "Sitemap: {}".format(url_for("web.sitemap", _external=True)),
    ]
    return Response("\n".join(lines) + "\n", mimetype="text/plain")


@web_bp.get("/sitemap.xml")
def sitemap():
    pages = [
        ("web.home", 1.0),
        ("dra.pielsegura", 0.8),
        ("dra.dra", 0.8),
        ("intro.home", 0.9),
        ("intro.guide", 0.7),
        ("web.privacy", 0.3),
    ]
    entries = []
    for endpoint, priority in pages:
        loc = escape(url_for(endpoint, _external=True))
        entries.append(
            "  <url><loc>{}</loc><priority>{}</priority></url>".format(loc, priority)
        )
    body = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(entries)
        + "\n</urlset>\n"
    )
    return Response(body, mimetype="application/xml")
