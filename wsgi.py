"""Punto de entrada WSGI para PythonAnywhere.

En el archivo WSGI de PythonAnywhere (fuera de este repositorio) agregue la
carpeta del proyecto a ``sys.path``, defina las variables de entorno y luego::

    from wsgi import application

Variables mínimas en producción: ``SECRET_KEY``, ``TRUSTED_HOSTS`` y
``SESSION_COOKIE_SECURE=1``. Ver ``docs/DEPLOY_PYTHONANYWHERE.md``.
"""

import os

os.environ.setdefault("LIIIAL_ENV", "production")
os.environ.setdefault("SESSION_COOKIE_SECURE", "1")

from liiial import create_app  # noqa: E402

application = create_app()
