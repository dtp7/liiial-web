"""Rutas de la experiencia educativa Intro.

El flujo es deliberadamente abierto: cualquier persona puede entrar a un
módulo, saltar lecciones o ir directo a la evaluación. Las lecciones son
autocontenidas y la evaluación devuelve enlaces a las lecciones exactas que
conviene repasar.
"""

import math

from flask import abort, flash, redirect, render_template, request, url_for

from . import intro_bp
from .content import (
    GUIDE,
    GUIDE_PARTS,
    MODULES,
    get_guide_part,
    get_lesson,
    get_lesson_index,
    get_module,
    get_next_lesson,
)
from .progress import (
    STATUS_DONE,
    get_lesson_status,
    get_module_progress,
    get_progress,
    get_quiz_state,
    get_resume_target,
    get_route_progress,
    mark_lesson,
    mark_quiz_attempt,
    reset_progress,
    touch_last,
)


def _module_or_404(module_slug):
    module = get_module(module_slug)
    if module is None:
        abort(404)
    return module


def _lesson_or_404(module, lesson_slug):
    lesson = get_lesson(module, lesson_slug)
    if lesson is None:
        abort(404)
    return lesson


def _resume_payload(target):
    if not target:
        return None

    module = target["module"]
    if target["kind"] == "lesson":
        lesson = target["lesson"]
        return {
            "kind": "lesson",
            "label": lesson["title"],
            "module_label": "Módulo {} · {}".format(module["number"], module["short_title"]),
            "url": url_for(
                "intro.lesson",
                module_slug=module["slug"],
                lesson_slug=lesson["slug"],
            ),
        }

    return {
        "kind": "quiz",
        "label": module["quiz"]["title"],
        "module_label": "Módulo {} · {}".format(module["number"], module["short_title"]),
        "url": url_for("intro.quiz", module_slug=module["slug"]),
    }


def _next_module(module):
    index = MODULES.index(module)
    if index + 1 < len(MODULES):
        return MODULES[index + 1]
    return None


@intro_bp.get("/")
def home():
    progress = get_progress()
    route = get_route_progress(progress)
    return render_template(
        "intro/home.html",
        route=route,
        modules=route["modules"],
        resume=_resume_payload(route["resume"]),
        guide=GUIDE,
    )


@intro_bp.get("/modulo/<module_slug>/")
def module_detail(module_slug):
    module = _module_or_404(module_slug)
    progress = get_progress()
    module_progress = get_module_progress(progress, module)

    pending_lesson = None
    for row in module_progress["lessons"]:
        if row["status"] is None:
            pending_lesson = row["lesson"]
            break

    if module_progress["passed"]:
        cta_label = "Repasar el módulo"
        cta_url = url_for("intro.quiz", module_slug=module_slug)
    elif pending_lesson:
        cta_label = "Continuar" if module_progress["started"] else "Empezar"
        cta_url = url_for(
            "intro.lesson",
            module_slug=module_slug,
            lesson_slug=pending_lesson["slug"],
        )
    else:
        cta_label = "Ir a la evaluación"
        cta_url = url_for("intro.quiz", module_slug=module_slug)

    return render_template(
        "intro/module.html",
        module=module,
        mp=module_progress,
        cta_label=cta_label,
        cta_url=cta_url,
        next_module=_next_module(module),
    )


@intro_bp.get("/modulo/<module_slug>/leccion/<lesson_slug>")
def lesson(module_slug, lesson_slug):
    module = _module_or_404(module_slug)
    lesson_obj = _lesson_or_404(module, lesson_slug)

    touch_last(module_slug, lesson_slug)
    progress = get_progress()
    status = get_lesson_status(progress, module_slug, lesson_slug)
    index = get_lesson_index(module, lesson_slug)
    next_lesson = get_next_lesson(module, lesson_slug)
    previous_lesson = module["lessons"][index - 1] if index > 0 else None

    return render_template(
        "intro/lesson.html",
        module=module,
        lesson=lesson_obj,
        status=status,
        lesson_number=index + 1,
        lesson_total=len(module["lessons"]),
        next_lesson=next_lesson,
        previous_lesson=previous_lesson,
        is_last=next_lesson is None,
    )


