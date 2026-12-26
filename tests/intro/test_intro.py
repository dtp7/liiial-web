"""Pruebas de extremo a extremo de la ruta Intro.

Se ejecutan con ``pytest`` desde la raíz del proyecto. No usan base de datos:
cada cliente de prueba mantiene su propia cookie de sesión firmada.
"""

import re

import pytest

from liiial.intro.content import MODULES, SOCIAL_LINKS


def csrf_token(client, path):
    html = client.get(path).get_data(as_text=True)
    match = re.search(r'name="csrf_token" value="([^"]+)"', html)
    assert match, "No se encontró un formulario con CSRF en {}".format(path)
    return match.group(1)


def module_path(module):
    return "/intro/modulo/{}/".format(module["slug"])


def lesson_path(module, lesson=None):
    lesson = lesson or module["lessons"][0]
    return "/intro/modulo/{}/leccion/{}".format(module["slug"], lesson["slug"])


def quiz_path(module):
    return "/intro/modulo/{}/evaluacion".format(module["slug"])


def submit_quiz(client, module, correct_count=None):
    """Envía la evaluación con las primeras N respuestas correctas.

    ``correct_count`` por defecto es todas. El resto se responde mal a
    propósito para probar la retroalimentación.
    """
    questions = module["quiz"]["questions"]
    if correct_count is None:
        correct_count = len(questions)
    token = csrf_token(client, quiz_path(module))
    data = {"csrf_token": token}
    for index, question in enumerate(questions):
        if index < correct_count:
            answer = question["correct"]
        else:
            answer = (question["correct"] + 1) % len(question["options"])
        data["q_{}".format(question["id"])] = answer
    return client.post(quiz_path(module), data=data)


def test_root_shows_main_site_and_links_to_intro(client):
    response = client.get("/")
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert 'href="/intro/"' in html
    assert "Tecnología inteligente" in html


def test_home_lists_the_three_modules(client):
    response = client.get("/intro/")
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    for module in MODULES:
        assert module["title"] in html
    assert "Elija por dónde empezar" in html
    assert "Sin registro" in html
    assert "cookie firmada" in html
    assert "Empiece por contraseñas" in html
    assert "Continuar:" not in html


@pytest.mark.parametrize("module", MODULES, ids=[m["slug"] for m in MODULES])
def test_module_pages_and_lessons_render(client, module):
    response = client.get(module_path(module))
    assert response.status_code == 200
    assert module["title"] in response.get_data(as_text=True)

    for lesson in module["lessons"]:
        response = client.get(lesson_path(module, lesson))
        assert response.status_code == 200
        html = response.get_data(as_text=True)
        assert lesson["title"] in html
        assert "Manos a la obra" in html

    response = client.get(quiz_path(module))
    assert response.status_code == 200
    assert module["quiz"]["title"] in response.get_data(as_text=True)


def test_guide_is_printable_and_contains_channels(client):
    response = client.get("/intro/guia")
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "Imprimir o guardar PDF" in html
    assert "ecucert.gob.ec" in html
    assert "911" in html


def test_unknown_pages_use_custom_404(client):
    response = client.get("/intro/modulo/no-existe/")
    assert response.status_code == 404
    assert "No encontramos esta página" in response.get_data(as_text=True)

    module = MODULES[0]
    response = client.get(lesson_path(module, {"slug": "no-existe"}))
    assert response.status_code == 404


