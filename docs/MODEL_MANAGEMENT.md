# Gestión de modelos de IA y artefactos

Guía para versionar, publicar, desplegar y verificar el modelo Keras de Dra sin
mezclarlo con el código fuente. Sustituya `USUARIO` y `<TAG>` cuando
corresponda.

## Por qué el modelo no va en Git

- Es un binario pesado que cambia con menos frecuencia que el código. Cada
  nueva versión duplicaría el historial del repositorio (Git guarda objetos
  completos; no es un almacén de artefactos).
- GitHub tiene límites: aviso a partir de 50 MiB y bloqueo de archivos de más
  de 100 MiB; los repositorios con binarios grandes se vuelven lentos de clonar.
- El código (GPL-3.0-or-later) y los pesos del modelo pueden tener licencias,
  atribuciones y restricciones distintas. Deben documentarse por separado.
- Un despliegue reproducible necesita un **identificador de versión** y una
  **suma de verificación** del artefacto, no solo un nombre de archivo.

El modelo actual pesa ~2,34 MiB; su SHA-256 está en `models/README.md` y en la
sección siguiente.

## Recomendación para este proyecto

Usar **GitHub Releases como registro de artefactos** y dejar el repositorio de
código solo con código, configuración y documentación.

### Procedimiento

1. **Antes de publicar**, confirme que el equipo tiene derecho a distribuir los
   pesos y los datos de entrenamiento (sin datos personales ni restricciones de
   terceros) y documente la licencia del modelo.
2. **Elabore una ficha del modelo** (*Model Card*, Mitchell et al., 2019):
   propósito, datos de entrenamiento, métricas y umbrales, limitaciones
   (orientación educativa, no diagnóstico), sesgos conocidos, licencia y
   contacto. Guárdela en el release o en una rama/etiqueta de documentación.
3. **Etiquete el código** con SemVer (`v1.0.0`) o una etiqueta de modelo
   (`model-v1`) y cree un release en GitHub (borrador → revisar → publicar).
4. **Adjunte al release**: `keras_model_20260122_3c-100xc-Aug.h5`,
   `SHA256SUMS` y la ficha del modelo. No confunda el release de código con el
   archivo de pesos.
5. **Registre el SHA-256** en `models/README.md` y en las notas del release.
6. **Despliegue con verificación** (ver `docs/DEPLOY_PYTHONANYWHERE.md`):

   ```bash
   curl -fL -o models/keras_model_20260122_3c-100xc-Aug.h5 \
     "https://github.com/dtp7/liiial-web/releases/download/<TAG>/keras_model_20260122_3c-100xc-Aug.h5"
   sha256sum -c SHA256SUMS
   ```

   El comando falla si el archivo se descargó corrupto o incompleto.
7. **Verifique en la app** que `/dra` deja de responder 503 y que un ejemplo
   conocido devuelve el resultado esperado. Mantenga el release anterior para
   volver atrás cambiando `DRA_MODEL_PATH` o la etiqueta descargada.

### SHA-256 del modelo actual

```text
df1ae753d7a89471f444fb9962857b8ad65fd361ffef09cda81051ef5e7d2bbf  keras_model_20260122_3c-100xc-Aug.h5
```

SHA-256 es el algoritmo de resumen recomendado por NIST FIPS 180-4; GitHub
muestra el SHA-256 de cada asset del release para compararlo.

## Alternativas y cuándo usarlas

