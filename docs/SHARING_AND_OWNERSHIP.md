# Compartir contenido, propiedad y publicación futura

## Marca y titularidad

- **LIIIAL** es el laboratorio y la marca principal del sitio de investigación:
  encabezado, pie, portada, privacidad, PielSegura y Dra.
- **Silensial** es la marca de la ruta Intro y de sus canales sociales; aparece
  en el encabezado de Intro y en el pie principal como redes.
- **Intro** es la experiencia educativa de Silensial para personas y
  micro-negocios.

El código de la aplicación se distribuye bajo la **GNU General Public License
v3.0 o posterior** (`GPL-3.0-or-later`, ver `LICENSE`): permite usar, estudiar,
modificar y redistribuir el código, también comercialmente, siempre que las
obras derivadas se compartan bajo la misma licencia y se conserve la atribución.
Los pesos del modelo no se versionan en Git; su licencia y gestión se documentan
por separado en `docs/MODEL_MANAGEMENT.md`. Las dependencias y recursos usados
son de código abierto o de uso gratuito: Flask, Pillow, pytest, Montserrat (SIL
Open Font License, ver `static/fonts/montserrat/OFL.txt`) y las imágenes/logo
aportados por el proyecto, que conservan las condiciones de sus titulares.

## Qué se puede compartir de Intro sin exponer código

El contenido educativo de Intro está separado en `content/intro/` como JSON
UTF-8 legible:

- `modules/01-contrasenas.json`, `02-actualizaciones.json`,
  `03-mensajes-falsos.json`
- `guide.json` (guía rápida y hojas de prevención/respuesta)
- `social.json` (redes oficiales de Silensial)

Estos archivos **no contienen código Python ni plantillas**: son textos,
listas, preguntas y enlaces. Se pueden entregar a una persona o institución
para que edite o traduzca el contenido sin dar acceso al programa.

Cómo compartir:

1. Copie solo la carpeta `content/intro/` (o los JSON que correspondan).
2. La guía también se puede compartir como PDF generado desde
   `/intro/guia` o `/intro/guia/prevencion` con el botón «Imprimir o guardar
   PDF».
3. Si la persona receptora tiene el proyecto completo, debe ejecutar
   `pytest tests/intro/test_content.py -q` antes de publicar cambios.

Recomendaciones para contenido compartido:

- Mantener UTF-8 sin BOM y JSON válido (la app lo valida al arrancar).
- No incluir datos personales, contraseñas reales, correos privados ni enlaces
  de seguimiento en los textos.
- Respetar el tono de `BRAND_AND_TONE.md` (español formal, usted).
- Mantener `social.json` con los canales oficiales o actualizarlo en un solo
  lugar: la portada y el pie lo leen de ahí.

## Estructura para el monorepo y publicación individual

El repositorio de `liiial_web` agrupa el sitio unificado en un solo historial.
Los originales `app_dra_dtp_20260426_WORK/` y `Silensial_educacion/` no se
versionan aquí: quedan como respaldo intacto en el directorio de trabajo.

### Extraer el paquete de contenido de Intro

Desde la raíz del repositorio `liiial_web` (con el historial ya confirmado):

```bash
git subtree split --prefix=content/intro -b intro-content
git branch -a
```

Esa rama `intro-content` contiene solo el contenido compartible de Intro, con
su historial. Se puede publicar como repositorio propio o exportar con
`git archive`.

### Extraer la documentación de una aplicación

```bash
git subtree split --prefix=docs/intro -b docs-intro
git subtree split --prefix=docs/dra -b docs-dra
git subtree split --prefix=docs/web -b docs-web
```

### Publicar el sitio completo

Si `liiial_web` se integra como subcarpeta de un monorepo mayor:

```bash
git subtree split --prefix=liiial_web -b liiial-web-export
```

Si el repositorio ya es `liiial_web` en su raíz, todo el historial corresponde
al sitio completo; para una copia limpia sin archivos ignorados:

```bash
git archive --format=zip HEAD -o liiial_web.zip
```

### Extraer una aplicación individual

Los tres módulos comparten la misma aplicación Flask y la misma capa de
seguridad. Cada uno tiene archivos agrupados por nombre en tres capas:

| App | Python | Plantillas | Estáticos | Pruebas | Docs |
| --- | --- | --- | --- | --- | --- |
| Web | `liiial/web/`, `liiial/{brand,config,errors,security}.py` | `templates/base.html`, `templates/web/` | `static/css/{base,web}.css`, `static/brand/`, `static/fonts/`, `static/images/web/` | `tests/web/` | `docs/web/` |
| Intro | `liiial/intro/` | `templates/intro/` | `static/css/intro.css`, `static/js/intro.js`, `static/fonts/` | `tests/intro/`, `content/intro/` | `docs/intro/` |
| Dra/PielSegura | `liiial/dra/` | `templates/dra/` | `static/css/dra.css`, `static/images/dra/` | `tests/dra/` | `docs/dra/` |

Si en el futuro se decide publicar una app por separado, use
`git filter-repo --path ...` (o un repositorio de exportación) con los prefijos
de la tabla y un `README` propio; no es necesario separarlas ahora porque el
objetivo de esta fase es un solo servidor y un solo despliegue.

## Flujo de trabajo sugerido

1. Crear cambios en una rama local.
2. Ejecutar `pytest -q` (97 pruebas en la línea base).
3. Revisar que no se agreguen secretos, `.env`, `.h5` ni `instance/`.
4. Confirmar y subir solo cuando el equipo lo decida; esta entrega no hizo
   commits ni push.
5. Para publicar una app o el contenido, usar las ramas de `git subtree split`
   descritas arriba. El repositorio principal es público bajo GPL-3.0-or-later
   en https://github.com/dtp7/liiial-web.

## Contacto y soporte

- Correo del proyecto: `infoliiial@disroot.org`
- Redes de Silensial: Instagram `@silensial`, Telegram `t.me/silensial`, TikTok
  `@silensial`, Mastodon `@silensial@masto.ai`
- Redes de LIIIAL: Instagram `@liiial_latino`, Telegram `t.me/liiial_latino`,
  Mastodon `@liiial@geekdom.social`

Mantenga los canales actualizados en `content/intro/social.json` y
`liiial/brand.py` (redes de LIIIAL y correo).
