"""Predicción con el modelo de imágenes, cargado solo cuando se usa.

El motor de IA (NumPy + Keras/TensorFlow) es una dependencia pesada y opcional:
se importa dentro del método que carga el modelo. Si no está instalado o el
archivo no existe, se lanza ``PredictorUnavailable`` y la ruta responde con un
mensaje claro en lugar de romper la aplicación.

Para pruebas se inyecta cualquier objeto con ``predict(image) -> str`` en
``app.config["DRA_PREDICTOR"]``.
"""

from __future__ import annotations

import threading
from pathlib import Path

from PIL import Image

LABEL_BENIGN = "Benigno"
LABEL_REVIEW = "¡REVISAR!"


class PredictorUnavailable(RuntimeError):
    """El modelo o su motor de IA no están disponibles."""


class KerasPredictor:
    """Carga perezosa y segura del modelo Keras configurado en DRA_MODEL_PATH."""

    def __init__(self, model_path):
        self.model_path = Path(model_path)
        self._model = None
        self._numpy = None
        self._lock = threading.Lock()

    def _load(self):
        if not self.model_path.is_file():
            raise PredictorUnavailable("No se encontró el archivo del modelo de IA.")
        try:
            import numpy
            from keras.models import load_model
        except ImportError as exc:
            raise PredictorUnavailable(
                "El motor de IA no está instalado en este servidor."
            ) from exc
        try:
            model = load_model(str(self.model_path), compile=False)
        except Exception as exc:  # Keras puede fallar por versión o archivo
            raise PredictorUnavailable("No se pudo cargar el modelo de IA.") from exc
        return model, numpy

    def predict(self, image: Image.Image) -> str:
        if self._model is None:
            with self._lock:
                if self._model is None:
                    self._model = self._load()
        model, numpy = self._model
        rgb = image.convert("RGB").resize((224, 224))
        array = numpy.asarray(rgb, dtype="float32") / 255.0
        array = numpy.expand_dims(array, axis=0)
        prediction = model.predict(array)
        class_index = int(numpy.argmax(prediction, axis=1)[0])
        return LABEL_BENIGN if class_index == 0 else LABEL_REVIEW
