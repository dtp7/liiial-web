"""Rutas públicas de PielSegura y Dra.

Solo se exponen ``/pielsegura`` y ``/dra``. Las rutas de demostración antiguas
(listados, descargas, carga por URL) se retiraron por seguridad.
"""

from pathlib import Path

from flask import (
    current_app,
    render_template,
    request,
)

from . import dra_bp
from .predictor import KerasPredictor, PredictorUnavailable
from .service import ImageValidationError, StorageError, classify_image

ABCDE_INFO = {
    "A": "Asimetría: una mitad del lunar no coincide con la otra.",
    "B": "Borde: los bordes son irregulares o borrosos.",
    "C": "Color: tonos desiguales de marrón, negro u otros colores.",
    "D": "Diámetro: generalmente más de 6 mm (como el borrador de un lápiz).",
    "E": "Evolución: cambios en el tamaño, la forma, el color o los síntomas.",
}

EXAMPLE_FILES = (
    "images/dra/example-1.jpg",
    "images/dra/example-2.jpg",
)

UNAVAILABLE_MESSAGE = (
    "El servicio de análisis no está disponible en este momento. "
    "Inténtelo más tarde."
)


def _get_predictor():
    configured = current_app.config.get("DRA_PREDICTOR")
    if configured is not None:
        return configured
    predictor = current_app.extensions.get("dra_predictor")
    if predictor is None:
        predictor = KerasPredictor(current_app.config["DRA_MODEL_PATH"])
        current_app.extensions["dra_predictor"] = predictor
    return predictor


def _max_pixels():
    return int(
        current_app.config.get("DRA_MAX_IMAGE_PIXELS", 24_000_000)
    )


def _result_view(classification):
    return {
        "label": classification.label,
        "advice": classification.advice,
        "preview_data_url": classification.preview_data_url,
    }


def _classify_bytes(data, persist=True):
    storage_dir = current_app.config["DRA_UPLOAD_DIR"] if persist else None
    classification = classify_image(
        data,
        _get_predictor(),
        storage_dir=storage_dir,
        max_pixels=_max_pixels(),
    )
    return _result_view(classification)


def _storage_error_response(exc, template, **context):
    """Registra el fallo de disco y muestra un mensaje claro sin detalles."""
    current_app.logger.error("No se pudo guardar una imagen privada: %s", exc)
    return (
        render_template(
            template,
            error=str(exc),
            **context,
        ),
        503,
    )


def _example_images():
    static_root = Path(current_app.static_folder)
    results = []
    for relative_path in EXAMPLE_FILES:
        path = static_root / relative_path
        if not path.is_file():
            current_app.logger.warning("Ejemplo no encontrado: %s", path)
            continue
        results.append(_classify_bytes(path.read_bytes(), persist=False))
    return results


def _render_pielsegura(images=None, error=None, status=200):
    return (
        render_template(
            "dra/pielsegura.html",
            abcde_info=ABCDE_INFO,
            images=images or [],
            error=error,
        ),
        status,
    )


def _pielsegura_error(exc):
    """Mensaje de error de validación o de disponibilidad para PielSegura."""
    if isinstance(exc, PredictorUnavailable):
        current_app.logger.warning("Predictor no disponible en PielSegura: %s", exc)
        return UNAVAILABLE_MESSAGE, 503
    return str(exc), 400


@dra_bp.get("/pielsegura")
def pielsegura():
    if request.args.get("example") == "1":
        try:
            return _render_pielsegura(images=_example_images())
        except (ImageValidationError, PredictorUnavailable) as exc:
            message, status = _pielsegura_error(exc)
            return _render_pielsegura(error=message, status=status)
        except StorageError as exc:
            return _storage_error_response(
                exc, "dra/pielsegura.html", abcde_info=ABCDE_INFO, images=[]
            )
    return _render_pielsegura()


@dra_bp.post("/pielsegura")
def pielsegura_submit():
    files = [item for item in request.files.getlist("files") if item and item.filename]
    max_files = int(current_app.config.get("MAX_IMAGES_PER_REQUEST", 2))
    if not files:
        return _render_pielsegura(
            error="Elija una o dos imágenes para analizar.", status=400
        )
    if len(files) > max_files:
        return _render_pielsegura(
            error="Puede subir como máximo {} imágenes a la vez.".format(max_files),
            status=400,
        )

    images = []
    try:
        for item in files:
            images.append(_classify_bytes(item.read()))
    except (ImageValidationError, PredictorUnavailable) as exc:
        message, status = _pielsegura_error(exc)
        return _render_pielsegura(error=message, status=status)
    except StorageError as exc:
        return _storage_error_response(
            exc, "dra/pielsegura.html", abcde_info=ABCDE_INFO, images=[]
        )
    return _render_pielsegura(images=images)


@dra_bp.route("/dra", methods=["GET", "POST"])
def dra():
    if request.method == "GET":
        return render_template("dra/dra.html", result=None, error=None)

    file = request.files.get("file")
    if file is None or not file.filename:
        return (
            render_template(
                "dra/dra.html",
                result=None,
                error="Elija una imagen del lunar para analizar.",
            ),
            400,
        )

    try:
        result = _classify_bytes(file.read())
    except ImageValidationError as exc:
        return render_template("dra/dra.html", result=None, error=str(exc)), 400
    except PredictorUnavailable as exc:
        current_app.logger.warning("Predictor no disponible en Dra: %s", exc)
        return (
            render_template(
                "dra/dra.html", result=None, error=UNAVAILABLE_MESSAGE
            ),
            503,
        )
    except StorageError as exc:
        return _storage_error_response(
            exc, "dra/dra.html", result=None
        )
    return render_template("dra/dra.html", result=result, error=None)