| Opción | Cuándo conviene | Consideraciones |
| --- | --- | --- |
| **GitHub Releases** (recomendada aquí) | Modelos pequeños/medianos, públicos, sin infraestructura extra | Límite de 2 GiB por asset; sin control de acceso fino; descarga por HTTPS y suma de verificación |
| **Git LFS** | El equipo necesita que `git checkout` traiga los pesos y trabaja con Git | Requiere `git-lfs` en cada máquina y en el servidor; tiene cuota de almacenamiento y tráfico; los clones sin LFS reciben punteros |
| **DVC + almacenamiento de objetos** (S3, Backblaze B2, Cloudflare R2, etc.) | Modelos y datasets grandes, varios modelos, control de versiones de datos | Los `.dvc` viven en Git; el remoto debe configurarse y protegerse con credenciales |
| **MLflow Model Registry / OCI Artifacts (ORAS)** | Varios experimentos, etapas Staging/Production, trazabilidad y equipos MLOps | Requiere servidor/registro, base de datos y políticas de promoción; OCI 1.1 estandariza artefactos con digest |
| **Hugging Face Hub** | Publicar el modelo junto a su ficha para reutilización externa | Licencia y ficha visibles; dependencia de un tercero |
| **Subida manual** (panel de PythonAnywhere, SFTP) | Emergencia o primer despliegue | No es reproducible ni versionado; documente versión y SHA-256 en el servidor |

## Estándares y referencias útiles

- **Git LFS** (*Large File Storage*): especificación de punteros y extensión
  estándar de Git para binarios, si se elige esa ruta.
- **Semantic Versioning 2.0.0**: versiones de código/modelo y compatibilidad.
- **SHA-256 (FIPS 180-4)**: integridad de artefactos; acompañarlo de
  `SHA256SUMS` y verificación automatizada.
- **SLSA / Sigstore** (para organizaciones más grandes): procedencia y firma de
  artefactos (*supply chain security*).
- **Model Cards for Model Reporting** (Mitchell et al., 2019): documentación
  mínima de propósito, datos, métricas y limitaciones.
- **NIST AI Risk Management Framework (AI 100-1)** e **ISO/IEC 42001 /
  ISO/IEC 23894**: gobierno y gestión de riesgos de IA.
- **OCI 1.1 Artifacts** (ORAS): empaquetado y distribución de modelos y otros
  artefactos con digest.
- **OWASP Top 10 for Machine Learning**: riesgos de seguridad específicos de
  modelos (envenenamiento, robo, inferencia, etc.).

## Perfiles profesionales responsables

En equipos pequeños una misma persona puede cubrir varios roles, pero las
responsabilidades deben quedar claras:

| Perfil | Responsabilidad sobre el modelo |
| --- | --- |
| **ML Engineer / Data Scientist** | Entrena y evalúa el modelo, define métricas y umbral, firma la ficha/model card y declara limitaciones y licencia |
| **MLOps Engineer / ML Platform Engineer** | Diseña el pipeline de empaquetado, release, versionado, registro de artefactos, despliegue y rollback |
| **DevOps / Platform Engineer / SRE** | Configura el servidor (PythonAnywhere/WSGI), permisos, variables de entorno, monitoreo y disponibilidad |
| **Seguridad de la información / Cumplimiento (o asesoría legal)** | Revisa licencias de código, datos y pesos, privacidad de imágenes médicas, trazabilidad y riesgos |
| **Responsable del proyecto (PI/Product Owner)** | Aprueba qué versión se publica, presupuesto de almacenamiento y comunicación de cambios |

Para LIIIAL, lo mínimo razonable es que la persona que mantiene el modelo
(documenta ficha, versión y SHA-256) coordine con quien administra el despliegue
en PythonAnywhere y con quien revisa licencias/privacidad antes de hacer público
un release.

## Lista de verificación por versión

- [ ] Derechos de distribución del modelo y del dataset confirmados.
- [ ] Ficha del modelo actualizada (métricas, limitaciones, licencia).
- [ ] SHA-256 calculado y registrado en `models/README.md`.
- [ ] Release de GitHub creado con tag, modelo, `SHA256SUMS` y ficha.
- [ ] Descarga en PythonAnywhere verificada con `sha256sum -c`.
- [ ] `DRA_MODEL_PATH` correcto y permisos fuera de `static/`.
- [ ] Prueba manual de `/dra` y `/pielsegura`; respuesta distinta de 503.
- [ ] Release anterior conservado para rollback.
