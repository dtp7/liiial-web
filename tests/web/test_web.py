"""Pruebas del sitio principal, seguridad compartida y páginas unificadas."""

import json
import re
from pathlib import Path

import pytest

from liiial import create_app
from liiial.security import CSP


MAIN_PAGES = (
    "/",
    "/privacidad",
    "/pielsegura",
    "/dra",
    "/intro/no-existe",
)

PUBLIC_PAGES = (
    "/",
    "/privacidad",
    "/pielsegura",
    "/dra",
    "/intro/",
    "/intro/guia",
    "/healthz",
    "/robots.txt",
    "/sitemap.xml",
)


def test_home_presents_the_fused_site(client):
    response = client.get("/")
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "<title>LIIIAL · Tecnología inteligente para la sociedad</title>" in html
    assert "Tecnología inteligente" in html
    assert "PielSegura" in html
    assert "Dra" in html
    assert "Intro" in html
    assert 'href="/pielsegura"' in html
    assert 'href="/dra"' in html
    assert 'href="/intro/"' in html
    assert "Laboratorio de Inteligencia Artificial (LIIIAL)" in html
    assert "Software libre" in html
    assert "Sin registro" in html


def test_home_presents_test_projects_for_collaboration_or_funding(client):
    html = client.get("/").get_data(as_text=True)
    assert "Proyectos en pruebas" in html
    assert "Emoción" in html
    assert "EnergIAR" in html
    assert "Estado: en pruebas" in html
    assert "Estado: en prueba de concepto" in html
    assert "quiere colaborar o desea financiar" in " ".join(html.split())
    assert "Colabore o financie Emoción" in html
    assert "Colabore o financie EnergIAR" in html
    assert "mailto:infoliiial@disroot.org?subject=" in html
    assert "Emoci%C3%B3n" in html


def test_main_shell_uses_liiial_as_main_brand_and_all_social_channels(client):
    html = client.get("/").get_data(as_text=True)
    assert 'class="brand"' in html
    assert "brand/liiial-logo.png" in html
    assert "brand/silensial-logo.png" not in html
    assert 'aria-label="LIIIAL, ir al inicio"' in html
    assert 'alt="Laboratorio de Inteligencia Artificial (LIIIAL)"' in html
    assert "Siga a Silensial" in html
    for href in (
        "https://www.instagram.com/silensial/",
        "https://t.me/silensial",
        "https://www.tiktok.com/@silensial",
        "https://masto.ai/@silensial",
    ):
        assert href in html
    for href in (
        "https://www.instagram.com/liiial_latino/",
        "https://t.me/liiial_latino",
        "https://geekdom.social/@liiial",
    ):
        assert href in html
    assert "mailto:infoliiial@disroot.org" in html
    assert 'href="/privacidad"' in html


def test_home_links_open_in_a_new_window_with_safe_rel(client):
    html = client.get("/").get_data(as_text=True)
    anchors = re.findall(r"<a\b[^>]*>", html)
    assert anchors
    checked = 0
    for tag in anchors:
        href = re.search(r'href="([^"]+)"', tag).group(1)
        # mailto: y #contenido no abren una ventana; el enlace a la página
        # actual (Inicio) tampoco necesita duplicar la pestaña.
        if href.startswith(("mailto:", "#")) or href == "/":
            continue
        assert 'target="_blank"' in tag, href
        rel = re.search(r'rel="([^"]*)"', tag)
        assert rel, href
        assert {"noopener", "noreferrer"} <= set(rel.group(1).split()), href
        checked += 1
    assert checked >= 15
    assert html.count("(se abre en una ventana nueva)") >= checked


def test_internal_links_outside_home_stay_in_the_same_window(client):
    html = client.get("/privacidad").get_data(as_text=True)
    tag = re.search(r'<a href="/pielsegura"[^>]*>', html)
    assert tag
    assert 'target="_blank"' not in tag.group(0)


def test_main_pages_do_not_reuse_intro_accents_or_triangle_styles(client):
    for path in MAIN_PAGES:
        response = client.get(path)
        assert response.status_code in {200, 404}
        html = response.get_data(as_text=True)
        assert "css/base.css" in html
        assert "css/intro.css" not in html
        assert "js/intro.js" not in html
        assert "hero__shape" not in html
        assert "guide-header__triangles" not in html
        assert 'name="theme-color" content="#0000A3"' in html


def test_intro_pages_keep_their_own_brand_assets(client):
    html = client.get("/intro/").get_data(as_text=True)
    assert "css/intro.css" in html
    assert "css/base.css" not in html
    assert "js/intro.js" in html
    assert 'href="/"' in html
    assert "brand/silensial-logo.png" in html
    assert "brand/liiial-logo.png" not in html


