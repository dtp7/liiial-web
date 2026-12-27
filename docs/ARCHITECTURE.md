# Arquitectura

## Visión general

`liiial_web` es una sola aplicación Flask creada con la fábrica
`liiial.create_app()` y registrada en tres blueprints:

| Blueprint | Prefijo | Responsabilidad |
| --- | --- | --- |
| `web` | `/` | Portada, privacidad, `/healthz`, `/robots.txt`, `/sitemap.xml` |
| `dra` | `/` | PielSegura (`/pielsegura`) y Dra (`/dra`) |
| `intro` | `/intro` | Ruta educativa, guía imprimible y avance en sesión |

Todo comparte:

- Un único `static_folder` (`liiial_web/static`) servido en `/static/`, lo que
  simplifica el mapeo estático en PythonAnywhere.
- Un único `template_folder` (`liiial_web/templates`).
- Una capa común de seguridad (`liiial/security.py`), errores
  (`liiial/errors.py`), configuración (`liiial/config.py`) y marca
  (`liiial/brand.py`).
- Una carpeta de instancia privada (`liiial_web/instance`), fuera de `static/`.

## Estructura de archivos

```text
liiial_web/
├── app.py                      # create_app() para desarrollo local
├── wsgi.py                     # application para WSGI / PythonAnywhere
├── liiial/
│   ├── __init__.py             # fábrica, registro de blueprints, contexto de marca
│   ├── config.py               # Config y lectura de variables de entorno
│   ├── security.py             # CSRF y cabeceras de seguridad/CSP
│   ├── errors.py               # manejadores 400/403/404/405/413/500/503
│   ├── brand.py                # marca, redes de LIIIAL y carga de social.json
│   ├── web/
│   │   ├── __init__.py         # web_bp
│   │   └── routes.py           # portada, privacidad, healthz, robots, sitemap
│   ├── dra/
│   │   ├── __init__.py         # dra_bp
│   │   ├── routes.py           # /pielsegura GET/POST y /dra GET/POST
│   │   ├── service.py          # validación Pillow, vista previa y guardado privado
│   │   └── predictor.py        # KerasPredictor perezoso y PredictorUnavailable
│   └── intro/
│       ├── __init__.py         # intro_bp con url_prefix="/intro"
│       ├── routes.py           # mismas rutas /intro/... del proyecto original
│       ├── progress.py         # avance en cookie de sesión (intro_progress v1)
│       └── content.py          # carga, resolución de @social y validación JSON
├── content/intro/
│   ├── social.json             # redes de Silensial (fuente única)
│   ├── guide.json              # guía y hojas prevención/respuesta
│   └── modules/
│       ├── 01-contrasenas.json
│       ├── 02-actualizaciones.json
│       └── 03-mensajes-falsos.json
├── templates/
│   ├── base.html               # shell principal: LIIIAL, azul #0000A3, Montserrat
│   ├── web/                    # home.html, privacy.html, error.html
│   ├── dra/                    # pielsegura.html, dra.html
│   └── intro/                  # base propia de Intro, macros, páginas, guía
├── static/
│   ├── css/base.css            # tokens y shell principal
│   ├── css/web.css             # portada y páginas generales
│   ├── css/dra.css             # estilos de PielSegura y Dra
│   ├── css/intro.css           # estilos propios de Intro (solo /intro/)
│   ├── js/intro.js             # mejoras progresivas de Intro
│   ├── brand/                  # logos LIIIAL y Silensial, favicon-96
│   ├── fonts/montserrat/       # woff2 + licencia OFL
│   └── images/                 # ejemplos DRA y logos de aliados
├── models/                     # labels.txt, README y SHA-256; modelo .h5 ignorado por Git
├── instance/                   # .gitkeep; dra_uploads/ ignorado por Git
├── tests/
│   ├── conftest.py             # app, client, StubPredictor y csrf_token
│   ├── web/test_web.py
│   ├── dra/test_dra.py
│   └── intro/test_intro.py, test_content.py
├── scripts/export_intro_content.py
└── docs/
```

## Fábrica de la aplicación

`liiial/__init__.py::create_app(test_config=None)`:

1. Crea `Flask` con `static_folder`, `template_folder` e `instance_path`
   absolutos derivados de `BASE_DIR` (independiente del directorio de trabajo).
2. Carga `Config` y aplica `test_config` si existe.
3. Resuelve `SECRET_KEY`: en `ENV_NAME=production` falla con `RuntimeError` si
   no está definida; en desarrollo usa una clave local y registra una
   advertencia. Nunca hay clave escrita en el código para producción.