@intro_bp.post("/modulo/<module_slug>/leccion/<lesson_slug>/completar")
def complete_lesson(module_slug, lesson_slug):
    module = _module_or_404(module_slug)
    _lesson_or_404(module, lesson_slug)

    action = request.form.get("action", STATUS_DONE)
    if action not in {"done", "skipped"}:
        abort(400)

    mark_lesson(module_slug, lesson_slug, action)

    next_lesson = get_next_lesson(module, lesson_slug)
    if next_lesson:
        return redirect(
            url_for(
                "intro.lesson",
                module_slug=module_slug,
                lesson_slug=next_lesson["slug"],
            )
        )
    return redirect(url_for("intro.quiz", module_slug=module_slug))


@intro_bp.get("/modulo/<module_slug>/evaluacion")
def quiz(module_slug):
    module = _module_or_404(module_slug)
    touch_last(module_slug, None)
    progress = get_progress()
    module_progress = get_module_progress(progress, module)
    return render_template(
        "intro/quiz.html",
        module=module,
        quiz=module["quiz"],
        mp=module_progress,
    )


@intro_bp.post("/modulo/<module_slug>/evaluacion")
def submit_quiz(module_slug):
    module = _module_or_404(module_slug)
    questions = module["quiz"]["questions"]

    answers = {}
    missing = []
    for question in questions:
        raw = request.form.get("q_{}".format(question["id"]))
        if raw is None or raw == "":
            missing.append(question["id"])
            continue
        try:
            value = int(raw)
        except (TypeError, ValueError):
            abort(400)
        if value < 0 or value >= len(question["options"]):
            abort(400)
        answers[question["id"]] = value

    if missing:
        flash(
            "Responda todas las preguntas antes de enviar la evaluación.",
            "warning",
        )
        return redirect(url_for("intro.quiz", module_slug=module_slug))

    correct = sum(
        1 for question in questions if answers[question["id"]] == question["correct"]
    )
    mark_quiz_attempt(module, correct, len(questions), answers)
    touch_last(module_slug, None)
    return redirect(url_for("intro.result", module_slug=module_slug))


@intro_bp.get("/modulo/<module_slug>/resultado")
def result(module_slug):
    module = _module_or_404(module_slug)
    progress = get_progress()
    state = get_quiz_state(progress, module_slug)

    if not state or not isinstance(state.get("last_answers"), dict):
        flash("Primero complete la evaluación de este módulo.", "info")
        return redirect(url_for("intro.quiz", module_slug=module_slug))

    questions = module["quiz"]["questions"]
    feedback = []
    review_lessons = []
    seen_lessons = set()

    for position, question in enumerate(questions, start=1):
        selected = state["last_answers"].get(question["id"])
        is_correct = selected == question["correct"]
        selected_text = (
            question["options"][selected]
            if isinstance(selected, int) and 0 <= selected < len(question["options"])
            else "Sin responder"
        )
        feedback.append(
            {
                "number": position,
                "prompt": question["prompt"],
                "selected_text": selected_text,
                "correct_text": question["options"][question["correct"]],
                "is_correct": is_correct,
                "explanation": question["explanation"],
            }
        )

        if not is_correct:
            lesson_slug = question["lesson"]
            if lesson_slug not in seen_lessons:
                lesson_obj = get_lesson(module, lesson_slug)
                if lesson_obj:
                    review_lessons.append(lesson_obj)
                    seen_lessons.add(lesson_slug)

    module_progress = get_module_progress(progress, module)
    total = len(questions)
    pass_score = module["quiz"]["pass_score"]
    required_correct = math.ceil(total * pass_score / 100)

    return render_template(
        "intro/result.html",
        module=module,
        state=state,
        feedback=feedback,
        review_lessons=review_lessons,
        mp=module_progress,
        total=total,
        pass_score=pass_score,
        required_correct=required_correct,
        next_module=_next_module(module),
    )


@intro_bp.get("/guia")
def guide():
    progress = get_progress()
    route = get_route_progress(progress)
    return render_template(
        "intro/guide.html",
        guide=GUIDE,
        parts=GUIDE_PARTS,
        route=route,
    )


@intro_bp.get("/guia/<part_slug>")
def guide_part(part_slug):
    part = get_guide_part(part_slug)
    if part is None:
        abort(404)
    progress = get_progress()
    route = get_route_progress(progress)
    return render_template(
        "intro/guide_part.html",
        guide=GUIDE,
        part=part,
        parts=GUIDE_PARTS,
        route=route,
    )


@intro_bp.post("/reiniciar")
def reset():
    reset_progress()
    flash(
        "Su avance se reinició. Puede empezar de nuevo cuando quiera.",
        "success",
    )
    return redirect(url_for("intro.home"))