def test_main_pages_have_no_inline_scripts_styles_or_event_handlers(client):
    inline_script = re.compile(r"<script(?![^>]*\bsrc=)", re.I)
    for path in MAIN_PAGES + ("/privacidad",):
        html = client.get(path).get_data(as_text=True)
        assert not inline_script.search(html), path
        assert not re.search(r"<style\b", html, re.I), path
        assert not re.search(r"\sstyle\s*=", html, re.I), path
        assert not re.search(r"\son[a-z]+\s*=", html, re.I), path


def test_intro_pages_have_no_inline_scripts_styles_or_event_handlers(client):
    inline_script = re.compile(r"<script(?![^>]*\bsrc=)", re.I)
    for path in ("/intro/", "/intro/guia", "/intro/modulo/contrasenas/"):
        html = client.get(path).get_data(as_text=True)
        assert not inline_script.search(html), path
        assert not re.search(r"<style\b", html, re.I), path
        assert not re.search(r"\sstyle\s*=", html, re.I), path
        assert not re.search(r"\son[a-z]+\s*=", html, re.I), path


@pytest.mark.parametrize("path", PUBLIC_PAGES)
def test_security_headers_are_strict_and_identical_to_intro(client, path):
    response = client.get(path)
    assert response.status_code == 200
    assert response.headers["Content-Security-Policy"] == CSP
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
    assert "camera=()" in response.headers["Permissions-Policy"]
    assert response.headers["Cross-Origin-Resource-Policy"] == "same-origin"
    assert response.headers["Cross-Origin-Opener-Policy"] == "same-origin"
    assert "Strict-Transport-Security" not in response.headers
    if response.mimetype == "text/html":
        assert response.headers["Cache-Control"] == "no-store"


def test_csp_forbids_inline_code_and_external_origins():
    assert CSP == (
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
    assert "unsafe-inline" not in CSP
    assert "unsafe-eval" not in CSP
    assert "http://" not in CSP
    assert "https://" not in CSP


def test_static_assets_are_self_hosted(client):
    css = client.get("/static/css/base.css")
    assert css.status_code == 200
    assert b"@font-face" in css.data
    assert b"montserrat-latin.woff2" in css.data
    font = client.get("/static/fonts/montserrat/montserrat-latin.woff2")
    assert font.status_code == 200
    logo = client.get("/static/brand/liiial-logo.png")
    assert logo.status_code == 200
    onboarding = client.get("/static/fonts/montserrat/OFL.txt")
    assert onboarding.status_code == 200
    html = client.get("/").get_data(as_text=True)
    assert "cdn" not in html.lower()
    assert "googleapis" not in html.lower()
    assert "gstatic" not in html.lower()


def test_static_path_traversal_is_blocked(client):
    for path in (
        "/static/../liiial/config.py",
        "/static/..%2fliiial%2fconfig.py",
        "/static/%2e%2e/liiial/config.py",
    ):
        response = client.get(path)
        assert response.status_code == 404
        assert "SECRET_KEY" not in response.get_data(as_text=True)


def test_secure_cookie_and_hsts_when_https_is_configured(tmp_path):
    application = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test-secret-key",
            "SESSION_COOKIE_SECURE": True,
            "DRA_UPLOAD_DIR": str(tmp_path / "uploads"),
        }
    )
    client = application.test_client()
    response = client.get("/dra")
    assert response.status_code == 200
    assert (
        response.headers["Strict-Transport-Security"]
        == "max-age=31536000; includeSubDomains"
    )
    cookies = response.headers.getlist("Set-Cookie")
    session_cookie = next(cookie for cookie in cookies if cookie.startswith("session="))
    assert "Secure" in session_cookie
    assert "HttpOnly" in session_cookie
    assert "SameSite=Lax" in session_cookie


def test_csrf_is_required_on_every_state_changing_form(client):
    for path in ("/pielsegura", "/dra", "/intro/reiniciar"):
        response = client.post(path, data={})
        assert response.status_code == 400
        html = response.get_data(as_text=True)
        assert "No pudimos procesar el formulario" in html
        assert "formulario venció" in html
    # Un token inventado tampoco sirve.
    response = client.post("/intro/reiniciar", data={"csrf_token": "inventado"})
    assert response.status_code == 400


def test_valid_csrf_token_allows_post(client):
    html = client.get("/dra").get_data(as_text=True)
    match = re.search(r'name="csrf_token" value="([^"]+)"', html)
    assert match
    response = client.post("/intro/reiniciar", data={"csrf_token": match.group(1)})
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/intro/")


def test_unified_404_page(client):
    response = client.get("/esta-pagina-no-existe")
    html = response.get_data(as_text=True)
    assert response.status_code == 404
    assert "No encontramos esta página" in html
    assert "Volver al inicio" in html
    assert "Ir a Intro" in html
    assert "Traceback" not in html
    assert "Werkzeug" not in html


