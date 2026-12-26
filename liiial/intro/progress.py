"""Progreso de Intro sin cuentas de usuario.

La Versión 1 guarda el avance en la cookie de sesión firmada de Flask:
no hay base de datos, no se piden datos personales y el progreso vive en
el dispositivo del estudiante. La versión con cuentas puede reemplazar
este módulo por un repositorio respaldado por base de datos sin cambiar
las plantillas ni las lecciones.
"""

from flask import session

from .content import MODULES, get_lesson, get_module

SESSION_KEY = "intro_progress"
VERSION = 1

STATUS_DONE = "done"
STATUS_SKIPPED = "skipped"
VALID_STATUSES = {STATUS_DONE, STATUS_SKIPPED}


def _blank_progress():
    return {
        "version": VERSION,
        "lessons": {},
        "quizzes": {},
        "last": None,
    }


def get_progress():
    """Devuelve el progreso actual, normalizando una sesión vieja o inválida."""
    session.permanent = True
    raw = session.get(SESSION_KEY)
    if not isinstance(raw, dict) or raw.get("version") != VERSION:
        return _blank_progress()

    raw.setdefault("lessons", {})
    raw.setdefault("quizzes", {})
    raw.setdefault("last", None)
    return raw


def save_progress(progress):
    """Marca la sesión como modificada.

    Flask no detecta automáticamente los cambios hechos dentro de un dict
    anidado, por eso siempre guardamos de forma explícita.
    """
    session[SESSION_KEY] = progress
    session.modified = True


def reset_progress():
    session.pop(SESSION_KEY, None)


def touch_last(module_slug, lesson_slug=None):
    progress = get_progress()
    progress["last"] = {"module": module_slug, "lesson": lesson_slug}
    save_progress(progress)


def get_quiz_state(progress, module_slug):
    state = progress.get("quizzes", {}).get(module_slug)
    return state if isinstance(state, dict) else {}


def get_lesson_status(progress, module_slug, lesson_slug):
    statuses = progress.get("lessons", {}).get(module_slug, {})
    status = statuses.get(lesson_slug) if isinstance(statuses, dict) else None
    return status if status in VALID_STATUSES else None


def mark_lesson(module_slug, lesson_slug, status):
    """Marca una lección como vista u omitida. Valida que exista."""
    module = get_module(module_slug)
    if module is None or get_lesson(module, lesson_slug) is None:
        raise ValueError("Módulo o lección inexistente")
    if status not in VALID_STATUSES:
        raise ValueError("Estado de lección inválido")

    progress = get_progress()
    statuses = progress["lessons"].setdefault(module_slug, {})
    previous = statuses.get(lesson_slug)

    # Completar una lección nunca se degrada a "omitida" por un clic posterior.
    if previous == STATUS_DONE and status == STATUS_SKIPPED:
        status = STATUS_DONE

    statuses[lesson_slug] = status
    progress["last"] = {"module": module_slug, "lesson": lesson_slug}
    save_progress(progress)


def mark_quiz_attempt(module, correct, total, answers):
    """Guarda el intento y marca el módulo como aprobado si corresponde.

    El estado "passed" es acumulativo: una persona que ya demostró dominio no
    pierde el módulo por un intento de repaso con menor puntaje. El resultado
    más reciente se conserva para mostrar retroalimentación.
    """
    module_slug = module["slug"]
    progress = get_progress()
    previous = get_quiz_state(progress, module_slug)
    percent = round((correct / total) * 100) if total else 0
    passed_now = percent >= module["quiz"]["pass_score"]
    passed = bool(previous.get("passed")) or passed_now

    state = {
        "attempts": int(previous.get("attempts", 0)) + 1,
        "last_correct": correct,
        "last_total": total,
        "last_percent": percent,
        "last_passed": passed_now,
        "last_answers": answers,
        "best_percent": max(int(previous.get("best_percent", 0)), percent),
        "passed": passed,
        "passed_percent": previous.get("passed_percent"),
        "last_attempt_was_practice": bool(previous.get("passed")) and not passed_now,
        "last_attempt_was_practice_percent": (
            percent if previous.get("passed") and not passed_now else None
        ),
    }
    if passed_now and state["passed_percent"] is None:
        state["passed_percent"] = percent

    progress["quizzes"][module_slug] = state

    if passed:
        # Si la evaluación demuestra dominio, las lecciones que la persona no
        # abrió cuentan como omitidas. Así el progreso refleja el dominio real
        # y nadie queda bloqueado por no leer contenido que ya sabe.
        statuses = progress["lessons"].setdefault(module_slug, {})
        for lesson in module["lessons"]:
            if lesson["slug"] not in statuses:
                statuses[lesson["slug"]] = STATUS_SKIPPED

    save_progress(progress)
    return state


