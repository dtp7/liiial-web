"""Exporta el contenido de Intro (antes en ``intro/lessons.py``) a JSON legible.

Uso (una sola vez, desde la carpeta liiial_web):

    python scripts/export_intro_content.py --source ../Silensial_educacion

Genera:
    content/intro/social.json
    content/intro/modules/NN-slug.json
    content/intro/guide.json

Los enlaces de Silensial se guardan como "@social" para no duplicar
``content/intro/social.json``; el cargador los resuelve al iniciar la app.
"""

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
DEFAULT_DEST = HERE / "content" / "intro"


def _strip_social(value, social_links):
    if value == social_links:
        return "@social"
    if isinstance(value, dict):
        return {key: _strip_social(item, social_links) for key, item in value.items()}
    if isinstance(value, list):
        return [_strip_social(item, social_links) for item in value]
    return value


def _write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)
        handle.write("\n")


def export(source_dir, dest_dir):
    sys.path.insert(0, str(source_dir))
    import importlib

    lessons = importlib.import_module("intro.lessons")

    _write_json(dest_dir / "social.json", lessons.SOCIAL_LINKS)

    for module in lessons.MODULES:
        filename = "{:02d}-{}.json".format(module["number"], module["slug"])
        data = _strip_social(module, lessons.SOCIAL_LINKS)
        _write_json(dest_dir / "modules" / filename, data)

    section_keys = ("blocks", "incident", "monthly", "phones")
    parts = []
    for part in lessons.GUIDE_PARTS:
        item = {key: value for key, value in part.items() if key not in section_keys}
        item["sections"] = [key for key in section_keys if key in part]
        parts.append(item)

    guide_doc = {"title": lessons.GUIDE["title"], "intro": lessons.GUIDE["intro"]}
    for key in section_keys:
        guide_doc[key] = lessons.GUIDE[key]
    guide_doc["parts"] = parts
    _write_json(dest_dir / "guide.json", guide_doc)

    print("Redes sociales: {}".format(len(lessons.SOCIAL_LINKS)))
    print("Módulos exportados: {}".format(len(lessons.MODULES)))
    print("Lecciones: {}".format(sum(len(m["lessons"]) for m in lessons.MODULES)))
    print("Hojas de guía: {}".format(len(parts)))
    print("Destino: {}".format(dest_dir))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        default=str(HERE.parent / "Silensial_educacion"),
        help="Carpeta que contiene el paquete intro/ original.",
    )
    parser.add_argument("--dest", default=str(DEFAULT_DEST))
    args = parser.parse_args()
    export(Path(args.source).resolve(), Path(args.dest).resolve())


if __name__ == "__main__":
    main()
