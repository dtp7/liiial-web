"""Validación del contenido JSON editable de Intro."""

import json
import shutil
from pathlib import Path

import pytest

from liiial import brand
from liiial.intro import content


CONTENT_DIR = Path(__file__).resolve().parents[2] / "content" / "intro"


def copy_content(tmp_path):
    destination = tmp_path / "intro"
    shutil.copytree(CONTENT_DIR, destination)
    return destination


def read_json(path):
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def write_json(path, data):
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, ensure_ascii=False, indent=2)
        handle.write("\n")


def module_file(directory, index=0):
    return sorted((directory / "modules").glob("*.json"))[index]


def test_real_content_is_valid_and_has_expected_shape():
    loaded = content.load_content()
    modules = loaded["modules"]
    assert len(modules) == 3
    assert [module["slug"] for module in modules] == [
        "contrasenas",
        "actualizaciones",
        "mensajes-falsos",
    ]
    assert [module["number"] for module in modules] == [1, 2, 3]
    assert sum(len(module["lessons"]) for module in modules) == 9
    assert content.total_activities() == 12
    assert modules == content.MODULES
    assert loaded["guide"] == content.GUIDE
    assert loaded["guide_parts"] == content.GUIDE_PARTS
    assert [part["slug"] for part in loaded["guide_parts"]] == [
        "prevencion",
        "respuesta",
    ]


def test_all_content_files_are_plain_utf8_json():
    files = sorted(path for path in CONTENT_DIR.rglob("*") if path.is_file())
    assert files
    for path in files:
        assert path.suffix == ".json", path
        raw = path.read_bytes()
        assert not raw.startswith(b"\xef\xbb\xbf"), "Sin BOM: {}".format(path)
        json.loads(raw.decode("utf-8"))


def test_social_links_come_from_the_shared_brand_source():
    assert content.SOCIAL_LINKS == brand.SOCIAL_LINKS
    assert brand.load_social_links() == brand.SOCIAL_LINKS
    names = [link["name"] for link in brand.SOCIAL_LINKS]
    assert names == ["Instagram", "Telegram", "TikTok", "Mastodon"]
    hrefs = " ".join(link["href"] for link in brand.SOCIAL_LINKS)
    assert "instagram.com/silensial" in hrefs
    assert "t.me/silensial" in hrefs
    assert "tiktok.com/@silensial" in hrefs
    assert "masto.ai/@silensial" in hrefs


def test_social_marker_is_resolved_from_social_json(tmp_path):
    directory = copy_content(tmp_path)
    path = module_file(directory, 2)
    data = read_json(path)
    raw = path.read_text(encoding="utf-8")
    assert '"links": "@social"' in raw
    loaded = content.load_content(directory)
    third = loaded["modules"][2]
    social_sections = [
        section
        for lesson in third["lessons"]
        for section in lesson["sections"]
        if "links" in section and section["links"] == brand.SOCIAL_LINKS
    ]
    assert social_sections


def test_social_json_must_be_a_non_empty_list(tmp_path):
    directory = copy_content(tmp_path)
    (directory / "social.json").write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="lista"):
        brand.load_social_links(directory / "social.json")


def test_invalid_json_reports_file_and_position(tmp_path):
    directory = copy_content(tmp_path)
    module_file(directory).write_text("{ esto no es json", encoding="utf-8")
    with pytest.raises(content.ContentError, match="no es JSON válido"):
        content.load_content(directory)


def test_missing_modules_directory_is_reported(tmp_path):
    directory = tmp_path / "vacio"
    directory.mkdir()
    with pytest.raises(content.ContentError, match="No se encontró la carpeta"):
        content.load_content(directory)


def test_duplicate_module_slug_is_rejected(tmp_path):
    directory = copy_content(tmp_path)
    source = module_file(directory, 0)
    target = directory / "modules" / "99-duplicado.json"
    data = read_json(source)
    data["number"] = 99
    write_json(target, data)
    with pytest.raises(content.ContentError, match="Slug de módulo repetido"):
        content.load_content(directory)


def test_duplicate_module_number_is_rejected(tmp_path):
    directory = copy_content(tmp_path)
    source = module_file(directory, 0)
    target = directory / "modules" / "99-duplicado.json"
    data = read_json(source)
    data["slug"] = "duplicado"
    write_json(target, data)
    with pytest.raises(content.ContentError, match="Número de módulo repetido"):
        content.load_content(directory)


def test_unknown_icon_and_accent_are_rejected(tmp_path):
    directory = copy_content(tmp_path)
    path = module_file(directory)
    data = read_json(path)
    data["icon"] = "no-existe"
    write_json(path, data)
    with pytest.raises(content.ContentError, match="icono desconocido"):
        content.load_content(directory)

    data["icon"] = "key"
    data["accent"] = "azul"
    write_json(path, data)
    with pytest.raises(content.ContentError, match="acento desconocido"):
        content.load_content(directory)


def test_quiz_question_must_reference_an_existing_lesson(tmp_path):
    directory = copy_content(tmp_path)
    path = module_file(directory)
    data = read_json(path)
    data["quiz"]["questions"][0]["lesson"] = "leccion-inexistente"
    write_json(path, data)
    with pytest.raises(content.ContentError, match="lección inexistente"):
        content.load_content(directory)


def test_quiz_correct_answer_must_be_in_range(tmp_path):
    directory = copy_content(tmp_path)
    path = module_file(directory)
    data = read_json(path)
    data["quiz"]["questions"][0]["correct"] = 99
    write_json(path, data)
    with pytest.raises(content.ContentError, match="'correct' fuera de rango"):
        content.load_content(directory)


def test_duplicate_question_ids_are_rejected(tmp_path):
    directory = copy_content(tmp_path)
    path = module_file(directory)
    data = read_json(path)
    data["quiz"]["questions"][1]["id"] = data["quiz"]["questions"][0]["id"]
    write_json(path, data)
    with pytest.raises(content.ContentError, match="id de pregunta repetido"):
        content.load_content(directory)


def test_empty_section_is_rejected(tmp_path):
    directory = copy_content(tmp_path)
    path = module_file(directory)
    data = read_json(path)
    data["lessons"][0]["sections"][0] = {"heading": "Solo encabezado"}
    write_json(path, data)
    with pytest.raises(content.ContentError, match="no tiene contenido"):
        content.load_content(directory)


def test_duplicate_lesson_slug_is_rejected(tmp_path):
    directory = copy_content(tmp_path)
    path = module_file(directory)
    data = read_json(path)
    data["lessons"][1]["slug"] = data["lessons"][0]["slug"]
    write_json(path, data)
    with pytest.raises(content.ContentError, match="slug de lección repetido"):
        content.load_content(directory)


def test_invalid_guide_structure_is_rejected(tmp_path):
    directory = copy_content(tmp_path)
    path = directory / "guide.json"
    original = read_json(path)

    broken = dict(original)
    del broken["phones"]
    write_json(path, broken)
    with pytest.raises(content.ContentError, match="falta 'phones'"):
        content.load_content(directory)

    broken = read_json(path)
    broken["phones"] = original["phones"]
    broken["parts"][0]["sections"] = ["desconocida"]
    write_json(path, broken)
    with pytest.raises(content.ContentError, match="sección de hoja desconocida"):
        content.load_content(directory)

    broken = read_json(path)
    broken["parts"][0]["sections"] = ["blocks"]
    broken["parts"][0]["title"] = " "
    write_json(path, broken)
    with pytest.raises(content.ContentError, match="falta 'title'"):
        content.load_content(directory)