def get_module_progress(progress, module):
    """Calcula el avance de un módulo y el estado de cada lección."""
    statuses = progress.get("lessons", {}).get(module["slug"], {})
    if not isinstance(statuses, dict):
        statuses = {}
    quiz = get_quiz_state(progress, module["slug"])

    lesson_rows = []
    lessons_done = 0
    lessons_skipped = 0
    for lesson in module["lessons"]:
        status = get_lesson_status(progress, module["slug"], lesson["slug"])
        if status == STATUS_DONE:
            lessons_done += 1
        elif status == STATUS_SKIPPED:
            lessons_skipped += 1
        lesson_rows.append({"lesson": lesson, "status": status})

    passed = bool(quiz.get("passed"))
    total_activities = len(module["lessons"]) + 1
    completed_activities = lessons_done + lessons_skipped + (1 if passed else 0)
    percent = round((completed_activities / total_activities) * 100)

    if passed:
        key = "passed"
        label = "Aprobado"
    elif completed_activities > 0 or quiz.get("attempts"):
        key = "in_progress"
        label = "En curso"
    else:
        key = "not_started"
        label = "Sin empezar"

    return {
        "module": module,
        "lessons": lesson_rows,
        "lessons_done": lessons_done,
        "lessons_skipped": lessons_skipped,
        "lessons_total": len(module["lessons"]),
        "percent": percent,
        "completed_activities": completed_activities,
        "total_activities": total_activities,
        "quiz": quiz,
        "passed": passed,
        "status_key": key,
        "status_label": label,
        "started": key != "not_started",
    }


def get_route_progress(progress=None):
    """Resumen completo de la ruta para el panel del estudiante."""
    progress = progress or get_progress()
    module_rows = [get_module_progress(progress, module) for module in MODULES]

    total = sum(row["total_activities"] for row in module_rows)
    completed = sum(row["completed_activities"] for row in module_rows)
    lessons_total = sum(row["lessons_total"] for row in module_rows)
    lessons_completed = sum(
        row["lessons_done"] + row["lessons_skipped"] for row in module_rows
    )
    percent = round((completed / total) * 100) if total else 0

    return {
        "percent": percent,
        "completed_activities": completed,
        "total_activities": total,
        "modules_passed": sum(1 for row in module_rows if row["passed"]),
        "modules_total": len(MODULES),
        "lessons_completed": lessons_completed,
        "lessons_total": lessons_total,
        "modules": module_rows,
        "resume": get_resume_target(progress),
    }


def _module_quiz_passed(progress, module):
    return bool(get_quiz_state(progress, module["slug"]).get("passed"))


def _has_activity(progress):
    """Indica si la sesión ya tiene alguna lección o intento guardado."""
    for statuses in progress.get("lessons", {}).values():
        if isinstance(statuses, dict) and statuses:
            return True
    for state in progress.get("quizzes", {}).values():
        if isinstance(state, dict) and (state.get("attempts") or state.get("last_answers")):
            return True
    return False


def get_resume_target(progress=None):
    """Devuelve la siguiente actividad, priorizando el último módulo visitado.

    Si la persona empezó por el módulo 3, "Continuar" sigue allí y luego avanza
    al siguiente módulo, sin obligarla a regresar al módulo 1. Los módulos
    anteriores quedan disponibles al final. En una sesión nueva no hay nada
    que continuar: la portada muestra "Empezar".
    """
    progress = progress or get_progress()
    last = progress.get("last")
    last_slug = last.get("module") if isinstance(last, dict) else None

    if not last_slug and not _has_activity(progress):
        return None

    start_index = 0
    if last_slug:
        for index, module in enumerate(MODULES):
            if module["slug"] == last_slug:
                start_index = index
                break

    ordered_modules = MODULES[start_index:] + MODULES[:start_index]

    for module in ordered_modules:
        for lesson in module["lessons"]:
            if get_lesson_status(progress, module["slug"], lesson["slug"]) is None:
                return {"module": module, "kind": "lesson", "lesson": lesson}
        if not _module_quiz_passed(progress, module):
            return {"module": module, "kind": "quiz", "lesson": None}

    return None
