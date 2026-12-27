# Seguridad

## Resumen de controles

| Área | Control implementado |
| --- | --- |
| Secretos | Sin claves en el repositorio; `SECRET_KEY` por entorno o WSGI; en `LIIIAL_ENV=production` la app no arranca sin ella |
| Sesión | Cookie firmada, `HttpOnly`, `SameSite=Lax`; `Secure` por defecto en producción; `PERMANENT_SESSION_LIFETIME=30 días` |
| CSRF | Obligatorio en `POST/PUT/PATCH/DELETE`; token por sesión (`secrets.token_urlsafe(32)`), campo `csrf_token`, comparación con `hmac.compare_digest` |
| Cabeceras | CSP estricta idéntica a Intro, `nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, `CORP`, `COOP` y HSTS cuando hay HTTPS |
| HTML | Sin CSS/JS en línea, sin `onclick`/`on*`, sin CDN externos; plantillas Jinja con autoescape |
| Enlaces externos | `target="_blank"` siempre con `target="_blank" rel="noopener noreferrer"` (HTML Living Standard / OWASP) y aviso accesible; en la portada también los enlaces internos a otras páginas |
| Host | `TRUSTED_HOSTS` opcional mediante el validador de Flask; host no confiable responde 400 con página de respaldo sin reflejar el host |
| Errores | Páginas 400/403/404/405/413/500/503 unificadas; nunca se muestra una excepción, traza ni descripción técnica de Werkzeug |
| Subidas | Límite global 5 MB (`MAX_CONTENT_LENGTH`), máximo 2 imágenes en PielSegura, formatos JPEG/PNG/WEBP, verificación Pillow, límite de píxeles, EXIF eliminado, nombre UUID y almacenamiento privado |
| Rutas retiradas | `/hospital`, `/i`, `/list_images`, `/analyse_image/<uuid>`, `/upload_image`, `/download/<uuid>/<filename>`, `/upload`, `/check_images`, `/check_examples` y cualquier carga por URL remota |
| Estáticos | Un solo `/static/`; `static/` no contiene fotos subidas ni copias privadas |

## Cabeceras y CSP

`liiial/security.py` aplica en cada respuesta:

```text
Content-Security-Policy: default-src 'self'; base-uri 'self'; object-src 'none';
  frame-ancestors 'none'; form-action 'self'; img-src 'self' data:;
  style-src 'self'; script-src 'self'; font-src 'self'; connect-src 'self'