4. Registra los blueprints `web`, `dra` e `intro`.
5. Inicializa `security.init_app(app)` y `errors.register_error_handlers(app)`.
6. Inyecta en Jinja `social_links` (Silensial), `liiial_social_links`,
   `contact_email`, `brand_name`, `lab_name` y `max_upload_mb`.

El contexto de marca se usa tanto en `base.html` como en las plantillas de
Intro y DRA.

## Flujo de una petición

1. `before_request` de `security.py`: en `POST`, `PUT`, `PATCH` y `DELETE`
   exige `csrf_token` de formulario igual al token de la sesión
   (`hmac.compare_digest`). Si no coincide, `abort(400)` con el mensaje propio
   `CSRF_ERROR_MESSAGE`.
2. Enrutamiento al blueprint correspondiente.
3. `after_request` añade CSP, `X-Content-Type-Options`, `X-Frame-Options`,
   `Referrer-Policy`, `Permissions-Policy`, `Cross-Origin-Resource-Policy`,
   `Cross-Origin-Opener-Policy` y HSTS cuando `SESSION_COOKIE_SECURE` está
   activo. Las respuestas HTML llevan `Cache-Control: no-store`.
4. Cualquier error HTTP o excepción pasa por `errors.py`, que renderiza
   `templates/web/error.html` (que extiende `base.html`) con texto en español
   formal y sin detalles internos. Si la plantilla no se puede renderizar (por
   ejemplo, un `Host` no confiable rechazado antes del enrutamiento), se usa un
   HTML mínimo de respaldo con las mismas clases y CSS local.

## Configuración

`Config` lee variables de entorno al importar el módulo. En PythonAnywhere se
definen antes de importar `wsgi.application`.

| Variable | Valor por defecto | Uso |
| --- | --- | --- |
| `LIIIAL_ENV` | `development` | `production` exige `SECRET_KEY` y activa cookie segura por defecto |
| `SECRET_KEY` | vacío | Firma de sesiones y tokens CSRF; obligatoria en producción |
| `SESSION_COOKIE_SECURE` | `1` en producción, `0` en desarrollo | Cookie `Secure` + HSTS |
| `TRUSTED_HOSTS` | vacío (sin restricción) | Lista separada por comas para el validador de `Host` de Flask |
| `MAX_CONTENT_LENGTH` | `5242880` (5 MB) | Tamaño máximo de la petición; excederlo da 413 |
| `MAX_IMAGES_PER_REQUEST` | `2` | Máximo de imágenes en PielSegura |
| `DRA_MODEL_PATH` | `models/keras_model_20260122_3c-100xc-Aug.h5` | Modelo Keras de Dra |
| `DRA_MAX_IMAGE_PIXELS` | `24000000` | Límite de píxeles por imagen |
| `DRA_UPLOAD_DIR` | `instance/dra_uploads` | Almacenamiento privado de copias saneadas |
| `INTRO_CONTENT_DIR` | `content/intro` | Carpeta de JSON de Intro (se lee al importar) |
| `STATIC_CACHE_SECONDS` | `0` | `SEND_FILE_MAX_AGE_DEFAULT` para estáticos |

`TRUSTED_HOSTS` vacío significa que Flask no restringe hosts; en producción
conviene definir el dominio de PythonAnywhere, por ejemplo
`usuario.pythonanywhere.com`.

## Capa de marca

- `liiial/brand.py` carga `content/intro/social.json` al importar y expone
  `SOCIAL_LINKS` (Silensial), `LIIIAL_SOCIAL_LINKS`, `CONTACT_EMAIL`,
  `BRAND_NAME` y `LAB_NAME`.
- **LIIIAL es la marca principal del sitio de investigación**: la portada,
  privacidad, errores y demostraciones usan `templates/base.html` +
  `static/css/base.css` + `web.css`/`dra.css` y el logo
  `static/brand/liiial-logo.png` (recorte del logo original de LIIIAL). No
  cargan `intro.css` ni `intro.js` y no contienen triángulos ni formas tricolor
  de Intro.
- **Silensial** firma la ruta Intro: `templates/intro/base.html` conserva su
  logo `static/brand/silensial-logo.png` y su CSS aislado (`intro.css`), pero
  enlaza al inicio principal (`web.home`) y comparte el mismo `static/`. Sus
  redes siguen en el pie principal como canales de la marca educativa.
- La portada (`templates/web/home.html`) muestra los proyectos en pruebas
  **Emoción** y **EnergIAR** con su estado y enlaces `mailto:` para
  colaboración o financiación (asunto codificado con `|urlencode`).
