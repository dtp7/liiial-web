# PielSegura y Dra (blueprint `dra`)

## Rutas públicas

| Ruta | Método | Comportamiento |
| --- | --- | --- |
| `/pielsegura` | GET | Formulario con token CSRF, explicación ABCDE y enlace a `?example=1` |
| `/pielsegura?example=1` | GET | Analiza las dos imágenes de ejemplo incluidas en `static/images/dra/` (no se copian al almacenamiento privado) |
| `/pielsegura` | POST | Recibe campo `files` (1 o 2 imágenes), valida, clasifica y muestra resultados |
| `/dra` | GET | Formulario de una imagen con token CSRF |
| `/dra` | POST | Recibe campo `file` (1 imagen), valida, clasifica y muestra resultado |

Rutas eliminadas de la versión anterior: `/hospital`, `/i`, `/list_images`,
`/analyse_image/<uuid>`, `/upload_image`, `/download/<uuid>/<filename>`,
`/upload`, `/check_images`, `/check_examples` y cualquier análisis a partir de
`url=` con `requests.get`. Las pruebas confirman que devuelven 404.

## Flujo de una carga

1. El formulario incluye `csrf_token`; el `before_request` global rechaza POST
   sin token válido (400).
2. Flask limita la petición completa a `MAX_CONTENT_LENGTH` (5 MB por defecto;
   413 si se excede). PielSegura admite como máximo `MAX_IMAGES_PER_REQUEST`
   (2) archivos.
3. `service.classify_image(data, predictor, storage_dir, max_pixels)`:
   - rechaza archivos vacíos;
   - abre con Pillow, comprueba dimensiones contra `max_pixels` y llama a
     `verify()`; acepta solo formato JPEG, PNG o WEBP;
   - vuelve a abrir, `load()`, `exif_transpose` y copia;
   - convierte a RGB (las transparencias se aplanan sobre blanco);
   - llama a `predictor.predict(rgb)` y obtiene `"Benigno"` o `"¡REVISAR!"`;
   - guarda una copia JPEG saneada con nombre `uuid4().hex + ".jpg"` en
     `DRA_UPLOAD_DIR` (por defecto `instance/dra_uploads`);
   - genera una vista previa de hasta 640 px como data URL JPEG para la
     respuesta.
4. La plantilla muestra una tarjeta por imagen con etiqueta, explicación
   educativa y aviso médico.

`advice` se deriva de la etiqueta en `service.RESULT_ADVICE`; para etiquetas
desconocidas se usa `DEFAULT_ADVICE`.

## Predictor y modelo

`liiial/dra/predictor.py`:

- `KerasPredictor(model_path)` no importa NumPy/Keras hasta el primer
  `predict()`.
- Carga el modelo una sola vez con `threading.Lock` y `compile=False`.
- Redimensiona a 224×224 RGB, normaliza a `float32` en `[0, 1]`, ejecuta
  `model.predict` y devuelve `"Benigno"` si la clase ganadora es 0; en caso
  contrario `"¡REVISAR!"`.
- Si el archivo no existe, el motor no está instalado o el modelo no carga,
  lanza `PredictorUnavailable`; la ruta responde 503 con
  «El servicio de análisis no está disponible en este momento. Inténtelo más
  tarde.».

Configuración:

- `DRA_MODEL_PATH` (por defecto
  `models/keras_model_20260122_3c-100xc-Aug.h5`).
- `DRA_UPLOAD_DIR` (por defecto `instance/dra_uploads`).
- `DRA_MAX_IMAGE_PIXELS` (por defecto 24 000 000).
- `MAX_CONTENT_LENGTH` (5 MB) y `MAX_IMAGES_PER_REQUEST` (2) son compartidos.
- Para pruebas o integraciones se puede asignar cualquier objeto con
  `predict(image) -> str` a `app.config["DRA_PREDICTOR"]`.

El modelo `.h5` no se versiona (está en `.gitignore`); se recomienda publicarlo
como asset de un GitHub Release y verificar su SHA-256 al desplegarlo (ver
`docs/MODEL_MANAGEMENT.md` y `models/README.md`). `models/labels.txt` sí se
versiona como referencia. Las versiones exactas de TensorFlow/Keras se deben
capturar en PythonAnywhere antes de fijar `requirements-ai.txt`.

## Imágenes y privacidad

- La copia persistida está **fuera de `static/`**; no hay endpoint de listado,
  descarga o servido de `instance/dra_uploads`.
- El nombre original del cliente nunca se usa en disco ni se muestra.
- Se eliminan los metadatos EXIF al re-codificar como JPEG RGB; las pruebas
  verifican que un EXIF con descripción y modelo no aparece en el archivo
  guardado.
- La vista previa se envía como `data:image/jpeg;base64,...`; la CSP permite
  `img-src 'self' data:` solo para este caso.
- Las plantillas y la página de privacidad informan que las imágenes se guardan
  en almacenamiento privado, no se publican ni se comparten con terceros, y que
  las herramientas no sustituyen una valoración médica.

Riesgos residuales: las imágenes no se cifran en disco ni se analizan con
antivirus; no hay rate limiting propio; el borrado es manual. Ver
`docs/SECURITY.md`.

## Plantillas y estilos

- `templates/dra/pielsegura.html`: formulario, resultados, explicación del
  método ABCDE en `<details>` y aviso médico.
- `templates/dra/dra.html`: formulario de una imagen, resultado y explicación
  del funcionamiento.
- `static/css/dra.css`: estilos de herramientas, paneles, alertas, resultados,
  insignias y tabla ABCDE.
- Ambas plantillas extienden `templates/base.html` y usan el encabezado/pie
  principal de LIIIAL; no cargan `intro.css` ni contienen JS en línea.
- Las imágenes de ejemplo viven en `static/images/dra/example-1.jpg` y
  `example-2.jpg`.

## Pruebas

`tests/dra/test_dra.py` usa `StubPredictor` (sin Keras) y `tmp_path` para
`DRA_UPLOAD_DIR`:

- render de páginas, CSRF y aviso médico;
- carga benigna y de revisión, resultado, vista previa y copia privada;
- EXIF eliminado, nombre UUID, tamaño de imagen y almacenamiento fuera de
  `static/`;
- soporte PNG/JPEG/WEBP y transparencias;
- PielSegura con dos imágenes, ejemplo incluido y límite de dos archivos;
- rechazo de archivo vacío, texto disfrazado de imagen, GIF no admitido y
  límite de píxeles;
- predictor no disponible (503 sin detalles internos) y fallo de disco (503);
- ausencia de rutas heredadas y de acceso público a las copias.

## Migración desde la app anterior

Se conservaron la lógica de clasificación (clase 0 → Benigno, resto →
¡REVISAR!), el formulario de PielSegura y las imágenes de ejemplo. Se corrigieron:

- clave secreta hardcodeada y carga del modelo en tiempo de importación;
- rutas `/upload`, `/list_images`, `/download`, `/analyse_image` y SSRF;
- almacenamiento con nombre del cliente bajo `static/uploads`;
- enlaces absolutos `dtp.pythonanywhere.com`, rutas relativas `static/...` y
  correo `ciberseguridad@mail.org`;
- CSS/JS/eventos en línea, CDNs y textos mezclados tú/usted.