```

- `data:` en `img-src` es necesario para las vistas previas de DRA; las
  imágenes de ejemplos y logos se sirven desde `/static/`.
- No se permite `unsafe-inline`, `unsafe-eval`, `http:`, `https:` ni ningún
  origen externo.
- Si en el futuro se agrega CSS o JS, debe ir en archivos bajo `static/` y
  enlazarse con `<link>` o `<script src>`; no debe usarse `style=`, `<style>`,
  `<script>` en línea ni atributos `on*`.
- Las pruebas `tests/web/test_web.py` verifican la cadena CSP exacta, la
  ausencia de código en línea y la presencia de cabeceras en páginas públicas.

`Strict-Transport-Security: max-age=31536000; includeSubDomains` solo se envía
cuando `SESSION_COOKIE_SECURE` está activo, para no fijar HSTS en desarrollo
sobre HTTP local.

## CSRF

- `security.py` crea el token al primer uso en la sesión y lo expone a Jinja
  como `csrf_token()`. Todos los formularios del sitio (Intro, PielSegura, Dra)
  incluyen `<input type="hidden" name="csrf_token" value="{{ csrf_token() }}">`.
- El `before_request` rechaza con 400 (página unificada) cualquier petición que
  cambie estado sin token o con token inválido.
- Los formularios de Intro que hacen POST directo a `/intro/reiniciar`,
  completar lección y evaluación ya lo incluían; DRA se añadió en la fusión.
- Las pruebas cubren ausencia de token, token inventado y POST válido con
  redirección.

## Páginas de error y fuga de información

`liiial/errors.py`:

- Muestra solo mensajes propios en español. `_server_message` acepta únicamente
  `CSRF_ERROR_MESSAGE`; cualquier otro texto de Werkzeug (incluido el host
  rechazado) se sustituye por un mensaje genérico.
- El manejador 500 registra el error en el log del servidor, pero responde
  «Algo salió mal» sin texto de excepción.
- Los códigos 413 y 503 explican el límite o la indisponibilidad sin detalles
  internos.
- Si la plantilla de error no puede renderizarse (por ejemplo, un `Host` no
  confiable falla antes de que exista un adaptador de URL), `_fallback_page`
  devuelve HTML mínimo con CSS local y enlaces absolutos `/` e `/intro/`.
- `tests/web/test_web.py` (34 pruebas) comprueba 400, 404, 405, 413, 500 y
  host no confiable, además de la CSP exacta y los enlaces en ventana nueva.

## Subidas de imágenes (PielSegura y Dra)

Controles en `liiial/dra/service.py` y `tests/dra/test_dra.py`:

1. **Tamaño**: Flask limita la petición completa a `MAX_CONTENT_LENGTH`
   (5 MB por defecto) y responde 413. PielSegura admite como máximo
   `MAX_IMAGES_PER_REQUEST=2` archivos.
2. **Tipo real**: se abre el contenido con Pillow y se exige formato JPEG, PNG
   o WEBP; la extensión y el `Content-Type` del cliente no bastan. Archivos de
   texto, vacíos o formatos no admitidos se rechazan con 400.
3. **Píxeles**: si ancho × alto supera `DRA_MAX_IMAGE_PIXELS` (24 millones por
   defecto) se rechaza antes de decodificar y predecir.
4. **Integridad**: se usa `verify()` y luego una segunda apertura con `load()`;
   errores de imagen corrupta se convierten en mensaje amigable.
5. **Orientación y EXIF**: `ImageOps.exif_transpose` corrige la orientación y
   la copia se guarda como RGB re-codificada en JPEG, sin metadatos EXIF. Las
   pruebas verifican que un EXIF con descripción y modelo desaparece del
   archivo guardado.
6. **Transparencias**: PNG/WEBP con alfa se aplanan sobre fondo blanco para
   evitar artefactos.
7. **Nombre seguro**: nunca se usa `filename` del cliente. El archivo se guarda
   como `<uuid4_hex>.jpg` dentro de `DRA_UPLOAD_DIR`; la escritura usa archivo
   temporal y `os.replace`.
8. **Almacenamiento privado**: por defecto `instance/dra_uploads`, fuera de
   `static/`. No existe ningún endpoint de listado, descarga o servido directo;
   la vista previa se incrusta como data URL en la respuesta. Las pruebas
   comprueban 404 en `/static/...`, `/dra_uploads/...`, `/download/...` y
   `/list_images`.
9. **Rutas sin descarga remota (anti-SSRF)**: PielSegura y Dra usan solo POST
   con CSRF; no se acepta `url=` ni descargas remotas (se eliminó
   `requests.get(url)` y el posible SSRF).
10. **Errores de disco**: si el almacenamiento privado falla, se responde 503
    con mensaje genérico y sin traza.

### Riesgos residuales y recomendaciones

- Las imágenes se guardan **sin cifrar** en el disco del servidor (aunque fuera
  de `static/`); el aislamiento depende de los permisos de la cuenta de
  PythonAnywhere. No se registra base de datos ni índice público.
- No hay antivirus ni análisis de contenido malicioso; Pillow y los límites de
  tamaño reducen el riesgo de archivos malformados.
- No hay autenticación ni *rate limiting* propio. Si el tráfico crece, aplique
  límites en el proxy/servidor o añada una extensión de Flask acorde.
- La retención es indefinida hasta que se elimine manualmente. Para atender
  solicitudes de borrado, documente la fecha/hora de envío y busque el archivo
  por proximidad temporal en `instance/dra_uploads`.
- El modelo Dra es una demostración educativa, no un dispositivo médico; la
  interfaz y la política de privacidad lo indican expresamente.
- Las versiones de TensorFlow/Keras en PythonAnywhere deben fijarse tras
  probarlas en ese servidor; no se incluyeron versiones inventadas.

## Intro

- El avance vive en la sesión firmada (`intro_progress`, versión 1); no hay
  cuentas ni datos personales.
- La práctica local de Intro usa `localStorage` solo en el navegador; el aviso
  de la lección lo explica y el botón de reinicio limpia esas claves.
- El contenido JSON se valida al iniciar con `ContentError`; un archivo roto
  detiene el arranque con un mensaje claro en vez de servir contenido inválido.
- No se expone código Python al compartir contenido: el paquete compartible es
  `content/intro/` (ver `SHARING_AND_OWNERSHIP.md`).

## Configuración segura en producción

Checklist mínimo (detallado en `DEPLOY_PYTHONANYWHERE.md`):

- [ ] `LIIIAL_ENV=production` y `SECRET_KEY` larga y aleatoria (mínimo 32 bytes;
      se recomienda `secrets.token_urlsafe(64)`).
- [ ] `SESSION_COOKIE_SECURE=1` y HTTPS activo (PythonAnywhere lo ofrece;
      active «Force HTTPS»).
- [ ] `TRUSTED_HOSTS` con el dominio real de la app.
- [ ] `DRA_UPLOAD_DIR` fuera de `static/` y con permisos de escritura solo para
      la cuenta del proyecto.
- [ ] `DRA_MODEL_PATH` apuntando al archivo real si se usa el modelo.
- [ ] Revisar que `.env`, `instance/` y `models/*.h5` no estén en Git.
- [ ] Verificar el SHA-256 del modelo descargado desde GitHub Releases (ver
      `docs/MODEL_MANAGEMENT.md`).
- [ ] Ejecutar `pytest -q` localmente tras cualquier cambio.
- [ ] No editar plantillas con estilos/scripts en línea ni agregar CDNs.

## Reporte de vulnerabilidades

Escríbanos a `infoliiial@disroot.org` con los detalles y pasos de reproducción.
No publique vulnerabilidades antes de que podamos revisarlas.
