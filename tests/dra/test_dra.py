"""Pruebas de PielSegura, Dra, validación de imágenes y almacenamiento privado."""

import io
import re
from pathlib import Path

import pytest
from PIL import Image

from liiial.dra.predictor import KerasPredictor, PredictorUnavailable

from conftest import csrf_token


UPLOAD_NAME = re.compile(r"^[0-9a-f]{32}\.jpg$")


def make_image(format="PNG", size=(64, 64), color=(190, 120, 90), exif=None):
    image = Image.new("RGB", size, color)
    buffer = io.BytesIO()
    kwargs = {}
    if exif is not None:
        kwargs["exif"] = exif
    image.save(buffer, format=format, **kwargs)
    return buffer.getvalue()


def exif_bytes():
    exif = Image.Exif()
    exif[0x010E] = "comentario-privado-exif"
    exif[0x0110] = "CamaraSecreta"
    return exif


def stored_files(app):
    directory = Path(app.config["DRA_UPLOAD_DIR"])
    if not directory.exists():
        return []
    return sorted(path for path in directory.iterdir() if path.is_file())


def post_dra(client, data, filename="foto.jpg", content_type="image/jpeg"):
    token = csrf_token(client, "/dra")
    return client.post(
        "/dra",
        data={"csrf_token": token, "file": (io.BytesIO(data), filename)},
        content_type="multipart/form-data",
    )


def post_pielsegura(client, files):
    token = csrf_token(client, "/pielsegura")
    return client.post(
        "/pielsegura",
        data={"csrf_token": token, "files": files},
        content_type="multipart/form-data",
    )


def test_dra_page_has_csrf_private_form_and_medical_disclaimer(client):
    response = client.get("/dra")
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "<title>Dra" in html
    assert 'action="/dra"' in html
    assert 'name="csrf_token"' in html
    assert "enctype=\"multipart/form-data\"" in html
    assert "no reemplaza la valoración de un profesional" in " ".join(html.split())
    assert "download" not in html.lower()
    assert "list_images" not in html
    assert "/upload" not in html


def test_dra_benign_upload_reports_result_and_saves_sanitized_private_copy(app, client):
    raw = make_image("JPEG", exif=exif_bytes())
    original = Image.open(io.BytesIO(raw))
    assert 0x0110 in original.getexif()

    response = post_dra(client, raw, filename="../../nombre-original.jpg")
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "Benigno" in html
    assert "parece benigna" in html
    assert "data:image/jpeg;base64," in html
    assert "nombre-original" not in html

    files = stored_files(app)
    assert len(files) == 1
    saved = files[0]
    assert UPLOAD_NAME.match(saved.name)
    assert saved.parent == Path(app.config["DRA_UPLOAD_DIR"])
    assert Path(app.static_folder) not in saved.parents

    with Image.open(saved) as stored:
        assert stored.format == "JPEG"
        assert stored.mode == "RGB"
        assert stored.size == (64, 64)
        assert not stored.getexif()
    assert b"comentario-privado-exif" not in saved.read_bytes()
    assert b"CamaraSecreta" not in saved.read_bytes()

    predictor = app.config["DRA_PREDICTOR"]
    assert len(predictor.calls) == 1
    assert predictor.calls[0].mode == "RGB"


def test_dra_review_upload_uses_review_label_and_advice(app, client):
    app.config["DRA_PREDICTOR"].label = "¡REVISAR!"
    response = post_dra(client, make_image("PNG"), filename="lunar.png")
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "¡REVISAR!" in html
    assert "requiere una revisión adicional" in html
    assert "result-card--review" in html
    assert len(stored_files(app)) == 1


def test_dra_accepts_webp_and_flattens_transparency(app, client):
    image = Image.new("RGBA", (40, 30), (20, 40, 200, 128))
    buffer = io.BytesIO()
    image.save(buffer, format="WEBP")
    response = post_dra(client, buffer.getvalue(), filename="transparente.webp")
    assert response.status_code == 200
    files = stored_files(app)
    assert len(files) == 1
    with Image.open(files[0]) as stored:
        assert stored.mode == "RGB"
        assert stored.size == (40, 30)


def test_pielsegura_page_lists_abcde_and_example_link(client):
    html = client.get("/pielsegura").get_data(as_text=True)
    assert "PielSegura" in html
    assert 'action="/pielsegura"' in html
    assert 'href="/pielsegura?example=1"' in html
    for letter in "ABCDE":
        assert "<th scope=\"row\">{}</th>".format(letter) in html
    assert "no reemplazan la valoración de un profesional" in " ".join(html.split())


def test_pielsegura_example_uses_bundled_images_without_storing_copies(app, client):
    response = client.get("/pielsegura?example=1")
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert html.count("data:image/jpeg;base64,") == 2
    assert html.count("badge--benign") == 2
    assert stored_files(app) == []
    assert len(app.config["DRA_PREDICTOR"].calls) == 2


def test_pielsegura_uploads_two_images_and_shows_both_results(app, client):
    files_payload = [
        (io.BytesIO(make_image("PNG")), "uno.png"),
        (io.BytesIO(make_image("JPEG")), "dos.jpg"),
    ]
    response = post_pielsegura(client, files_payload)
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "Vista previa de la imagen analizada 1" in html
    assert "Vista previa de la imagen analizada 2" in html
    assert "uno.png" not in html
    assert "dos.jpg" not in html
    assert len(stored_files(app)) == 2


