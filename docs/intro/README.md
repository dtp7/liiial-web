# Intro: ruta de ciberseguridad de Silensial

## Rutas

Intro vive en el blueprint `intro`, con prefijo `/intro` y las mismas rutas
públicas del proyecto original:

| Ruta | Método | Vista |
| --- | --- | --- |
| `/intro/` | GET | Inicio de la ruta, progreso y tarjetas de módulos |
| `/intro/modulo/<module_slug>/` | GET | Detalle del módulo y lecciones |
| `/intro/modulo/<module_slug>/leccion/<lesson_slug>` | GET | Lección |
| `/intro/modulo/<module_slug>/leccion/<lesson_slug>/completar` | POST | Marcar vista u omitida |
| `/intro/modulo/<module_slug>/evaluacion` | GET, POST | Evaluación |
| `/intro/modulo/<module_slug>/resultado` | GET | Retroalimentación y repaso |
| `/intro/guia` | GET | Guía rápida imprimible |
| `/intro/guia/<part_slug>` | GET | Hojas `prevencion` y `respuesta` |
| `/intro/reiniciar` | POST | Borrar avance de la sesión |

La portada principal `/` ya no redirige a Intro: es la portada del sitio de
investigación de LIIIAL y enlaza a `/intro/`.

## Contenido editable en JSON UTF-8

Todo el contenido educativo está en `content/intro/` y se carga/valida en
`liiial/intro/content.py`:

```text
content/intro/
├── social.json                  # lista de redes de Silensial
├── guide.json                   # guía y hojas imprimibles
└── modules/
    ├── 01-contrasenas.json
    ├── 02-actualizaciones.json
    └── 03-mensajes-falsos.json
```

### Módulo (`modules/NN-slug.json`)

```json
{
  "slug": "contrasenas",
  "number": 1,
  "title": "Contraseñas que resisten",
  "short_title": "Contraseñas",
  "description": "…",
  "icon": "key",
  "accent": "green",
  "duration": 15,
  "outcomes": ["…"],
  "lessons": [
    {
      "slug": "contrasena-fuerte",
      "title": "…",
      "tab_title": "…",
      "duration": 5,
      "objective": "…",
      "recap": "…",
      "sections": [
        {
          "heading": "…",
          "paragraphs": ["…"],
          "bullets": ["…"],
          "callout": "…"
        }
      ],
      "checklist": {"title": "Manos a la obra", "items": ["…"]},
      "takeaways": ["…"]
    }
  ],
  "quiz": {
    "title": "Evaluación",
    "pass_score": 80,
    "questions": [
      {
        "id": "q1",
        "lesson": "contrasena-fuerte",
        "prompt": "…",
        "options": ["…", "…", "…", "…"],
        "correct": 2,
        "explanation": "…"
      }
    ]
  }
}
```

Reglas que valida la app (y las pruebas):

- Cada módulo tiene `slug`, `number`, `title`, `short_title`, `description`,
  `icon`, `accent`, `duration`, `outcomes`, `lessons` y `quiz`.
- `icon` debe ser uno de: `key`, `refresh`, `message`, `check`,
  `arrow-right`, `chevron-left`, `clock`, `target`, `lock`, `alert`, `info`,
  `print`, `reset`, `book`, `spark`, `shield`, `phone`, `route`.
- `accent` debe ser `green`, `amber` o `coral`.
- `number` y `duration` son enteros positivos; los módulos no repiten slug ni
  number; las lecciones no repiten slug dentro del módulo.
- Cada sección tiene `heading` y al menos una clave de contenido
  (`paragraphs`, `bullets`, `steps`, `cases`, `compare`, `callout`, `links`).
- Cada pregunta de evaluación tiene `id` único, `lesson` existente en el
  módulo, al menos dos `options`, `correct` dentro de rango y `explanation`.
- `pass_score` está entre 1 y 100.
- En `links`, el valor `"@social"` se reemplaza por las redes de
  `social.json`; también se admiten listas de enlaces como en los módulos
  existentes.

