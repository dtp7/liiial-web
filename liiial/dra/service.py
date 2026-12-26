"""Validación de imágenes, clasificación y almacenamiento privado.

Las imágenes enviadas por las personas se validan con Pillow, se corrigen de
orientación, se convierten a RGB y se guardan en almacenamiento privado con un
nombre UUID. Así se eliminan metadatos EXIF y cualquier rastro del nombre
original; nunca se escribe en ``static/`` ni se expone un listado o descarga.

La vista previa que se muestra en la respuesta se construye en memoria como
``data:`` URL, de modo que la foto almacenada no necesita una ruta pública.
"""

from __future__ import annotations

import base64
import io
import os
import uuid
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
DEFAULT_MAX_PIXELS = 24_000_000
PREVIEW_MAX_SIZE = (640, 640)

RESULT_ADVICE = {
    "Benigno": (
        "Esta lesión parece benigna. Continúe monitoreando y consulte a su "
        "médico si ocurren cambios."
    ),
    "¡REVISAR!": (
        "Esta lesión requiere una revisión adicional por parte de un "
        "profesional médico; consulte a una dermatóloga."
    ),
}
DEFAULT_ADVICE = "Consulte a un profesional de la salud para una valoración."


class ImageValidationError(ValueError):
    """El archivo recibido no es una imagen aceptable."""


class StorageError(RuntimeError):
    """No se pudo guardar la copia saneada en el almacenamiento privado."""

    def __init__(self):
        super().__init__(
            "No pudimos guardar la imagen en el almacenamiento privado. "
            "Inténtelo más tarde."
        )


@dataclass(frozen=True)
class Classification:
    label: str
    advice: str
    preview_data_url: str
    stored_name: str | None


def _load_valid_image(data: bytes, max_pixels: int) -> Image.Image:
    if not data:
        raise ImageValidationError("El archivo está vacío. Elija una imagen válida.")

    try:
        with Image.open(io.BytesIO(data)) as probe:
            image_format = probe.format
            width, height = probe.size
            if width * height > max_pixels:
                raise ImageValidationError(
                    "La imagen tiene demasiados píxeles. Use una foto más pequeña."
                )
            probe.verify()
    except ImageValidationError:
        raise
    except (
        UnidentifiedImageError,
        Image.DecompressionBombError,
        OSError,
        ValueError,
    ) as exc:
        raise ImageValidationError(
            "El archivo no es una imagen válida. Suba una foto en JPG, PNG o WEBP."
        ) from exc

    if image_format not in ALLOWED_FORMATS:
        raise ImageValidationError(
            "Formato no admitido. Suba una foto en JPG, PNG o WEBP."
        )

    try:
        with Image.open(io.BytesIO(data)) as image:
            image.load()
            return ImageOps.exif_transpose(image).copy()
    except (Image.DecompressionBombError, OSError, ValueError) as exc:
        raise ImageValidationError(
            "No pudimos leer la imagen. Pruebe con otra foto en JPG, PNG o WEBP."
        ) from exc


def _to_rgb(image: Image.Image) -> Image.Image:
    """Convierte a RGB sólido; los fondos transparentes quedan en blanco."""
    if image.mode in ("RGBA", "LA") or (
        image.mode == "P" and "transparency" in image.info
    ):
        rgba = image.convert("RGBA")
        background = Image.new("RGB", rgba.size, (255, 255, 255))
        background.paste(rgba, mask=rgba.getchannel("A"))
        return background
    return image.convert("RGB")


def _preview_data_url(rgb: Image.Image) -> str:
    preview = rgb.copy()
    preview.thumbnail(PREVIEW_MAX_SIZE)
    buffer = io.BytesIO()
    preview.save(buffer, format="JPEG", quality=85, optimize=True)
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return "data:image/jpeg;base64," + encoded


def _save_private(rgb: Image.Image, storage_dir) -> str:
    """Guarda una copia RGB sin EXIF con nombre UUID dentro de storage_dir."""
    directory = Path(storage_dir)
    stored_name = "{}.jpg".format(uuid.uuid4().hex)
    target = directory / stored_name
    temporary = directory / ".{}.tmp".format(uuid.uuid4().hex)
    try:
        directory.mkdir(parents=True, exist_ok=True)
        buffer = io.BytesIO()
        rgb.save(buffer, format="JPEG", quality=90, optimize=True)
        with temporary.open("xb") as handle:
            handle.write(buffer.getvalue())
        os.replace(temporary, target)
        try:
            os.chmod(target, 0o600)
        except OSError:
            pass
    except OSError as exc:
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass
        raise StorageError() from exc
    return stored_name


def classify_image(
    data: bytes,
    predictor,
    storage_dir=None,
    max_pixels: int = DEFAULT_MAX_PIXELS,
):
    """Valida la imagen, pide la clase al predictor y guarda la copia privada.

    ``storage_dir`` es obligatorio para fotos enviadas por personas. Se omite
    solo con las imágenes de ejemplo incluidas en el propio sitio, que no se
    copian al almacenamiento privado.
    """
    image = _load_valid_image(data, max_pixels)
    rgb = _to_rgb(image)
    label = predictor.predict(rgb)
    stored_name = (
        _save_private(rgb, storage_dir) if storage_dir is not None else None
    )
    return Classification(
        label=label,
        advice=RESULT_ADVICE.get(label, DEFAULT_ADVICE),
        preview_data_url=_preview_data_url(rgb),
        stored_name=stored_name,
    )