def test_pielsegura_rejects_more_than_two_images_without_storing(app, client):
    files_payload = [
        (io.BytesIO(make_image("PNG")), "uno.png"),
        (io.BytesIO(make_image("PNG")), "dos.png"),
        (io.BytesIO(make_image("PNG")), "tres.png"),
    ]
    response = post_pielsegura(client, files_payload)
    html = response.get_data(as_text=True)
    assert response.status_code == 400
    assert "máximo 2 imágenes" in html
    assert stored_files(app) == []
    assert app.config["DRA_PREDICTOR"].calls == []


def test_pielsegura_requires_at_least_one_image(app, client):
    response = post_pielsegura(client, [])
    assert response.status_code == 400
    assert "Elija una o dos imágenes" in response.get_data(as_text=True)
    assert stored_files(app) == []


def test_dra_requires_file(app, client):
    token = csrf_token(client, "/dra")
    response = client.post("/dra", data={"csrf_token": token})
    assert response.status_code == 400
    assert "Elija una imagen del lunar" in response.get_data(as_text=True)
    assert stored_files(app) == []


@pytest.mark.parametrize(
    "payload, filename, expected",
    [
        (b"esto no es una imagen", "falsa.jpg", "no es una imagen válida"),
        (b"", "vacia.jpg", "archivo está vacío"),
    ],
)
def test_dra_rejects_invalid_content_even_with_image_extension(
    app, client, payload, filename, expected
):
    response = post_dra(client, payload, filename=filename)
    assert response.status_code == 400
    assert expected in response.get_data(as_text=True)
    assert stored_files(app) == []


def test_dra_rejects_unsupported_format(app, client):
    buffer = io.BytesIO()
    Image.new("RGB", (16, 16), (1, 2, 3)).save(buffer, format="GIF")
    response = post_dra(client, buffer.getvalue(), filename="animado.gif")
    assert response.status_code == 400
    assert "Formato no admitido" in response.get_data(as_text=True)
    assert stored_files(app) == []


def test_pixel_limit_is_enforced_before_prediction(app, client):
    app.config["DRA_MAX_IMAGE_PIXELS"] = 100
    response = post_dra(client, make_image("PNG", size=(20, 20)), filename="grande.png")
    assert response.status_code == 400
    assert "demasiados píxeles" in response.get_data(as_text=True)
    assert stored_files(app) == []
    assert app.config["DRA_PREDICTOR"].calls == []


class UnavailablePredictor:
    def predict(self, image):
        raise PredictorUnavailable("detalle interno del modelo que no debe verse")


def test_unavailable_predictor_returns_503_without_leaking_details(app, client):
    app.config["DRA_PREDICTOR"] = UnavailablePredictor()

    dra_response = post_dra(client, make_image("PNG"), filename="lunar.png")
    assert dra_response.status_code == 503
    dra_html = dra_response.get_data(as_text=True)
    assert "servicio de análisis no está disponible" in dra_html
    assert "detalle interno" not in dra_html

    example_response = client.get("/pielsegura?example=1")
    assert example_response.status_code == 503
    example_html = example_response.get_data(as_text=True)
    assert "servicio de análisis no está disponible" in example_html
    assert "detalle interno" not in example_html
    assert stored_files(app) == []


def test_storage_failure_returns_friendly_503(app, client, tmp_path):
    blocked = tmp_path / "no-es-carpeta"
    blocked.write_text("archivo", encoding="utf-8")
    app.config["DRA_UPLOAD_DIR"] = str(blocked)

    response = post_dra(client, make_image("PNG"), filename="lunar.png")
    html = response.get_data(as_text=True)
    assert response.status_code == 503
    assert "No pudimos guardar la imagen" in html
    assert "FileExistsError" not in html
    assert "Traceback" not in html


def test_dra_posts_require_csrf(app, client):
    for path, field in (("/dra", "file"), ("/pielsegura", "files")):
        response = client.post(
            path,
            data={field: (io.BytesIO(make_image("PNG")), "lunar.png")},
            content_type="multipart/form-data",
        )
        assert response.status_code == 400
        assert "formulario venció" in response.get_data(as_text=True)
    assert stored_files(app) == []


def test_missing_model_file_raises_unavailable(tmp_path):
    predictor = KerasPredictor(tmp_path / "no-existe.h5")
    with pytest.raises(PredictorUnavailable, match="No se encontró"):
        predictor.predict(Image.new("RGB", (8, 8)))


def test_stored_copies_are_not_served_by_static_or_legacy_routes(app, client):
    post_dra(client, make_image("PNG"), filename="lunar.png")
    saved = stored_files(app)[0]
    assert client.get("/static/" + saved.name).status_code == 404
    assert client.get("/static/uploads/" + saved.name).status_code == 404
    assert client.get("/dra_uploads/" + saved.name).status_code == 404
    assert client.get("/download/" + saved.name).status_code == 404
    assert client.get("/list_images").status_code == 404
    rules = {rule.rule for rule in app.url_map.iter_rules()}
    for legacy in (
        "/hospital",
        "/i",
        "/upload",
        "/upload_image",
        "/list_images",
        "/analyse_image/<uuid>",
        "/download/<uuid>/<filename>",
    ):
        assert legacy not in rules