### Guía (`guide.json`)

Contiene `title`, `intro`, `blocks` (cada uno con `icon`, `title`, `actions` y
`rule`), `incident` (`title`, `steps`), `monthly` (`title`, `items`), `phones`
(`title`, `items`) y `parts`.

Cada hoja de `parts` tiene `slug`, `number`, `title`, `tab_title`, `intro`,
`summary` y `sections`, donde `sections` es una lista con claves de contenido
de la guía (`blocks`, `incident`, `monthly`, `phones`). El cargador copia esas
secciones de la guía a la hoja para mantener la forma que usan las plantillas.

### Redes (`social.json`)

Lista no vacía de objetos con `name`, `label`, `handle` y `href`. Es la fuente
única de las redes de Silensial y la usa también la portada. Actual:
Instagram, Telegram, TikTok y Mastodon.

## Cómo editar

1. Modifique el JSON con un editor UTF-8 (sin BOM) y conserve la indentación.
2. Ejecute las pruebas de contenido y la suite completa:

   ```powershell
   .\.venv\Scripts\python.exe -m pytest tests/intro/test_content.py -q
   .\.venv\Scripts\python.exe -m pytest -q
   ```

3. Si la app está en ejecución, reiníciela (en desarrollo) o haga Reload (en
   PythonAnywhere): el contenido se carga al importar la aplicación.
4. Si el JSON es inválido, la app no arranca y muestra un `ContentError` con el
   archivo y el problema; las pruebas de contenido reproducen esos casos.

Los archivos JSON se pueden compartir sin entregar código Python (ver
`docs/SHARING_AND_OWNERSHIP.md`).

## Progreso y evaluación

- El avance se guarda en la cookie de sesión firmada bajo `intro_progress`
  versión 1 (`liiial/intro/progress.py`): lecciones vistas/omitidas, intentos de
  evaluación, último módulo visitado y respuestas del último intento.
- No hay cuentas, base de datos ni datos personales. La cookie dura 30 días
  (`PERMANENT_SESSION_LIFETIME`).
- Aprobar una evaluación con `pass_score` marca el módulo como aprobado de forma
  acumulativa; un intento posterior con menor puntaje no quita el estado. Las
  lecciones no abiertas pasan a «omitidas» cuando se aprueba la evaluación.
- La evaluación muestra enlaces a las lecciones exactas que conviene repasar.
- La práctica «Manos a la obra» es opcional y se guarda en `localStorage` del
  navegador; el botón de reinicio limpia esas claves.
- Las plantillas (`templates/intro/`) y estilos (`static/css/intro.css`,
  `static/js/intro.js`) se migraron sin cambios de comportamiento; se añadió un
  enlace «Inicio» al sitio principal y se eliminó la plantilla de error propia
  para usar la página unificada.

## Pruebas

- `tests/intro/test_intro.py`: 28 checks migrados del proyecto original.
  Cubren módulos, lecciones, evaluación, progreso, reinicio, CSRF, cabeceras de
  seguridad, títulos de pestaña, redes visibles, guía imprimible, triángulos
  decorativos solo en la guía, tono formal y páginas 404. El único check
  adaptado es el de la raíz `/`: antes esperaba redirección a Intro y ahora
  verifica que `/` sea la portada principal y enlace a Intro.
- `tests/intro/test_content.py`: 16 pruebas que cargan el contenido real,
  comprueban UTF-8 sin BOM, resolución de `@social`, redes compartidas y fallos
  inducidos (JSON roto, carpetas faltantes, slugs/números duplicados,
  icono/acento desconocidos, referencias de evaluación inválidas, secciones
  vacías, guía incompleta).

Ejecución:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/intro -q
```

## Utilidad de migración

`scripts/export_intro_content.py` exportó una sola vez `intro/lessons.py` del
proyecto original a los JSON actuales. No se usa al servir la app y se conserva
como documentación del mapeo. No edite `lessons.py` original pensando que la
app lo lee: la fuente vigente es `content/intro/`.
