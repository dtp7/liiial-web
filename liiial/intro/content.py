"""Carga y validación del contenido educativo de Intro.

El contenido vive en ``content/intro/`` como JSON editable:
- ``modules/NN-slug.json``: un archivo por módulo (lecciones y evaluación).
- ``guide.json``: guía imprimible y sus dos hojas.
- ``social.json``: redes de Silensial (fuente única, compartida con la portada).

Las funciones de este módulo exponen las mismas estructuras que usaban las
rutas originales. Si el contenido tiene un error, la aplicación no inicia y
muestra un mensaje claro.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from .. import brand

BASE_DIR = Path(__file__).resolve().parents[2]
DEFAULT_CONTENT_DIR = Path(
    os.environ.get("INTRO_CONTENT_DIR", str(BASE_DIR / "content" / "intro"))
)

MODULE_ICONS = {
    "key",
    "refresh",
    "message",
    "check",
    "arrow-right",
    "chevron-left",
    "clock",
    "target",
    "lock",
    "alert",
    "info",
    "print",
    "reset",
    "book",
    "spark",
    "shield",
    "phone",
    "route",
}
MODULE_ACCENTS = {"green", "amber", "coral"}
GUIDE_SECTIONS = ("blocks", "incident", "monthly", "phones")


class ContentError(ValueError):
    """El contenido de Intro no cumple la estructura esperada."""


def _read_json(path):
    try:
        with Path(path).open(encoding="utf-8") as handle:
            return json.load(handle)
    except FileNotFoundError as exc:
        raise ContentError("No se encontró el archivo de contenido: {}".format(path)) from exc
    except json.JSONDecodeError as exc:
        raise ContentError(
            "El archivo {} no es JSON válido (línea {}, columna {}): {}".format(
                path, exc.lineno, exc.colno, exc.msg
            )
        ) from exc


def _resolve_social(value):
    """Reemplaza el marcador "@social" por las redes oficiales de Silensial."""
    if value == "@social":
        return [dict(link) for link in brand.SOCIAL_LINKS]
    if isinstance(value, dict):
        return {key: _resolve_social(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_resolve_social(item) for item in value]
    return value


def _require(condition, message):
    if not condition:
        raise ContentError(message)


def _require_text(value, message):
    _require(isinstance(value, str) and value.strip(), message)


def _require_text_list(value, message):
    _require(isinstance(value, list) and value, message)
    for item in value:
        _require_text(item, message)


def _validate_section(section, where):
    _require(isinstance(section, dict), "{}: cada sección debe ser un objeto.".format(where))
    _require_text(section.get("heading"), "{}: sección sin 'heading'.".format(where))
    _require(
        any(
            key in section
            for key in (
                "paragraphs",
                "bullets",
                "steps",
                "cases",
                "compare",
                "callout",
                "links",
            )
        ),
        "{}: la sección '{}' no tiene contenido.".format(where, section.get("heading")),
    )


def _validate_lesson(lesson, where):
    _require(isinstance(lesson, dict), "{}: cada lección debe ser un objeto.".format(where))
    slug = lesson.get("slug")
    _require_text(slug, "{}: lección sin slug.".format(where))
    where = "{} / lección '{}'".format(where, slug)
    for key in ("title", "tab_title", "objective", "recap"):
        _require_text(lesson.get(key), "{}: falta el texto '{}'.".format(where, key))
    _require(
        isinstance(lesson.get("duration"), int) and lesson["duration"] > 0,
        "{}: 'duration' debe ser un entero positivo.".format(where),
    )
    sections = lesson.get("sections")
    _require(
        isinstance(sections, list) and sections,
        "{}: debe tener al menos una sección.".format(where),
    )
    for section in sections:
        _validate_section(section, where)
    checklist = lesson.get("checklist")
    _require(isinstance(checklist, dict), "{}: falta 'checklist'.".format(where))
    _require_text(checklist.get("title"), "{}: checklist sin título.".format(where))
    _require_text_list(checklist.get("items"), "{}: checklist sin pasos.".format(where))
    takeaways = lesson.get("takeaways")
    _require_text_list(takeaways, "{}: faltan 'takeaways'.".format(where))


def _validate_quiz(quiz, lesson_slugs, where):
    _require(isinstance(quiz, dict), "{}: falta la evaluación.".format(where))
    _require_text(quiz.get("title"), "{}: evaluación sin título.".format(where))
    pass_score = quiz.get("pass_score")
    _require(
        isinstance(pass_score, int) and 0 < pass_score <= 100,
        "{}: 'pass_score' debe estar entre 1 y 100.".format(where),
    )
    questions = quiz.get("questions")
    _require(
        isinstance(questions, list) and questions,
        "{}: la evaluación necesita preguntas.".format(where),
    )
    seen_ids = set()
    for question in questions:
        _require(isinstance(question, dict), "{}: pregunta inválida.".format(where))
        qid = question.get("id")
        _require_text(qid, "{}: pregunta sin id.".format(where))
        _require(qid not in seen_ids, "{}: id de pregunta repetido '{}'.".format(where, qid))
        seen_ids.add(qid)
        _require(
            question.get("lesson") in lesson_slugs,
            "{}: la pregunta '{}' apunta a una lección inexistente ('{}').".format(
                where, qid, question.get("lesson")
            ),
        )
        _require_text(question.get("prompt"), "{}: la pregunta '{}' no tiene enunciado.".format(where, qid))
        options = question.get("options")
        _require(
            isinstance(options, list) and len(options) >= 2,
            "{}: la pregunta '{}' necesita al menos dos opciones.".format(where, qid),
        )
        for option in options:
            _require_text(option, "{}: opción vacía en la pregunta '{}'.".format(where, qid))
        correct = question.get("correct")
        _require(
            isinstance(correct, int) and 0 <= correct < len(options),
            "{}: 'correct' fuera de rango en la pregunta '{}'.".format(where, qid),
        )
        _require_text(
            question.get("explanation"),
            "{}: la pregunta '{}' no tiene explicación.".format(where, qid),
        )


def _validate_module(module, source):
    where = "Módulo ({})".format(source)
    _require(isinstance(module, dict), "{}: debe ser un objeto JSON.".format(where))
    slug = module.get("slug")
    _require_text(slug, "{}: falta 'slug'.".format(where))
    where = "Módulo '{}' ({})".format(slug, source)
    for key in (
        "title",
        "short_title",
        "description",
        "icon",
        "accent",
    ):
        _require_text(module.get(key), "{}: falta '{}'.".format(where, key))
    _require(
        isinstance(module.get("number"), int) and module["number"] > 0,
        "{}: 'number' debe ser un entero positivo.".format(where),
    )
    _require(
        isinstance(module.get("duration"), int) and module["duration"] > 0,
        "{}: 'duration' debe ser un entero positivo.".format(where),
    )
    _require(
        module["icon"] in MODULE_ICONS,
        "{}: icono desconocido '{}'. Use uno de: {}.".format(
            where, module["icon"], ", ".join(sorted(MODULE_ICONS))
        ),
    )
    _require(
        module["accent"] in MODULE_ACCENTS,
        "{}: acento desconocido '{}'.".format(where, module["accent"]),
    )
    _require_text_list(module.get("outcomes"), "{}: faltan resultados de aprendizaje.".format(where))

    lessons = module.get("lessons")
    _require(
        isinstance(lessons, list) and lessons,
        "{}: debe tener al menos una lección.".format(where),
    )
    lesson_slugs = set()
    for lesson in lessons:
        _validate_lesson(lesson, where)
        _require(
            lesson["slug"] not in lesson_slugs,
            "{}: slug de lección repetido '{}'.".format(where, lesson["slug"]),
        )
        lesson_slugs.add(lesson["slug"])
    _validate_quiz(module.get("quiz"), lesson_slugs, where)


def _validate_guide(guide, parts):
    where = "Guía"
    _require_text(guide.get("title"), "{}: falta el título.".format(where))
    _require_text(guide.get("intro"), "{}: falta la introducción.".format(where))

    blocks = guide.get("blocks")
    _require(isinstance(blocks, list) and blocks, "{}: faltan los bloques.".format(where))
    for block in blocks:
        _require(isinstance(block, dict), "{}: bloque inválido.".format(where))
        _require(
            block.get("icon") in MODULE_ICONS,
            "{}: icono desconocido '{}'.".format(where, block.get("icon")),
        )
        for key in ("title", "rule"):
            _require_text(block.get(key), "{}: bloque sin '{}'.".format(where, key))
        _require_text_list(block.get("actions"), "{}: bloque sin acciones.".format(where, block.get("title")))

    for key in ("incident", "monthly", "phones"):
        block = guide.get(key)
        _require(isinstance(block, dict), "{}: falta '{}'.".format(where, key))
        _require_text(block.get("title"), "{}: '{}' sin título.".format(where, key))
        items_key = "steps" if key == "incident" else "items"
        _require_text_list(
            block.get(items_key), "{}: '{}' sin elementos.".format(where, key)
        )

    _require(isinstance(parts, list) and parts, "{}: faltan las hojas imprimibles.".format(where))
    seen = set()
    for part in parts:
        _require(isinstance(part, dict), "{}: hoja inválida.".format(where))
        part_slug = part.get("slug")
        _require_text(part_slug, "{}: hoja sin slug.".format(where))
        _require(
            part_slug not in seen,
            "{}: slug de hoja repetido '{}'.".format(where, part_slug),
        )
        seen.add(part_slug)
        for key in ("title", "tab_title", "intro", "summary"):
            _require_text(part.get(key), "{} / hoja '{}': falta '{}'.".format(where, part_slug, key))
        _require(
            isinstance(part.get("number"), int) and part["number"] > 0,
            "{} / hoja '{}': 'number' inválido.".format(where, part_slug),
        )
        _require(
            any(section in part for section in GUIDE_SECTIONS),
            "{} / hoja '{}': no tiene secciones de contenido.".format(where, part_slug),
        )


def validate_content(modules, guide, parts):
    """Valida el contenido ya cargado y resuelto."""
    _require(isinstance(modules, list) and modules, "No hay módulos en content/intro/modules.")
    seen_slugs = set()
    seen_numbers = set()
    for module in modules:
        _require(
            module["slug"] not in seen_slugs,
            "Slug de módulo repetido: '{}'.".format(module["slug"]),
        )
        _require(
            module["number"] not in seen_numbers,
            "Número de módulo repetido: {}.".format(module["number"]),
        )
        seen_slugs.add(module["slug"])
        seen_numbers.add(module["number"])
    _validate_guide(guide, parts)


def load_content(content_dir=None):
    """Lee, resuelve y valida todo el contenido de Intro."""
    directory = Path(content_dir) if content_dir else DEFAULT_CONTENT_DIR
    modules_dir = directory / "modules"
    _require(modules_dir.is_dir(), "No se encontró la carpeta de módulos: {}".format(modules_dir))

    module_files = sorted(modules_dir.glob("*.json"))
    _require(
        bool(module_files),
        "No hay archivos de módulos en {}.".format(modules_dir),
    )

    modules = []
    for path in module_files:
        raw = _read_json(path)
        resolved = _resolve_social(raw)
        _validate_module(resolved, path.name)
        modules.append(resolved)
    modules.sort(key=lambda item: item["number"])

    guide_raw = _read_json(directory / "guide.json")
    _require(isinstance(guide_raw, dict), "guide.json debe ser un objeto JSON.")
    guide = {
        "title": guide_raw.get("title"),
        "intro": guide_raw.get("intro"),
    }
    for key in GUIDE_SECTIONS:
        guide[key] = guide_raw.get(key)

    parts = []
    raw_parts = guide_raw.get("parts")
    _require(isinstance(raw_parts, list), "guide.json: falta la lista 'parts'.")
    for raw_part in raw_parts:
        _require(isinstance(raw_part, dict), "guide.json: cada hoja debe ser un objeto.")
        part = {key: value for key, value in raw_part.items() if key != "sections"}
        sections = raw_part.get("sections", [])
        _require(
            isinstance(sections, list) and sections,
            "guide.json: 'sections' debe ser una lista no vacía.",
        )
        for section in sections:
            _require(
                section in GUIDE_SECTIONS,
                "guide.json: sección de hoja desconocida '{}'.".format(section),
            )
            part[section] = guide[section]
        parts.append(part)

    validate_content(modules, guide, parts)
    return {"modules": modules, "guide": guide, "guide_parts": parts}


_CONTENT = load_content()
MODULES = _CONTENT["modules"]
GUIDE = _CONTENT["guide"]
GUIDE_PARTS = _CONTENT["guide_parts"]
MODULES_BY_SLUG = {module["slug"]: module for module in MODULES}
GUIDE_PARTS_BY_SLUG = {part["slug"]: part for part in GUIDE_PARTS}
SOCIAL_LINKS = brand.SOCIAL_LINKS


def get_module(slug):
    """Devuelve un módulo por su slug o None si no existe."""
    return MODULES_BY_SLUG.get(slug)


def get_lesson(module, lesson_slug):
    """Devuelve una lección de un módulo o None si no existe."""
    for lesson in module["lessons"]:
        if lesson["slug"] == lesson_slug:
            return lesson
    return None


def get_lesson_index(module, lesson_slug):
    """Devuelve la posición de una lección dentro del módulo."""
    for index, lesson in enumerate(module["lessons"]):
        if lesson["slug"] == lesson_slug:
            return index
    return None


def get_next_lesson(module, lesson_slug):
    """Devuelve la siguiente lección o None si la actual es la última."""
    index = get_lesson_index(module, lesson_slug)
    if index is None or index + 1 >= len(module["lessons"]):
        return None
    return module["lessons"][index + 1]


def total_activities():
    """Cada lección y cada evaluación cuentan como una actividad."""
    return sum(len(module["lessons"]) + 1 for module in MODULES)


def get_guide_part(slug):
    """Devuelve una hoja de la guía por su slug, o None si no existe."""
    return GUIDE_PARTS_BY_SLUG.get(slug)
