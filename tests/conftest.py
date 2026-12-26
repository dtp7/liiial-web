"""Fixtures compartidas para todas las pruebas de ``liiial_web``."""

import pytest

from liiial import create_app


class StubPredictor:
    """Predictor falso y determinista para no cargar Keras en las pruebas."""

    def __init__(self, label="Benigno"):
        self.label = label
        self.calls = []

    def predict(self, image):
        self.calls.append(image)
        return self.label


def csrf_token(client, path):
    """Lee el token CSRF del primer formulario que aparece en ``path``."""
    import re

    html = client.get(path).get_data(as_text=True)
    match = re.search(r'name="csrf_token" value="([^"]+)"', html)
    assert match, "No se encontró un formulario con CSRF en {}".format(path)
    return match.group(1)


@pytest.fixture()
def app(tmp_path):
    application = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test-secret-key-for-liiial-web-tests-only",
            "DRA_PREDICTOR": StubPredictor(),
            "DRA_UPLOAD_DIR": str(tmp_path / "dra_uploads"),
            "MAX_CONTENT_LENGTH": 2 * 1024 * 1024,
        }
    )
    yield application


@pytest.fixture()
def client(app):
    return app.test_client()
