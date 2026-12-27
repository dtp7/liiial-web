# Despliegue en PythonAnywhere

Guía para publicar `liiial_web` como una sola aplicación Flask en
PythonAnywhere. Sustituya `USUARIO` por su usuario real.

## 1. Preparar el código

El repositorio público del proyecto es
`https://github.com/dtp7/liiial-web` (licencia GPL-3.0-or-later). En una consola
de PythonAnywhere clone con HTTPS sin necesidad de credenciales y cree el
entorno virtual:

```bash
cd /home/USUARIO
git clone https://github.com/dtp7/liiial-web.git liiial_web
cd liiial_web
python3 --version
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**No suba** ni versione `.venv/`, `.env`, `instance/dra_uploads/` ni el modelo
`.h5` (todos están en `.gitignore`). Para actualizar el código más adelante:

```bash
cd /home/USUARIO/liiial_web
git pull --ff-only
```

Si prefiere no usar Git, suba la carpeta por `scp` o el cargador de archivos;
el mapeo de estáticos y el WSGI son los mismos.

Python 3.10 o superior es suficiente; el proyecto se probó localmente con
Python 3.14.2, Flask 3.1.3 y Pillow 13.0.0. Si PythonAnywhere ofrece una
versión distinta, ejecute la suite en ese entorno antes de publicar:

```bash
pip install -r requirements-dev.txt
pytest -q
```

### Modelo y motor de IA (opcional)

El sitio arranca y funciona sin TensorFlow/Keras. Dra y PielSegura responderán
503 con un mensaje claro hasta que el motor y el modelo estén disponibles.

1. El modelo `.h5` está ignorado por Git y se recomienda publicarlo como
   **asset de un GitHub Release** (no en la rama `main`). El procedimiento,
   estándares y perfiles responsables están en `docs/MODEL_MANAGEMENT.md`; el
   SHA-256 vigente está en `models/README.md`. Cuando exista el release:

   ```bash
   cd /home/USUARIO/liiial_web
   mkdir -p models
   curl -fL -o models/keras_model_20260122_3c-100xc-Aug.h5 \
     "https://github.com/dtp7/liiial-web/releases/download/<TAG>/keras_model_20260122_3c-100xc-Aug.h5"
   echo "df1ae753d7a89471f444fb9962857b8ad65fd361ffef09cda81051ef5e7d2bbf  models/keras_model_20260122_3c-100xc-Aug.h5" | sha256sum -c -
   ```

   Si todavía no hay release, puede subirlo una vez desde el panel de archivos
   de PythonAnywhere a `/home/USUARIO/liiial_web/models/` y comprobar el mismo
   SHA-256. `models/labels.txt` y `models/README.md` sí vienen versionados.
2. En el entorno virtual instale versiones compatibles de NumPy y
   TensorFlow/Keras para la versión de Python del servidor. **No hay versiones
   fijadas en el repositorio** porque deben validarse en PythonAnywhere; captura
   las que ya funcionaban en el proyecto DRA original:

   ```bash
   pip install numpy tensorflow-cpu   # o tensorflow, según disponibilidad
   pip freeze | grep -Ei 'numpy|tensorflow|keras'
   ```

   Copie las líneas obtenidas a `requirements-ai.txt` (o a su archivo de
   requisitos de producción) para que el despliegue sea reproducible.
3. Verifique que el archivo del modelo no sea legible públicamente: no está
   bajo `static/`, pero mantenga permisos de lectura solo para su usuario.

La app comprueba `DRA_MODEL_PATH` al primer uso, no al arrancar.

## 2. Archivo WSGI de PythonAnywhere

En la pestaña **Web**, edite el archivo WSGI (normalmente
`/var/www/USUARIO_pythonanywhere_com_wsgi.py`). Deje el `sys.path` del proyecto,
las variables de entorno y la importación de `application`:

```python
import os
import sys

path = "/home/USUARIO/liiial_web"
if path not in sys.path:
    sys.path.insert(0, path)

os.environ["LIIIAL_ENV"] = "production"
os.environ["SECRET_KEY"] = "REEMPLACE-POR-UNA-CLAVE-LARGA-Y-ALEATORIA"
os.environ["SESSION_COOKIE_SECURE"] = "1"
os.environ["TRUSTED_HOSTS"] = "USUARIO.pythonanywhere.com"
os.environ["DRA_MODEL_PATH"] = path + "/models/keras_model_20260122_3c-100xc-Aug.h5"
os.environ["DRA_UPLOAD_DIR"] = path + "/instance/dra_uploads"