- En la portada, `base.html` activa `target="_blank" rel="noopener noreferrer"`
  y un aviso `sr-only` en los enlaces que llevan a otra página (petición del
  proyecto; fundamento en `docs/BRAND_AND_TONE.md`). `mailto:` y el enlace a la
  página actual se excluyen; en el resto de páginas la navegación interna sigue
  en la misma pestaña.

## Flujo de Intro

1. Al importar `liiial/intro/content.py` se ejecuta `load_content()` una vez:
   lee `modules/*.json`, `guide.json` y resuelve el marcador `"@social"` con
   `brand.SOCIAL_LINKS`; valida el esquema y construye `MODULES`, `GUIDE`,
   `GUIDE_PARTS` y los índices de búsqueda.
2. Un error de contenido lanza `ContentError` y detiene el arranque con un
   mensaje que indica archivo y problema.
3. Las rutas de `intro/routes.py` conservan las URLs y el comportamiento
   originales: lecciones abiertas, evaluación con retroalimentación, estado
   aprobado acumulativo y guía dividida en prevención/respuesta.
4. `intro/progress.py` guarda `intro_progress` versión 1 en la cookie de sesión
   firmada; no hay base de datos ni cuentas. `reiniciar` limpia la clave.
5. Las plantillas de Intro siguen usando los nombres de campo originales, por
   lo que los diccionarios JSON funcionan igual que los antiguos diccionarios de
   `lessons.py`.

El script `scripts/export_intro_content.py` fue la herramienta de migración
única desde `Silensial_educacion/intro/lessons.py`; no se usa en tiempo de
ejecución.

## Flujo de PielSegura y Dra

1. `GET /pielsegura` y `GET /dra` muestran formularios con token CSRF.
2. `POST` valida primero CSRF y el límite global de tamaño (`MAX_CONTENT_LENGTH`).
3. `service.py`:
   - lee el archivo en memoria y comprueba que no esté vacío;
   - abre con Pillow, verifica formato y píxeles (`DRA_MAX_IMAGE_PIXELS`),
     vuelve a abrir, carga y corrige orientación con `exif_transpose`;
   - convierte a RGB sólido (fondo blanco para transparencias);
   - llama al predictor (`predict(image) -> str`);
   - guarda una copia JPEG saneada con nombre `uuid4().hex + ".jpg"` en
     `DRA_UPLOAD_DIR` (por defecto `instance/dra_uploads`), sin EXIF y fuera de
     `static/`; las dos imágenes de ejemplo del sitio no se copian;
   - genera una vista previa JPEG de hasta 640 px como `data:image/jpeg;base64,...`
     para mostrarla en la misma respuesta.
4. `predictor.py` importa NumPy/Keras dentro de `_load()` y carga el modelo una
   sola vez con `threading.Lock`. Si el archivo o el motor no existen lanza
   `PredictorUnavailable` y la ruta responde 503 con un mensaje claro. Para
   pruebas se inyecta un objeto con `predict(image)` en
   `app.config["DRA_PREDICTOR"]`.
5. No existen rutas para listar, descargar ni analizar imágenes por URL. La
   única forma de ver una vista previa es la respuesta de la propia carga.

## Pruebas y aislamiento

- `tests/conftest.py` crea la app con clave de prueba, `DRA_UPLOAD_DIR` en
  `tmp_path` y un `StubPredictor` determinista.
- No se necesita TensorFlow/Keras, red ni base de datos para ejecutar la suite.
- `tests/intro/test_intro.py` conserva los 28 checks migrados de Intro; el
  único cambio funcional es que `/` ahora es la portada principal y enlaza a
  `/intro/`.
- `tests/intro/test_content.py` copia `content/intro/` a un directorio temporal
  y rompe cada archivo para comprobar que la validación falla con mensajes
  claros.

## Decisiones de diseño

- **Una sola app, tres blueprints** en lugar de tres servidores: un solo
  dominio, sesión, CSP y despliegue; los límites entre áreas son directorios y
  prefijos claros.
- **Contenido JSON para Intro**: permite editar sin programar y compartir sin
  exponer código Python.
- **Almacenamiento privado con vista previa en memoria**: conserva el
  comportamiento de guardar las fotos, pero sin ningún endpoint público de
  listado/descarga y sin usar nombres de archivo del cliente.
- **Predictor perezoso**: el sitio y las pruebas arrancan aunque TensorFlow no
  esté instalado; el fallo se comunica con 503 amigable.
- **Base principal e Intro separadas**: evita que los acentos tricolor y
  triángulos de Intro contaminen la identidad principal.
