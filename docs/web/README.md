# Área web (portada, privacidad y utilidades)

## Responsabilidad

El blueprint `web` (`liiial/web/`) es la cara principal del sitio de
investigación de LIIIAL: portada, privacidad, salud del servicio, `robots.txt`
y `sitemap.xml`. Usa el shell compartido `templates/base.html` y los estilos
`static/css/base.css` + `static/css/web.css`.

## Rutas

| Ruta | Vista | Descripción |
| --- | --- | --- |
| `/` | `web.home` | Portada con logo LIIIAL, hero, tarjetas a PielSegura, Dra e Intro, proyectos en pruebas (Emoción y EnergIAR) con contacto para colaborar o financiar, líneas de investigación, criterios, CTA de contacto y aliados |
| `/privacidad` | `web.privacy` | Privacidad, cookies, uso de imágenes y aviso educativo/médico |
| `/healthz` | `web.healthz` | JSON `{"status": "ok", "service": "liiial-web"}` |
| `/robots.txt` | `web.robots` | Permitir todo, bloquear `/healthz`, apuntar al sitemap absoluto |
| `/sitemap.xml` | `web.sitemap` | URLs públicas principales con prioridad |

Las páginas de error no viven en este blueprint: se registran a nivel de app en
`liiial/errors.py` y usan `templates/web/error.html`, que extiende
`base.html` para todas las áreas.

## Plantilla y marca

- `templates/base.html` define `<head>`, encabezado con el logo de **LIIIAL**
  (`static/brand/liiial-logo.png`), navegación `Inicio`, `PielSegura`, `Dra`,
  `Aprenda`, el bloque de mensajes flash, el contenido y el pie con el logo de
  LIIIAL, redes de Silensial, redes de LIIIAL, correo y enlaces legales.
- La portada (`templates/web/home.html`) presenta:
  - hero «Tecnología inteligente para la sociedad»;
  - tarjetas de las tres herramientas;
  - sección «Proyectos en pruebas» con **Emoción** (clasificación de
    sentimientos) y **EnergIAR** (anomalías en energía renovable), su estado
    («en pruebas» / «en prueba de concepto») y enlaces `mailto:` con asunto
    codificado para quien quiera colaborar o financiar;
  - líneas de investigación y áreas de aplicación;
  - criterios de investigación y uso de tecnología (software libre, eficiencia
    computacional, escalabilidad, modularidad);
  - panel de contacto y aliados (Silensial, ClínicaLat, EcuMarca, EnergIAR).
- **Enlaces en ventana nueva:** en la portada, todo enlace que lleva a otra
  página (navegación, tarjetas, hero, pie y aliados) usa
  `target="_blank" rel="noopener noreferrer"` y un aviso `sr-only` «(se abre en
  una ventana nueva)». Se excluyen `mailto:` (abre el cliente de correo, no una
  ventana) y el enlace a la página actual. Fundamento: HTML Living Standard
  (`noopener`, `noreferrer`), OWASP (*reverse tabnabbing*) y WCAG 3.2.5/WAI
  (avisar el cambio de contexto). En el resto de páginas, la navegación interna
  sigue en la misma pestaña.
- No se usan acentos tricolor ni triángulos de Intro en esta área. Las pruebas
  de `tests/web/test_web.py` lo verifican.
- Los textos están en español formal con usted y el correo de contacto es
  `infoliiial@disroot.org`.

## Estilos y fuentes

- `static/css/base.css`: tokens de marca, `@font-face` local de Montserrat,
  reset, botones, encabezado/pie, alertas, página de error y texto de
  privacidad.
- `static/css/web.css`: hero, tarjetas, listas de investigación, panel CTA y
  aliados.
- `static/fonts/montserrat/montserrat-latin.woff2` y `OFL.txt` se sirven desde
  el mismo `/static/`.
- Sin JS en la portada; sin estilos en línea.

## Contenido dinámico

`base.html` consume del contexto inyectado por la app:

- `social_links`: redes de Silensial desde `content/intro/social.json`.
- `liiial_social_links`: redes de LIIIAL desde `liiial/brand.py`.
- `contact_email`, `brand_name`, `lab_name`.

Al cambiar un enlace social de Silensial, se actualiza a la vez la portada,
privacidad, DRA e Intro.

## Pruebas

`tests/web/test_web.py` cubre:

- contenido de la portada, proyectos en pruebas y enlaces de herramientas;
- logo LIIIAL como marca principal (y logo Silensial solo en Intro), redes y
  correo;
- enlaces de la portada en ventana nueva con `noopener noreferrer` y aviso
  accesible, sin `target` para `mailto:` ni para la navegación fuera de la
  portada;
- ausencia de estilos/scripts de Intro en páginas principales;
- ausencia de scripts, estilos y atributos `on*` en línea en páginas web e
  Intro;
- CSP exacta y cabeceras de seguridad en todas las rutas públicas;
- HSTS y cookie `Secure`, `HttpOnly`, `SameSite=Lax` cuando se configura HTTPS;
- CSRF obligatorio y token válido;
- errores 400, 404, 405, 413 y 500 con mensajes amigables y sin fugas;
- rutas heredadas de DRA retiradas (404);
- `robots.txt`, `sitemap.xml`, `healthz`;
- privacidad con divulgación de almacenamiento privado;
- `TRUSTED_HOSTS` y fallo de arranque en producción sin `SECRET_KEY`.

## Cómo agregar una página web

1. Cree la plantilla en `templates/web/` extendiendo `base.html` y un CSS nuevo
   si es necesario (enlazado con `extra_css`).
2. Agregue la ruta en `liiial/web/routes.py`.
3. Incluya la URL en `web.sitemap` si es pública.
4. Actualice las pruebas de `tests/web/test_web.py` y ejecute `pytest -q`.
5. Mantenga español formal, CSP estricta y sin recursos externos.
