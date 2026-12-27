# liiial_web — sitio de investigación de LIIIAL y ruta Intro de Silensial

Aplicación Flask única que reúne la portada y el sitio de investigación del
Laboratorio de Inteligencia Artificial (LIIIAL), las demostraciones
**PielSegura** y **Dra**, y la ruta educativa **Intro** de Silensial. Los
proyectos originales (`app_dra_dtp_20260426_WORK` y `Silensial_educacion`)
quedan intactos como respaldo.

## Estado

- Fases 0 a 3 implementadas: base y seguridad compartida, integración de Intro
  con contenido JSON editable y refactorización de PielSegura/Dra.
- Pruebas locales: **97 passed** (`pytest -q`) con Python 3.14.2, Flask 3.1.3
  y Pillow 13.0.0.
- Sin secretos en el repositorio, sin CDN externos y con CSP estricta.
- Código publicado bajo **GPL-3.0-or-later** (ver `LICENSE`) en
  https://github.com/dtp7/liiial-web.
- Pendiente de validar en PythonAnywhere: versiones exactas de TensorFlow/Keras
  y publicación del modelo `.h5` como artefacto de release (ver
  `docs/MODEL_MANAGEMENT.md`).

## Inicio rápido (Windows / PowerShell)

Requisitos: Python 3.10 o superior.

```powershell
cd liiial_web
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe app.py
```

Abra `http://127.0.0.1:5000/`. Para el servidor de desarrollo también puede
usar `flask --app app run`.

El motor de IA de Dra (NumPy + TensorFlow/Keras) es opcional y se importa solo
al predecir. Sin él, PielSegura y Dra muestran un mensaje claro de servicio no
disponible (HTTP 503) y el resto del sitio funciona normalmente. En pruebas se
inyecta un predictor falso mediante `DRA_PREDICTOR` (ver `tests/conftest.py`).

## Rutas públicas

| Ruta | Método | Descripción |
| --- | --- | --- |
| `/` | GET | Portada del laboratorio LIIIAL (demostraciones y proyectos en pruebas) |
| `/privacidad` | GET | Privacidad y uso responsable |
| `/pielsegura` | GET, POST | Demostración PielSegura (1 o 2 imágenes) |
| `/dra` | GET, POST | Demostración Dra (1 imagen) |
| `/intro/` | GET | Inicio de la ruta Intro |
| `/intro/modulo/<module_slug>/` | GET | Detalle de módulo |
| `/intro/modulo/<module_slug>/leccion/<lesson_slug>` | GET | Lección |
| `/intro/modulo/<module_slug>/leccion/<lesson_slug>/completar` | POST | Marcar lección vista u omitida |
| `/intro/modulo/<module_slug>/evaluacion` | GET, POST | Evaluación del módulo |
| `/intro/modulo/<module_slug>/resultado` | GET | Retroalimentación |
| `/intro/guia` y `/intro/guia/<part_slug>` | GET | Guía rápida imprimible y hojas |
| `/intro/reiniciar` | POST | Borrar avance local de Intro |
| `/healthz` | GET | Comprobación de salud (JSON) |
| `/robots.txt`, `/sitemap.xml` | GET | SEO básico |
| `/static/<path>` | GET | Único mapeo de estáticos (CSS, JS, fuentes, imágenes) |

Rutas retiradas por seguridad: `/hospital`, `/i`, `/list_images`,
`/analyse_image/<uuid>`, `/upload_image`, `/download/<uuid>/<filename>`,
`/upload`, `/check_images` y `/check_examples`. Tampoco se descargan imágenes
por URL remota (`url=`).

## Marca y tono

- **LIIIAL** es la marca principal del sitio de investigación: el encabezado y
  el pie de la portada usan el logo LIIIAL (`static/brand/liiial-logo.png`).
- **Silensial** firma la ruta educativa Intro (`Silensial Intro`) y sus redes
  sociales siguen visibles en el pie principal.
- Color primario `#0000A3`, tipografía Montserrat autoalojada y español formal
  con tratamiento de **usted**.
- La portada, privacidad y demostraciones usan solo la identidad azul/neutra.
  Los acentos tricolor y los triángulos de Intro viven únicamente dentro de
  `/intro/`.
- La portada muestra de nuevo **Emoción** y **EnergIAR** como proyectos en
  pruebas, con enlaces `mailto:` para quien quiera colaborar o financiar su
  desarrollo.
- En la portada, los enlaces que llevan a otra página abren en una pestaña
  nueva con `target="_blank" rel="noopener noreferrer"` y un aviso para
  lectores de pantalla (HTML Living Standard, OWASP y WCAG 3.2.5). Los enlaces
  `mailto:` y el enlace a la página actual se excluyen porque no abren una
  ventana.

Detalles en `docs/BRAND_AND_TONE.md`.