from wsgi import application  # noqa: E402
```

Notas:

- Genere la clave localmente con
  `python -c "import secrets; print(secrets.token_urlsafe(64))"` y péguela solo
  en el archivo WSGI de PythonAnywhere. Ese archivo está fuera del repositorio.
- Si define `SECRET_KEY` pero deja `LIIIAL_ENV=production` y la clave vacía, la
  importación falla con `RuntimeError`; es intencional.
- `TRUSTED_HOSTS` acepta varios hosts separados por coma:
  `"USUARIO.pythonanywhere.com,www.midominio.org"`.
- `wsgi.py` del repositorio fija por defecto `LIIIAL_ENV=production` y
  `SESSION_COOKIE_SECURE=1`; su archivo WSGI debe definir `SECRET_KEY` antes de
  importarlo.
- No es necesario cargar `python-dotenv`: las variables viven en el WSGI.

## 3. Configurar la pestaña Web

- **Source code**: `/home/USUARIO/liiial_web`
- **Working directory**: `/home/USUARIO/liiial_web` (recomendado; la app usa
  rutas absolutas derivadas de `__file__`, pero el directorio de trabajo
  correcto evita sorpresas)
- **Virtualenv**: `/home/USUARIO/liiial_web/.venv`
- **Static files** (un solo mapeo, como pide el proyecto):
  - URL: `/static/`
  - Directory: `/home/USUARIO/liiial_web/static`
- No agregue mapeos para `instance/`, `models/`, `content/` ni `liiial/`.
- Habilite **Force HTTPS** en la configuración de PythonAnywhere.
- Reload de la aplicación.

## 4. Verificación posterior al despliegue

Desde su navegador o consola:

```bash
curl -i https://USUARIO.pythonanywhere.com/healthz
curl -I https://USUARIO.pythonanywhere.com/
curl -I https://USUARIO.pythonanywhere.com/pielsegura
curl -I https://USUARIO.pythonanywhere.com/dra
curl -I https://USUARIO.pythonanywhere.com/intro/
```

Compruebe:

- `/healthz` responde `{"service":"liiial-web","status":"ok"}`.
- `/` muestra el sitio de investigación de LIIIAL, PielSegura, Dra, los
  proyectos en pruebas Emoción y EnergIAR, y el enlace a Intro.
- Las cabeceras incluyen `Content-Security-Policy` estricta,
  `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY` y HSTS.
- `/intro/` conserva las tres tarjetas de módulos y la guía.
- `/pielsegura?example=1` y `/dra` responden 200 con el modelo instalado; sin
  motor/modelo responden 503 con un mensaje en español (no una traza).
- Los logs de error de PythonAnywhere no muestran excepciones de importación.

Cree el directorio de subidas si no existe (la app lo hace al primer guardado,
pero así verifica permisos):

```bash
mkdir -p /home/USUARIO/liiial_web/instance/dra_uploads
chmod 700 /home/USUARIO/liiial_web/instance/dra_uploads
```

Debe ser escribible por el usuario de la app y no estar bajo `/static/`.

## 5. Actualizar contenido de Intro

1. Edite los JSON en `content/intro/` (UTF-8 sin BOM).
2. Ejecute `pytest tests/intro/test_content.py -q` en local o en el servidor.
3. Suba los cambios y pulse **Reload**. El contenido se carga al importar la
   aplicación; no requiere cambios de Python.

## 6. Problemas frecuentes

| Síntoma | Causa probable | Solución |
| --- | --- | --- |
| Error 500 al arrancar y log `SECRET_KEY no está configurada` | Falta la variable en WSGI | Defina `SECRET_KEY` antes de importar `wsgi` |
| La app carga en el navegador pero el WSGI da 400 | Dominio no incluido en `TRUSTED_HOSTS` | Agregue el host exacto de PythonAnywhere |
| Las páginas se ven sin estilos | Falta el mapeo `/static/` | Apunte `/static/` a `/home/USUARIO/liiial_web/static` |
| PielSegura/Dra responden 503 | Falta el modelo o TensorFlow/Keras no está instalado | Instale motor compatible, fije versiones y verifique `DRA_MODEL_PATH` |
| Error al guardar imágenes | `instance/dra_uploads` sin permisos de escritura | `mkdir -p` y `chmod 700` para su usuario |
| Una subida grande devuelve 413 | `MAX_CONTENT_LENGTH` (5 MB por defecto) | Comprima la foto o suba el límite en el WSGI, con cuidado |
| El navegador bloquea un estilo o script | Se agregó código en línea o un CDN | Muévalo a `static/` y enlácelo; la CSP bloquea `unsafe-inline` |
| `ContentError` al importar | JSON inválido en `content/intro/` | Corrija el archivo indicado y ejecute las pruebas de contenido |

## 7. Respaldo y actualización

- Mantenga un respaldo de `content/intro/`, `instance/dra_uploads/` (si necesita
  conservar imágenes) y del archivo WSGI (contiene la clave).
- Para actualizar código: suba cambios, instale requisitos nuevos si los hay,
  ejecute `pytest -q` y pulse Reload.
- No copie `.venv/` entre máquinas; recréelo en PythonAnywhere.
