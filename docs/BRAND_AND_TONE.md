# Identidad de marca y tono de comunicación

## Jerarquía de marca

1. **Laboratorio de Inteligencia Artificial (LIIIAL)** es la marca principal
   del sitio de investigación. El encabezado y el pie del sitio principal usan
   el logo LIIIAL (`static/brand/liiial-logo.png`); los títulos de portada,
   privacidad, errores y demostraciones terminan en «· LIIIAL».
2. **Silensial** es la marca de la ruta educativa **Intro** y de sus canales
   sociales. El encabezado de Intro dice «Silensial Intro», usa su propio logo
   (`static/brand/silensial-logo.png`) y el pie principal lista sus redes.
3. **Intro** conserva su propia navegación y estética dentro de `/intro/`.

No se usa «Silenial» (error ortográfico de la portada anterior): la marca es
**Silensial** cuando corresponde a Intro o a sus redes.

## Paleta y tipografía

- **Color primario**: `#0000A3` (azul institucional).
- **Tonos neutros**: tinta `#14172B`, texto secundario `#4B5165`, fondo
  `#F6F7FB`, superficies blancas y bordes `#D8DCEA`.
- **Estados funcionales** (solo para avisos y resultados): éxito verde, aviso
  ámbar, error rojo. No son acentos decorativos de marca.
- **Tipografía**: Montserrat, autoalojada en
  `static/fonts/montserrat/montserrat-latin.woff2` con su licencia OFL.
  No se enlazan fuentes, CSS ni scripts de terceros.
- **Radios**: 10–14 px en tarjetas y botones tipo píldora; sombras suaves.

### Regla de separación de estilos

La portada, privacidad, páginas de error y demostraciones usan únicamente la
identidad azul/neutra descrita. **No** deben cargar `intro.css` ni `intro.js`,
ni reutilizar los acentos tricolor (amarillo/azul/rojo), las formas del héroe
de Intro ni los triángulos de la guía.

Los acentos tricolor y los triángulos decorativos de Intro se conservan
exclusivamente dentro de las páginas `/intro/...` y en su hoja imprimible.
Las pruebas `tests/web/test_web.py` verifican que las páginas principales no
incluyan `intro.css`, `intro.js`, `hero__shape` ni
`guide-header__triangles`.

## Tono y lenguaje

- **Idioma**: español claro, cordial y formal.
- **Tratamiento**: siempre de **usted**. Ejemplos: «Lea con calma», «Baje la
  guía», «Elija una o dos imágenes», «Pruebe PielSegura», «Escríbanos»,
  «Revise sus lunares», «Continuar» en botones.
- Evite «tú», «vos», «tu», «te» y expresiones demasiado coloquiales.
- Use frases cortas, verbos en imperativo formal o tercera persona.
- Evite tecnicismos innecesarios; si aparecen, explique en palabras sencillas
  (por ejemplo, «filtración (robo o exposición de datos)»).
- No alarme ni prometa resultados médicos o de seguridad absolutos. Use
  «orientación educativa», «parece benigna», «conviene revisarla».
- En errores, sea breve y útil: qué pasó y qué hacer, sin culpar a la persona.
- Use coma decimal y cifras en formato local cuando sea natural; los tiempos se
  expresan en minutos.

## Avisos obligatorios

En PielSegura y Dra debe aparecer el aviso de que la herramienta es educativa
y **no reemplaza** la valoración de un profesional de la salud. Si un lunar
cambia de tamaño, forma o color, la persona debe consultar a una dermatóloga o
a su médico.

En privacidad debe explicarse:

- que no hay cuentas, rastreadores ni publicidad;
- que la cookie de sesión es firmada y guarda el avance de Intro y el token
  CSRF;
- que las imágenes de DRA se validan, se guardan saneadas sin EXIF en
  almacenamiento privado y no se publican ni se comparten con terceros;
- que las herramientas no son diagnóstico médico ni asesoría legal.

## Canales oficiales

| Marca | Red | Enlace |
| --- | --- | --- |
| Silensial | Instagram | https://www.instagram.com/silensial/ |
| Silensial | Telegram | https://t.me/silensial |
| Silensial | TikTok | https://www.tiktok.com/@silensial |
| Silensial | Mastodon | https://masto.ai/@silensial |
| LIIIAL | Instagram | https://www.instagram.com/liiial_latino/ |
| LIIIAL | Telegram | https://t.me/liiial_latino |
| LIIIAL | Mastodon | https://geekdom.social/@liiial |
| Proyecto | Correo | infoliiial@disroot.org |

Las redes de Silensial se editan en `content/intro/social.json` y las de LIIIAL
en `liiial/brand.py`.

### Enlaces que abren en una ventana nueva

La portada de LIIIAL sigue la preferencia del proyecto de abrir en una pestaña
nueva los enlaces que llevan a otra página. La implementación se apoya en
estándares y buenas prácticas:

- **HTML Living Standard (tipos de enlace `noopener` y `noreferrer`)**: todo
  `target="_blank"` lleva `rel="noopener noreferrer"`. `noopener` impide que la
  página de destino use `window.opener` (previene *reverse tabnabbing*, también
  documentado por OWASP) y `noreferrer` evita enviar la URL de origen como
  `Referer`.
- **WCAG 3.2.5 (Change on Request) y WAI**: abrir una ventana nueva es un
  cambio de contexto; se avisa con texto para lectores de pantalla
  (`class="sr-only"`, «(se abre en una ventana nueva)»). El usuario siempre
  decide si activa el enlace.
- **Excepciones justificadas**: los enlaces `mailto:` no abren una ventana del
  navegador (inician el cliente de correo) y el enlace a la página actual
  (Inicio en la portada) no necesita duplicar la pestaña. En páginas distintas
  a la portada, la navegación interna sigue abriéndose en la misma ventana.
- Las pruebas `tests/web/test_web.py` verifican el atributo `target`, la
  presencia de `noopener` y `noreferrer`, y el aviso accesible.

Aliados mostrados en la portada (con enlaces corregidos):

- Silensial: https://www.instagram.com/silensial/
- ClínicaLat: https://www.instagram.com/clinica_lat/
- EcuMarca: https://t.me/ecumarca
- EnergIAR: https://t.me/energiar

## Lista de verificación de copy para nuevas páginas

- [ ] Título de pestaña corto y con marca: `Sección · LIIIAL` en el sitio
      principal; `Sección · Silensial` en Intro.
- [ ] Meta descripción en una o dos frases, en español formal.
- [ ] Tratamiento de usted en todo el texto y en los botones.
- [ ] Sin colores tricolor, triángulos ni `intro.css` fuera de `/intro/`.
- [ ] Sin CSS/JS en línea ni CDN; todo en `static/`.
- [ ] Enlaces con `target="_blank"` acompañados de
      `rel="noopener noreferrer"` y aviso accesible para lectores de pantalla;
      `mailto:` sin `target`.
- [ ] Proyectos en pruebas (Emoción, EnergIAR): mostrar estado y un `mailto:`
      con asunto codificado para colaboración o financiación.
- [ ] Aviso médico en herramientas de lunares y aviso de privacidad enlazado.
- [ ] Formularios POST con `csrf_token`.
- [ ] Si es contenido de Intro, editado en JSON y validado con pytest.