def test_unified_405_page(client):
    response = client.get("/intro/reiniciar")
    html = response.get_data(as_text=True)
    assert response.status_code == 405
    assert "Método no permitido" in html
    assert "Volver al inicio" in html


def test_413_page_is_friendly_and_does_not_expose_details(tmp_path):
    application = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test-secret-key",
            "MAX_CONTENT_LENGTH": 1024 * 1024,
            "DRA_UPLOAD_DIR": str(tmp_path / "uploads"),
        }
    )
    client = application.test_client()
    token = re.search(
        r'name="csrf_token" value="([^"]+)"',
        client.get("/dra").get_data(as_text=True),
    ).group(1)
    response = client.post(
        "/dra",
        data={
            "csrf_token": token,
            "file": (__import__("io").BytesIO(b"x" * (1024 * 1024 + 200)), "grande.jpg"),
        },
        content_type="multipart/form-data",
    )
    html = response.get_data(as_text=True)
    assert response.status_code == 413
    assert "El archivo es demasiado grande" in html
    assert "máximo 1 MB" in html
    assert "RequestEntityTooLarge" not in html
    assert "Traceback" not in html


def test_500_page_hides_exception_text(tmp_path):
    application = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test-secret-key",
            "PROPAGATE_EXCEPTIONS": False,
            "DRA_UPLOAD_DIR": str(tmp_path / "uploads"),
        }
    )
    application.logger.disabled = True

    @application.route("/_fallo-interno")
    def fallo_interno():
        raise RuntimeError("detalle-interno-que-no-debe-verse")

    client = application.test_client()
    response = client.get("/_fallo-interno")
    html = response.get_data(as_text=True)
    assert response.status_code == 500
    assert "Algo salió mal" in html
    assert "detalle-interno-que-no-debe-verse" not in html
    assert "RuntimeError" not in html
    assert "Traceback" not in html


def test_legacy_dra_routes_are_retired(client):
    for path in (
        "/hospital",
        "/i",
        "/list_images",
        "/analyse_image/00000000-0000-0000-0000-000000000000",
        "/upload_image",
        "/upload",
        "/download/00000000-0000-0000-0000-000000000000/foto.jpg",
        "/check_images",
        "/check_examples",
    ):
        response = client.get(path)
        assert response.status_code == 404, path
        assert "No encontramos esta página" in response.get_data(as_text=True)


def test_robots_sitemap_and_healthz(client):
    robots = client.get("/robots.txt")
    assert robots.status_code == 200
    assert robots.mimetype == "text/plain"
    assert "Disallow: /healthz" in robots.get_data(as_text=True)
    assert "Sitemap: http://localhost/sitemap.xml" in robots.get_data(as_text=True)

    sitemap = client.get("/sitemap.xml")
    assert sitemap.status_code == 200
    assert sitemap.mimetype == "application/xml"
    xml = sitemap.get_data(as_text=True)
    for loc in (
        "http://localhost/",
        "http://localhost/pielsegura",
        "http://localhost/dra",
        "http://localhost/intro/",
        "http://localhost/privacidad",
    ):
        assert "<loc>{}</loc>".format(loc) in xml

    health = client.get("/healthz")
    assert health.status_code == 200
    assert json.loads(health.get_data(as_text=True)) == {
        "status": "ok",
        "service": "liiial-web",
    }


def test_privacy_page_discloses_private_image_storage(client):
    html = client.get("/privacidad").get_data(as_text=True)
    assert "Privacidad y uso responsable" in html
    assert "almacenamiento privado" in html
    assert "metadatos EXIF" in html
    assert "no sustituyen" in html
    assert "infoliiial@disroot.org" in html
    assert "no se guardan" not in html.lower()


def test_trusted_hosts_are_enforced_when_configured(tmp_path):
    application = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test-secret-key",
            "TRUSTED_HOSTS": ["liiial.example", "localhost"],
            "DRA_UPLOAD_DIR": str(tmp_path / "uploads"),
        }
    )
    client = application.test_client()
    allowed = client.get("/", base_url="http://liiial.example")
    assert allowed.status_code == 200
    denied = client.get("/", base_url="http://sitio-malicioso.example")
    assert denied.status_code == 400
    assert "sitio-malicioso" not in denied.get_data(as_text=True)


def test_production_refuses_to_start_without_secret_key():
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        create_app({"TESTING": True, "ENV_NAME": "production", "SECRET_KEY": None})


def test_error_page_references_static_assets_safely(client):
    html = client.get("/no-existe").get_data(as_text=True)
    for src in re.findall(r'(?:href|src)="([^"]+)"', html):
        if src.startswith("/static/"):
            assert ".." not in src
    project_root = Path(__file__).resolve().parents[2]
    assert (project_root / "static" / "css" / "base.css").is_file()