## Contenido editable de Intro

Todo el texto didáctico de Intro vive como JSON UTF-8 en `content/intro/`:

- `modules/NN-slug.json`: un módulo por archivo (lecciones y evaluación).
- `guide.json`: guía rápida y sus dos hojas imprimibles.
- `social.json`: redes oficiales de Silensial, compartidas con la portada.

La aplicación valida los archivos al iniciar y las pruebas cubren el esquema.
Para cambiar contenido no hace falta tocar Python. Ver `docs/intro/README.md`.

## Seguridad

Resumen: CSP estricta idéntica a la de Intro (sin CSS/JS en línea ni CDNs),
CSRF en todos los formularios que cambian estado, cabeceras de seguridad,
páginas de error unificadas sin filtrar excepciones, `SECRET_KEY` y
`TRUSTED_HOSTS` por entorno, y validación de imágenes con Pillow, eliminación
de EXIF, nombres UUID y almacenamiento privado fuera de `static/`.

Detalles y riesgos residuales en `docs/SECURITY.md`.

## Documentación

- `docs/ARCHITECTURE.md` — estructura, blueprints, configuración y flujos.
- `docs/SECURITY.md` — controles, amenazas y checklist de despliegue.
- `docs/DEPLOY_PYTHONANYWHERE.md` — guía paso a paso para PythonAnywhere.
- `docs/MODEL_MANAGEMENT.md` — gestión del modelo `.h5` como artefacto,
  verificación SHA-256, estándares y perfiles responsables.
- `docs/SHARING_AND_OWNERSHIP.md` — contenido compartible, propiedad y
  publicación futura con `git subtree split`.
- `docs/BRAND_AND_TONE.md` — identidad visual y guía de estilo en español.
- `docs/web/README.md` — portada, privacidad y utilidades del sitio.
- `docs/dra/README.md` — PielSegura, Dra, predictor y almacenamiento privado.
- `docs/intro/README.md` — ruta Intro, esquema JSON y pruebas de contenido.

## Estructura

```text
liiial_web/
├── app.py / wsgi.py
├── liiial/               # paquete Flask: config, seguridad, marca, blueprints
│   ├── web/              # portada, privacidad, salud, robots, sitemap
│   ├── dra/              # rutas, predictor perezoso y servicio de imágenes
│   └── intro/            # rutas, progreso y carga/validación de contenido
├── content/intro/        # módulos, guía y redes en JSON UTF-8
├── templates/            # base.html principal, web/, dra/, intro/
├── static/               # css/, js/, brand/, fonts/, images/
├── LICENSE               # GNU GPL v3.0 o posterior (GPL-3.0-or-later)
├── models/               # labels.txt, README con SHA-256; .h5 ignorado por Git
├── instance/             # .gitkeep; dra_uploads/ privado ignorado por Git
├── tests/                # conftest.py compartido + web/, dra/, intro/
├── scripts/              # export_intro_content.py (migración única)
└── docs/                 # documentación compartida y por aplicación
```

## Pruebas

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

- `tests/web/` (34 pruebas): portada y proyectos en pruebas, marca LIIIAL,
  enlaces en ventana nueva, CSP/cabeceras, CSRF, errores 400/404/405/413/500,
  rutas retiradas, robots/sitemap/healthz y hosts confiables.
- `tests/dra/` (19 pruebas): PielSegura y Dra con predictor falso, validación
  de formato, límite de píxeles, EXIF eliminado, almacenamiento privado y 503
  controlados.
- `tests/intro/` (44 pruebas): los 28 checks migrados de Intro (el check de `/`
  se adaptó a la nueva portada) más 16 pruebas de validación del contenido JSON.

## Licencia

El código de `liiial_web` se publica bajo la **GNU General Public License,
versión 3.0 o posterior** (`GPL-3.0-or-later`; texto completo en `LICENSE`),
siguiendo la recomendación de la FSF de permitir el uso de versiones posteriores
de la licencia. Esto cubre el código Python, las plantillas y los estilos
propios.

Quedan fuera de esa licencia, con sus propias condiciones:

- la fuente **Montserrat**, bajo SIL Open Font License 1.1
  (`static/fonts/montserrat/OFL.txt`);
- los logos, marcas y contenidos de aliados o de Silensial;
- los pesos del modelo de IA (`models/*.h5`), que se gestionan como artefacto
  aparte y deben tener su propia declaración de licencia y procedencia
  (`docs/MODEL_MANAGEMENT.md`).

## Origen y respaldo

La migración partió de las carpetas originales del espacio de trabajo:

- `app_dra_dtp_20260426_WORK/`
- `Silensial_educacion/`

Ninguno de esos directorios fue modificado. El script
`scripts/export_intro_content.py` documenta cómo se exportó el contenido de
Intro desde `intro/lessons.py` a JSON.