def test_completing_a_lesson_saves_progress(client):
    module = MODULES[0]
    lesson = module["lessons"][0]
    token = csrf_token(client, lesson_path(module, lesson))
    response = client.post(
        lesson_path(module, lesson) + "/completar",
        data={"csrf_token": token, "action": "done"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert module["lessons"][1]["title"] in response.get_data(as_text=True)

    module_html = client.get(module_path(module)).get_data(as_text=True)
    assert "Vista" in module_html

    home = client.get("/intro/").get_data(as_text=True)
    assert ">8%</span>" in home
    assert "1 de 9 lecciones" in home


def test_skipping_counts_as_activity_and_never_downgrades_done(client):
    module = MODULES[0]
    lesson = module["lessons"][0]
    token = csrf_token(client, lesson_path(module, lesson))
    client.post(
        lesson_path(module, lesson) + "/completar",
        data={"csrf_token": token, "action": "done"},
    )

    token = csrf_token(client, lesson_path(module, lesson))
    client.post(
        lesson_path(module, lesson) + "/completar",
        data={"csrf_token": token, "action": "skipped"},
    )
    html = client.get(module_path(module)).get_data(as_text=True)
    assert "Vista" in html
    assert "Omitida" not in html


def test_quiz_failure_returns_targeted_review_links(client):
    module = MODULES[0]
    response = submit_quiz(client, module, correct_count=2)
    assert response.status_code == 302

    result = client.get("/intro/modulo/{}/resultado".format(module["slug"]))
    html = result.get_data(as_text=True)
    assert result.status_code == 200
    assert "Todavía no aprueba" in html
    assert "Repasa estos temas" in html
    assert "40%" in html
    # Cada pregunta fallada enlaza a la lección que conviene repasar.
    failed_lessons = {
        question["lesson"]
        for question in module["quiz"]["questions"][2:]
    }
    for slug in failed_lessons:
        lesson = next(item for item in module["lessons"] if item["slug"] == slug)
        assert lesson_path(module, lesson) in html


def test_passing_quiz_completes_module_and_skips_unread_lessons(client):
    module = MODULES[0]
    response = submit_quiz(client, module, correct_count=4)
    assert response.status_code == 302

    result = client.get("/intro/modulo/{}/resultado".format(module["slug"]))
    html = result.get_data(as_text=True)
    assert "Módulo aprobado" in html
    assert "80%" in html

    module_html = client.get(module_path(module)).get_data(as_text=True)
    assert "100%" in module_html
    assert "Validada por evaluación" in module_html

    home = client.get("/intro/").get_data(as_text=True)
    assert "Aprobado" in home
    assert "Continuar:" in home


def test_passing_is_sticky_after_a_bad_retake(client):
    module = MODULES[0]
    submit_quiz(client, module)
    submit_quiz(client, module, correct_count=1)

    result = client.get("/intro/modulo/{}/resultado".format(module["slug"]))
    html = result.get_data(as_text=True)
    assert "Intento de repaso" in html
    assert "Ya tenía este módulo aprobado" in html

    module_html = client.get(module_path(module)).get_data(as_text=True)
    assert "Aprobado" in module_html
    assert "100%" in module_html


def test_csrf_is_required_on_posts(client):
    module = MODULES[0]
    response = client.post(
        lesson_path(module) + "/completar",
        data={"action": "done"},
    )
    assert response.status_code == 400
    assert "formulario venció" in response.get_data(as_text=True)


def test_invalid_quiz_answer_is_rejected(client):
    module = MODULES[0]
    token = csrf_token(client, quiz_path(module))
    response = client.post(
        quiz_path(module),
        data={
            "csrf_token": token,
            "q_{}".format(module["quiz"]["questions"][0]["id"]): 99,
        },
    )
    assert response.status_code == 400


def test_missing_quiz_answers_shows_flash_and_redirects(client):
    module = MODULES[0]
    token = csrf_token(client, quiz_path(module))
    response = client.post(
        quiz_path(module),
        data={"csrf_token": token},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert "Responda todas las preguntas" in response.get_data(as_text=True)


def test_reset_clears_progress(client):
    module = MODULES[0]
    token = csrf_token(client, lesson_path(module))
    client.post(
        lesson_path(module) + "/completar",
        data={"csrf_token": token, "action": "done"},
    )

    token = csrf_token(client, "/intro/")
    response = client.post(
        "/intro/reiniciar",
        data={"csrf_token": token},
        follow_redirects=True,
    )
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "Su avance se reinició" in html
    assert ">0%</span>" in html


def test_resume_prefers_the_last_visited_module(client):
    module = MODULES[2]
    client.get(quiz_path(module))
    html = client.get("/intro/").get_data(as_text=True)
    assert lesson_path(module, module["lessons"][0]) in html


def test_route_reaches_100_percent_after_all_quizzes(client):
    for module in MODULES:
        submit_quiz(client, module)

    html = client.get("/intro/").get_data(as_text=True)
    assert ">100%</span>" in html
    assert "Completó la ruta" in html
    assert "3 de 3 módulos aprobados" in html


def test_security_headers_are_present(client):
    response = client.get("/intro/")
    assert "default-src 'self'" in response.headers["Content-Security-Policy"]
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
    assert response.headers["Cache-Control"] == "no-store"


def test_tab_titles_are_short_and_branded(client):
    module = MODULES[0]
    assert "<title>Intro: ciberseguridad · Silensial</title>" in client.get(
        "/intro/"
    ).get_data(as_text=True)
    assert "<title>Intro 1: Contraseñas · Silensial</title>" in client.get(
        module_path(module)
    ).get_data(as_text=True)

    lesson = module["lessons"][0]
    assert "<title>Intro 1.1: Contraseña fuerte · Silensial</title>" in client.get(
        lesson_path(module, lesson)
    ).get_data(as_text=True)

    assert "<title>Intro 1: Evaluación · Silensial</title>" in client.get(
        quiz_path(module)
    ).get_data(as_text=True)

    submit_quiz(client, module)
    assert "<title>Intro 1: Resultado · Silensial</title>" in client.get(
        "/intro/modulo/{}/resultado".format(module["slug"])
    ).get_data(as_text=True)

    assert "<title>Guía rápida · Silensial</title>" in client.get(
        "/intro/guia"
    ).get_data(as_text=True)


def test_social_links_are_visible_on_every_page(client):
    module = MODULES[0]
    paths = [
        "/intro/",
        module_path(module),
        lesson_path(module),
        quiz_path(module),
        "/intro/guia",
        "/intro/guia/prevencion",
        "/intro/guia/respuesta",
        "/intro/pagina-inexistente",
    ]
    for path in paths:
        html = client.get(path).get_data(as_text=True)
        assert "Siga a Silensial" in html
        assert 'aria-label="Redes sociales de Silensial"' in html
        for link in SOCIAL_LINKS:
            assert link["href"] in html


def test_practice_block_is_optional_and_explains_where_it_is_saved(client):
    module = MODULES[0]
    html = client.get(lesson_path(module)).get_data(as_text=True)
    assert "Manos a la obra" in html
    assert "Opcional" in html
    assert "Pruébelo ahora (5 minutos)" in html
    assert (
        "Marque lo que ya hizo o continúe después. Se guarda solo en este navegador; "
        "no se envía a ningún servidor."
    ) in html


def test_quiz_explains_filtracion_inline(client):
    html = client.get(quiz_path(MODULES[0])).get_data(as_text=True)
    assert "filtración (robo o exposición de datos)" in html


def test_guide_pages_include_decorative_brand_triangles(client):
    for path in ("/intro/guia", "/intro/guia/prevencion", "/intro/guia/respuesta"):
        html = client.get(path).get_data(as_text=True)
        assert 'class="guide-header__triangles"' in html
        assert 'aria-hidden="true"' in html
        assert 'd="M100 24 10 180 190 180Z"' in html
        assert 'guide-header__triangles-accent' in html
        assert 'd="M100 189 91 204.6 109 204.6Z"' in html


def test_guide_invites_readers_to_follow_silensial(client):
    for path in ("/intro/guia", "/intro/guia/prevencion", "/intro/guia/respuesta"):
        html = client.get(path).get_data(as_text=True)
        assert "Siga a Silensial</strong> y reciba consejos y recordatorios" in html
        assert "Siga a Silensial:" in html
        for link in SOCIAL_LINKS:
            assert link["handle"] in html


def test_guide_is_split_into_prevention_and_response(client):
    prevention = client.get("/intro/guia/prevencion")
    response = client.get("/intro/guia/respuesta")
    assert prevention.status_code == 200
    assert response.status_code == 200

    prevention_html = prevention.get_data(as_text=True)
    response_html = response.get_data(as_text=True)

    assert "Prevención: los tres hábitos" in prevention_html
    assert "1. Contraseñas" in prevention_html
    assert "Protocolo si le hackean" not in prevention_html

    assert "Respuesta y rutina" in response_html
    assert "Protocolo si le hackean" in response_html
    assert "Mis números oficiales" in response_html
    assert "1. Contraseñas" not in response_html

    assert client.get("/intro/guia/no-existe").status_code == 404


def test_guide_parts_link_to_each_other_and_to_the_full_guide(client):
    prevention = client.get("/intro/guia/prevencion").get_data(as_text=True)
    assert "<title>Guía: Prevención · Silensial</title>" in prevention
    assert 'href="/intro/guia/respuesta"' in prevention
    assert 'href="/intro/guia"' in prevention

    response = client.get("/intro/guia/respuesta").get_data(as_text=True)
    assert "<title>Guía: Respuesta · Silensial</title>" in response
    assert 'href="/intro/guia/prevencion"' in response

    full = client.get("/intro/guia").get_data(as_text=True)
    assert 'href="/intro/guia/prevencion"' in full
    assert 'href="/intro/guia/respuesta"' in full
    assert "Dos hojas para imprimir y compartir" in full


def test_home_uses_formal_address(client):
    html = client.get("/intro/").get_data(as_text=True)
    assert "Proteja lo que más usa" in html
    assert "A su ritmo" in html
    assert "A tu ritmo" not in html
